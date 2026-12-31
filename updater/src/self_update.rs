use crate::github::{
    build_http_agent, is_safe_github_release_url, is_updater_newer, UpdaterReleaseInfo,
};
use crate::installer::download_file;
use std::ffi::OsString;
use std::fs::{self, File, OpenOptions, TryLockError};
use std::io::{self, Read};
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::Sender;
use std::sync::Arc;
use std::thread;
use std::time::Duration;

#[derive(Debug, Clone)]
pub enum SelfUpdateProgress {
    Downloading {
        downloaded_bytes: u64,
        total_bytes: u64,
        speed_bps: f64,
    },
    Verifying,
    Replacing,
    Done {
        new_version: String,
        exe_path: PathBuf,
    },
    Cancelled,
    Failed(String),
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum SelfUpdateOutcome {
    AlreadyUpToDate {
        current_version: String,
        latest_version: String,
    },
    Updated {
        previous_version: String,
        new_version: String,
        exe_path: PathBuf,
    },
}

/// Derives the deterministic sibling backup path for an executable (e.g.
/// `FantisFactoryUpdater.exe` -> `FantisFactoryUpdater.exe.old`).
pub fn old_exe_path(exe_path: &Path) -> PathBuf {
    let mut name: OsString = exe_path
        .file_name()
        .map(|n| n.to_os_string())
        .unwrap_or_else(|| OsString::from("FantisFactoryUpdater"));
    name.push(".old");
    exe_path.with_file_name(name)
}

/// Single non-blocking cleanup attempt for leftover `.old` backup binaries in CLI mode.
pub fn cleanup_old_binary_sync() {
    let Ok(exe) = std::env::current_exe() else {
        return;
    };
    let old = old_exe_path(&exe);
    if old.is_file() {
        let _ = fs::remove_file(&old);
    }
}

/// Removes a leftover `.old` backup binary in the background on GUI startup so Windows
/// has time to release the exited parent process handle with zero UI startup delay.
pub fn cleanup_old_binary_async() {
    let Ok(exe) = std::env::current_exe() else {
        return;
    };
    let old = old_exe_path(&exe);
    if !old.is_file() {
        return;
    }
    thread::spawn(move || {
        for _ in 0..20 {
            match fs::remove_file(&old) {
                Ok(()) => break,
                Err(e) if e.kind() == io::ErrorKind::NotFound => break,
                Err(_) => thread::sleep(Duration::from_millis(150)),
            }
        }
    });
}

fn validate_executable_magic_bytes(header: &[u8], expect_windows_pe: bool) -> Result<(), String> {
    if expect_windows_pe {
        if header.len() >= 2 && &header[..2] == b"MZ" {
            Ok(())
        } else {
            Err("Downloaded updater binary failed Windows PE header validation (expected 'MZ').".to_string())
        }
    } else if header.len() >= 4 && &header[..4] == b"\x7fELF" {
        Ok(())
    } else {
        Err("Downloaded updater binary failed Linux ELF header validation (expected '\\x7fELF').".to_string())
    }
}

fn validate_executable_file(path: &Path) -> Result<(), String> {
    let mut f = File::open(path)
        .map_err(|e| format!("Failed to open downloaded updater {}: {e}", path.display()))?;
    let mut header = [0u8; 4];
    let n = f
        .read(&mut header)
        .map_err(|e| format!("Failed to read downloaded updater header: {e}"))?;
    validate_executable_magic_bytes(&header[..n], cfg!(windows))
}

struct SelfUpdateLock {
    file: Option<File>,
    path: PathBuf,
}

impl SelfUpdateLock {
    fn acquire(exe_dir: &Path) -> Result<Self, String> {
        let lock_path = exe_dir.join(".ff_self_update.lock");
        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .create(true)
            .truncate(false)
            .open(&lock_path)
            .map_err(|e| {
                if e.kind() == io::ErrorKind::PermissionDenied {
                    format!(
                        "Cannot update in place because '{}' is not writable. Move the updater to a writable folder or download manually from GitHub.",
                        exe_dir.display()
                    )
                } else {
                    format!(
                        "Failed to open self-update lockfile {}: {e}",
                        lock_path.display()
                    )
                }
            })?;

        match file.try_lock() {
            Ok(()) => Ok(Self {
                file: Some(file),
                path: lock_path,
            }),
            Err(TryLockError::WouldBlock) => Err(
                "Another FantisFactory Updater self-update is already in progress.".to_string(),
            ),
            Err(TryLockError::Error(e)) => Err(format!(
                "Failed to lock self-update lockfile {}: {e}",
                lock_path.display()
            )),
        }
    }
}

impl Drop for SelfUpdateLock {
    fn drop(&mut self) {
        // Release the file handle BEFORE removing the file so Windows permits unlinking.
        self.file.take();
        let _ = fs::remove_file(&self.path);
    }
}

struct StagedFileGuard {
    staged_path: PathBuf,
    keep_on_drop: bool,
}

impl StagedFileGuard {
    fn new(staged_path: PathBuf) -> Self {
        Self {
            staged_path,
            keep_on_drop: false,
        }
    }

    fn disarm(&mut self) {
        self.keep_on_drop = true;
    }
}

impl Drop for StagedFileGuard {
    fn drop(&mut self) {
        if !self.keep_on_drop {
            let _ = fs::remove_file(&self.staged_path);
            let _ = fs::remove_file(self.staged_path.with_extension("part"));
        }
    }
}

/// Replaces `live_exe` with `staged_exe` by first moving `live_exe` to `old_backup`,
/// rolling back cleanly if moving `staged_exe` into place fails.
#[cfg_attr(not(windows), allow(dead_code))]
fn swap_self_binary_with_backup(
    live_exe: &Path,
    staged_exe: &Path,
    old_backup: &Path,
) -> Result<(), String> {
    if old_backup.exists() {
        fs::remove_file(old_backup).map_err(|e| {
            format!(
                "Failed to clear previous backup binary {}: {e}",
                old_backup.display()
            )
        })?;
    }

    fs::rename(live_exe, old_backup).map_err(|e| {
        format!(
            "Failed to stage current executable {} to backup {}: {e}",
            live_exe.display(),
            old_backup.display()
        )
    })?;

    if let Err(e) = fs::rename(staged_exe, live_exe) {
        match fs::rename(old_backup, live_exe) {
            Ok(()) => {
                return Err(format!(
                    "Failed to move new updater into {}: {e} (original executable restored).",
                    live_exe.display()
                ));
            }
            Err(rb_err) => {
                return Err(format!(
                    "CRITICAL: Failed to install new updater ({e}) AND rollback failed ({rb_err}). Your previous updater executable is preserved at: {}",
                    old_backup.display()
                ));
            }
        }
    }

    Ok(())
}

fn swap_self_binary(live_exe: &Path, staged_exe: &Path) -> Result<(), String> {
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let perms = fs::Permissions::from_mode(0o755);
        fs::set_permissions(staged_exe, perms).map_err(|e| {
            format!(
                "Failed to mark staged updater {} as executable: {e}",
                staged_exe.display()
            )
        })?;
        fs::rename(staged_exe, live_exe).map_err(|e| {
            format!(
                "Failed to replace updater executable {}: {e}",
                live_exe.display()
            )
        })?;
        Ok(())
    }
    #[cfg(windows)]
    {
        let old_backup = old_exe_path(live_exe);
        swap_self_binary_with_backup(live_exe, staged_exe, &old_backup)
    }
}

/// Validates, downloads, verifies (SHA-256 + PE/ELF magic), and atomically replaces
/// the currently running updater binary in place.
pub fn perform_self_update<F>(
    info: &UpdaterReleaseInfo,
    cancel: &AtomicBool,
    mut on_progress: F,
) -> Result<SelfUpdateOutcome, String>
where
    F: FnMut(SelfUpdateProgress),
{
    let current_ver = env!("CARGO_PKG_VERSION");
    if !is_updater_newer(current_ver, &info.version) {
        return Ok(SelfUpdateOutcome::AlreadyUpToDate {
            current_version: current_ver.to_string(),
            latest_version: info.version.clone(),
        });
    }

    // Fail closed: never self-replace an executable without cryptographic SHA-256 verification.
    let expected_sha256 = info.sha256.as_deref().ok_or_else(|| {
        format!(
            "Refusing to self-update to v{} without a verified SHA-256 checksum. Download manually from GitHub Releases.",
            info.version
        )
    })?;

    if !is_safe_github_release_url(&info.download_url) {
        return Err(format!(
            "Refusing to self-update from untrusted download URL: {}",
            info.download_url
        ));
    }

    let exe_path = std::env::current_exe()
        .map_err(|e| format!("Failed to locate current updater executable: {e}"))?;
    let exe_dir = exe_path.parent().ok_or_else(|| {
        format!(
            "Could not determine parent directory of current executable: {}",
            exe_path.display()
        )
    })?;

    let _lock = SelfUpdateLock::acquire(exe_dir)?;

    let staged_path = exe_dir.join(format!(".ff_updater_new.{}.bin", std::process::id()));
    let mut guard = StagedFileGuard::new(staged_path.clone());

    let agent = build_http_agent();
    download_file(
        &agent,
        &info.download_url,
        &staged_path,
        info.size_bytes,
        Some(expected_sha256),
        cancel,
        |dl, total, bps| {
            on_progress(SelfUpdateProgress::Downloading {
                downloaded_bytes: dl,
                total_bytes: total,
                speed_bps: bps,
            });
        },
    )?;

    if cancel.load(Ordering::Relaxed) {
        return Err("Cancelled".to_string());
    }

    on_progress(SelfUpdateProgress::Verifying);
    validate_executable_file(&staged_path)?;

    if cancel.load(Ordering::Relaxed) {
        return Err("Cancelled".to_string());
    }

    on_progress(SelfUpdateProgress::Replacing);
    swap_self_binary(&exe_path, &staged_path)?;
    guard.disarm();

    Ok(SelfUpdateOutcome::Updated {
        previous_version: current_ver.to_string(),
        new_version: info.version.clone(),
        exe_path,
    })
}

pub fn run_self_update_async(
    info: UpdaterReleaseInfo,
    cancel: Arc<AtomicBool>,
    tx: Sender<SelfUpdateProgress>,
    on_notify: impl Fn() + Send + Sync,
) {
    let send = |msg: SelfUpdateProgress| {
        let _ = tx.send(msg);
        on_notify();
    };

    match perform_self_update(&info, &cancel, &send) {
        Ok(SelfUpdateOutcome::Updated {
            new_version,
            exe_path,
            ..
        }) => {
            send(SelfUpdateProgress::Done {
                new_version,
                exe_path,
            });
        }
        Ok(SelfUpdateOutcome::AlreadyUpToDate {
            current_version, ..
        }) => {
            send(SelfUpdateProgress::Failed(format!(
                "Updater v{current_version} is already up to date."
            )));
        }
        Err(e) if e == "Cancelled" || cancel.load(Ordering::Relaxed) => {
            send(SelfUpdateProgress::Cancelled);
        }
        Err(e) => {
            send(SelfUpdateProgress::Failed(e));
        }
    }
}

pub fn relaunch_updated_binary(exe_path: &Path) -> Result<(), String> {
    Command::new(exe_path)
        .spawn()
        .map(|_| ())
        .map_err(|e| format!("Failed to launch {}: {e}", exe_path.display()))
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn unique_tmp_dir(tag: &str) -> PathBuf {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let dir = std::env::temp_dir().join(format!(
            "ff_self_update_test_{tag}_{}_{nonce}",
            std::process::id()
        ));
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn sample_updater_info(version: &str, url: &str, sha256: Option<&str>) -> UpdaterReleaseInfo {
        UpdaterReleaseInfo {
            version: version.to_string(),
            tag_name: format!("updater-v{version}"),
            release_url: format!(
                "https://github.com/drakkhis/fantisfactory/releases/tag/updater-v{version}"
            ),
            asset_name: "FantisFactoryUpdater-linux-x86_64".to_string(),
            download_url: url.to_string(),
            size_bytes: 1024,
            sha256: sha256.map(|s| s.to_string()),
        }
    }

    #[test]
    fn validates_pe_and_elf_magic_headers() {
        assert!(validate_executable_magic_bytes(b"MZ\x90\x00", true).is_ok());
        assert!(validate_executable_magic_bytes(b"\x7fELF", true).is_err());
        assert!(validate_executable_magic_bytes(b"M", true).is_err());

        assert!(validate_executable_magic_bytes(b"\x7fELF", false).is_ok());
        assert!(validate_executable_magic_bytes(b"MZ\x90\x00", false).is_err());
        assert!(validate_executable_magic_bytes(b"\x7fEL", false).is_err());
    }

    #[test]
    fn swaps_binary_with_backup_and_cleans_up_old() {
        let tmp = unique_tmp_dir("swap_backup");
        let live = tmp.join("FantisFactoryUpdater.exe");
        let staged = tmp.join(".ff_updater_new.bin");
        let old = old_exe_path(&live);

        assert_eq!(old, tmp.join("FantisFactoryUpdater.exe.old"));
        fs::write(&live, b"OLD_BINARY").unwrap();
        fs::write(&staged, b"NEW_BINARY").unwrap();

        swap_self_binary_with_backup(&live, &staged, &old).unwrap();
        assert_eq!(fs::read(&live).unwrap(), b"NEW_BINARY");
        assert_eq!(fs::read(&old).unwrap(), b"OLD_BINARY");
        assert!(!staged.exists());

        // Second swap should cleanly remove stale `.old` before renaming again.
        let staged2 = tmp.join(".ff_updater_new2.bin");
        fs::write(&staged2, b"NEWER_BINARY").unwrap();
        swap_self_binary_with_backup(&live, &staged2, &old).unwrap();
        assert_eq!(fs::read(&live).unwrap(), b"NEWER_BINARY");
        assert_eq!(fs::read(&old).unwrap(), b"NEW_BINARY");

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn rolls_back_when_new_binary_rename_fails() {
        let tmp = unique_tmp_dir("swap_rollback");
        let live = tmp.join("FantisFactoryUpdater.exe");
        let missing_staged = tmp.join("does_not_exist.bin");
        let old = old_exe_path(&live);

        fs::write(&live, b"ORIGINAL_BINARY").unwrap();

        let err = swap_self_binary_with_backup(&live, &missing_staged, &old).unwrap_err();
        assert!(err.contains("original executable restored"), "err={err}");
        assert_eq!(fs::read(&live).unwrap(), b"ORIGINAL_BINARY");
        assert!(!old.exists());

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn rejects_self_update_without_sha256() {
        let info = sample_updater_info(
            "99.0.0",
            "https://github.com/drakkhis/fantisfactory/releases/download/updater-v99.0.0/FantisFactoryUpdater-linux-x86_64",
            None,
        );
        let cancel = AtomicBool::new(false);
        let err = perform_self_update(&info, &cancel, |_| {}).unwrap_err();
        assert!(err.contains("SHA-256"), "err={err}");
    }

    #[test]
    fn rejects_untrusted_download_url() {
        let info = sample_updater_info(
            "99.0.0",
            "https://evil.example/FantisFactoryUpdater-linux-x86_64",
            Some("e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
        );
        let cancel = AtomicBool::new(false);
        let err = perform_self_update(&info, &cancel, |_| {}).unwrap_err();
        assert!(err.contains("untrusted download URL"), "err={err}");
    }

    #[test]
    fn self_update_lock_blocks_concurrent_runs() {
        let tmp = unique_tmp_dir("lock");
        let lock1 = SelfUpdateLock::acquire(&tmp).unwrap();
        let err = SelfUpdateLock::acquire(&tmp).err().unwrap();
        assert!(err.contains("already in progress"), "err={err}");

        drop(lock1);
        assert!(!tmp.join(".ff_self_update.lock").exists());

        let _lock2 = SelfUpdateLock::acquire(&tmp).unwrap();
        drop(_lock2);
        let _ = fs::remove_dir_all(&tmp);
    }
}
