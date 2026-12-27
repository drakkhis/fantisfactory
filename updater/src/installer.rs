use crate::config::TargetPlatform;
use crate::github::{build_http_agent, PluginId, ReleaseAssetInfo, MIN_SML_VERSION};
use semver::Version;
use std::fs::{self, File};
use std::io::{self, BufWriter, Read, Write};
use std::path::{Component, Path, PathBuf};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::Sender;
use std::time::{Duration, Instant};
use zip::ZipArchive;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PackSyncState {
    NotInstalled,
    UpdateAvailable,
    UpToDate,
}

#[derive(Debug, Clone)]
pub enum InstallProgress {
    PackStarted {
        plugin: PluginId,
        index: usize,
        total: usize,
    },
    Downloading {
        plugin: PluginId,
        downloaded_bytes: u64,
        total_bytes: u64,
        speed_bps: f64,
    },
    Extracting {
        plugin: PluginId,
        entry_index: usize,
        total_entries: usize,
    },
    PackFinished {
        plugin: PluginId,
        version: String,
    },
    Log(String),
    AllDone {
        installed_count: usize,
    },
    Cancelled,
    Failed(String),
}

pub fn format_bytes(bytes: u64) -> String {
    const KB: f64 = 1024.0;
    const MB: f64 = 1024.0 * 1024.0;
    const GB: f64 = 1024.0 * 1024.0 * 1024.0;
    let b = bytes as f64;
    if b >= GB {
        format!("{:.2} GB", b / GB)
    } else if b >= MB {
        format!("{:.1} MB", b / MB)
    } else if b >= KB {
        format!("{:.0} KB", b / KB)
    } else {
        format!("{bytes} B")
    }
}

/// Reads `SemVersion` (falling back to `VersionName`) from `<mods_dir>/<plugin>/<plugin>.uplugin`.
pub fn read_installed_version(mods_dir: &Path, plugin_folder: &str) -> Option<String> {
    let uplugin_path = mods_dir
        .join(plugin_folder)
        .join(format!("{plugin_folder}.uplugin"));
    let raw = fs::read_to_string(uplugin_path).ok()?;
    let json: serde_json::Value = serde_json::from_str(&raw).ok()?;
    json.get("SemVersion")
        .or_else(|| json.get("VersionName"))
        .and_then(|v| v.as_str())
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
}

pub fn needs_update(
    plugin: PluginId,
    installed: Option<&str>,
    latest: &str,
    force: bool,
) -> PackSyncState {
    let Some(inst) = installed else {
        return PackSyncState::NotInstalled;
    };
    if force {
        return PackSyncState::UpdateAvailable;
    }

    if plugin == PluginId::Sml {
        if let (Ok(v_inst), Ok(v_min)) = (Version::parse(inst), Version::parse(MIN_SML_VERSION)) {
            if v_inst < v_min {
                return PackSyncState::UpdateAvailable;
            }
            return PackSyncState::UpToDate;
        }
    }

    match (Version::parse(inst), Version::parse(latest)) {
        (Ok(v_inst), Ok(v_latest)) => {
            if v_inst < v_latest {
                PackSyncState::UpdateAvailable
            } else {
                PackSyncState::UpToDate
            }
        }
        _ => {
            if inst.trim() == latest.trim() {
                PackSyncState::UpToDate
            } else {
                PackSyncState::UpdateAvailable
            }
        }
    }
}

pub fn download_file<F>(
    agent: &ureq::Agent,
    url: &str,
    dest_path: &Path,
    expected_size: u64,
    cancel: &AtomicBool,
    mut on_progress: F,
) -> Result<u64, String>
where
    F: FnMut(u64, u64, f64),
{
    if cancel.load(Ordering::Relaxed) {
        return Err("Cancelled".to_string());
    }

    let resp = agent
        .get(url)
        .call()
        .map_err(|e| format!("HTTP request failed: {e}"))?;

    let content_len = resp
        .headers()
        .get("content-length")
        .and_then(|v| v.to_str().ok())
        .and_then(|s| s.parse::<u64>().ok())
        .filter(|&n| n > 0)
        .unwrap_or(expected_size);

    let part_path = dest_path.with_extension("part");
    let file = File::create(&part_path)
        .map_err(|e| format!("Failed to create temp download file {}: {e}", part_path.display()))?;
    let mut writer = BufWriter::with_capacity(256 * 1024, file);

    // IMPORTANT (ureq v3): Always stream via into_reader() — read_to_vec() caps at 10 MiB.
    let mut reader = resp.into_body().into_reader();
    let mut buf = vec![0u8; 64 * 1024];
    let mut downloaded: u64 = 0;
    let start = Instant::now();
    let mut last_emit = Instant::now();

    on_progress(0, content_len, 0.0);

    loop {
        if cancel.load(Ordering::Relaxed) {
            drop(writer);
            let _ = fs::remove_file(&part_path);
            return Err("Cancelled".to_string());
        }

        let n = reader.read(&mut buf).map_err(|e| {
            let _ = fs::remove_file(&part_path);
            format!("Network read error after {}: {e}", format_bytes(downloaded))
        })?;
        if n == 0 {
            break;
        }
        writer.write_all(&buf[..n]).map_err(|e| {
            let _ = fs::remove_file(&part_path);
            format!("Disk write error: {e}")
        })?;
        downloaded += n as u64;

        let now = Instant::now();
        if now.duration_since(last_emit) >= Duration::from_millis(50) {
            let elapsed = now.duration_since(start).as_secs_f64().max(0.001);
            on_progress(downloaded, content_len, downloaded as f64 / elapsed);
            last_emit = now;
        }
    }

    writer
        .flush()
        .map_err(|e| format!("Failed to flush downloaded file: {e}"))?;
    drop(writer);

    if downloaded == 0 {
        let _ = fs::remove_file(&part_path);
        return Err("Downloaded file was empty (0 bytes).".to_string());
    }

    fs::rename(&part_path, dest_path)
        .map_err(|e| format!("Failed to finalize temp download {}: {e}", dest_path.display()))?;

    let elapsed = start.elapsed().as_secs_f64().max(0.001);
    on_progress(downloaded, content_len.max(downloaded), downloaded as f64 / elapsed);
    Ok(downloaded)
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum StripMode {
    TargetPrefix,
    PluginFolderPrefix,
    None,
}

fn sanitize_relative_path(raw: &str) -> Result<PathBuf, String> {
    let mut out = PathBuf::new();
    for comp in Path::new(raw).components() {
        match comp {
            Component::Normal(part) => out.push(part),
            Component::CurDir => {}
            Component::ParentDir | Component::RootDir | Component::Prefix(_) => {
                return Err(format!("Blocked unsafe archive path (Zip Slip): {raw}"));
            }
        }
    }
    Ok(out)
}

/// Extracts either a multi-target `.smod` (stripping `Windows/` / `WindowsServer/` / `LinuxServer/`)
/// or a single-target `.zip` into `staging_dir`, defending against Zip Slip and verifying
/// `<plugin_folder>.uplugin` lands directly at `staging_dir/<plugin_folder>.uplugin`.
pub fn extract_plugin_archive<F>(
    archive_path: &Path,
    target: TargetPlatform,
    plugin_folder: &str,
    staging_dir: &Path,
    cancel: &AtomicBool,
    mut on_progress: F,
) -> Result<(), String>
where
    F: FnMut(usize, usize),
{
    let file = File::open(archive_path)
        .map_err(|e| format!("Failed to open archive {}: {e}", archive_path.display()))?;
    let mut archive = ZipArchive::new(file)
        .map_err(|e| format!("Invalid ZIP/.smod archive {}: {e}", archive_path.display()))?;

    let target_prefix = format!("{}/", target.smod_prefix());
    let plugin_prefix = format!("{plugin_folder}/");
    let expected_uplugin = format!("{plugin_folder}.uplugin");
    let expected_nested_uplugin = format!("{plugin_prefix}{expected_uplugin}");

    // First pass: detect layout and validate Zip Slip across every entry
    let mut has_target_prefix = false;
    let mut has_plugin_prefix = false;
    let total_entries = archive.len();

    for i in 0..total_entries {
        let entry = archive
            .by_index(i)
            .map_err(|e| format!("Failed reading archive index {i}: {e}"))?;
        let norm = entry.name().replace('\\', "/");
        if entry.enclosed_name().is_none() {
            return Err(format!("Blocked unsafe archive entry (Zip Slip): {}", entry.name()));
        }
        sanitize_relative_path(&norm)?;
        if norm.starts_with(&target_prefix) {
            has_target_prefix = true;
        }
        if norm.eq_ignore_ascii_case(&expected_nested_uplugin) {
            has_plugin_prefix = true;
        }
    }

    let strip_mode = if has_target_prefix {
        StripMode::TargetPrefix
    } else if has_plugin_prefix {
        StripMode::PluginFolderPrefix
    } else {
        StripMode::None
    };

    if staging_dir.exists() {
        fs::remove_dir_all(staging_dir)
            .map_err(|e| format!("Failed clearing staging dir: {e}"))?;
    }
    fs::create_dir_all(staging_dir)
        .map_err(|e| format!("Failed creating staging dir {}: {e}", staging_dir.display()))?;

    // Collect indices to extract so progress counts only target entries
    let mut selected_indices = Vec::new();
    for i in 0..total_entries {
        let entry = archive
            .by_index(i)
            .map_err(|e| format!("Failed reading archive index {i}: {e}"))?;
        let norm = entry.name().replace('\\', "/");
        let matches = match strip_mode {
            StripMode::TargetPrefix => norm.starts_with(&target_prefix),
            StripMode::PluginFolderPrefix => norm.starts_with(&plugin_prefix),
            StripMode::None => true,
        };
        if matches {
            selected_indices.push(i);
        }
    }

    if selected_indices.is_empty() {
        return Err(format!(
            "Archive {} did not contain any files for target '{}'.",
            archive_path.display(),
            target.smod_prefix()
        ));
    }

    let selected_total = selected_indices.len();
    for (idx, zip_idx) in selected_indices.into_iter().enumerate() {
        if cancel.load(Ordering::Relaxed) {
            return Err("Cancelled".to_string());
        }

        let mut entry = archive
            .by_index(zip_idx)
            .map_err(|e| format!("Failed reading archive entry #{zip_idx}: {e}"))?;
        let norm = entry.name().replace('\\', "/");
        let stripped = match strip_mode {
            StripMode::TargetPrefix => norm.strip_prefix(&target_prefix).unwrap_or(&norm),
            StripMode::PluginFolderPrefix => norm.strip_prefix(&plugin_prefix).unwrap_or(&norm),
            StripMode::None => norm.as_str(),
        };

        let rel = sanitize_relative_path(stripped)?;
        if rel.as_os_str().is_empty() {
            on_progress(idx + 1, selected_total);
            continue;
        }

        let out_path = staging_dir.join(&rel);
        if entry.is_dir() || norm.ends_with('/') {
            fs::create_dir_all(&out_path)
                .map_err(|e| format!("Failed creating dir {}: {e}", out_path.display()))?;
        } else {
            if let Some(parent) = out_path.parent() {
                fs::create_dir_all(parent)
                    .map_err(|e| format!("Failed creating parent dir {}: {e}", parent.display()))?;
            }
            let out_file = File::create(&out_path)
                .map_err(|e| format!("Failed creating file {}: {e}", out_path.display()))?;
            let mut writer = BufWriter::with_capacity(256 * 1024, out_file);
            io::copy(&mut entry, &mut writer)
                .map_err(|e| format!("Failed extracting {}: {e}", rel.display()))?;
            writer
                .flush()
                .map_err(|e| format!("Failed flushing {}: {e}", rel.display()))?;
        }

        on_progress(idx + 1, selected_total);
    }

    let uplugin_check = staging_dir.join(&expected_uplugin);
    if !uplugin_check.is_file() {
        return Err(format!(
            "Extraction completed but expected descriptor '{}' was not found in archive.",
            expected_uplugin
        ));
    }

    Ok(())
}

/// Atomically replaces `mods_dir/<plugin_folder>` with `staging_dir`, keeping a
/// same-volume backup inside `tmp_root` and rolling back if replacement fails.
pub fn swap_plugin_dir(
    mods_dir: &Path,
    tmp_root: &Path,
    plugin_folder: &str,
    staging_dir: &Path,
) -> Result<(), String> {
    if !staging_dir.is_dir() {
        return Err(format!(
            "Staging directory does not exist: {}",
            staging_dir.display()
        ));
    }

    let live_dir = mods_dir.join(plugin_folder);
    let backup_dir = tmp_root.join(format!("{plugin_folder}_backup"));

    if backup_dir.exists() {
        let _ = fs::remove_dir_all(&backup_dir);
    }

    let had_existing = live_dir.exists();
    if had_existing {
        fs::rename(&live_dir, &backup_dir).map_err(|e| {
            format!(
                "Could not move existing {} (is Satisfactory running or holding a file lock?): {e}",
                live_dir.display()
            )
        })?;
    }

    if let Err(err) = fs::rename(staging_dir, &live_dir) {
        // Attempt rollback so user's existing installation stays intact
        if had_existing && backup_dir.exists() {
            let _ = fs::rename(&backup_dir, &live_dir);
        }
        return Err(format!(
            "Failed to move new {} into place (rolled back previous install): {err}",
            live_dir.display()
        ));
    }

    if had_existing && backup_dir.exists() {
        let _ = fs::remove_dir_all(&backup_dir);
    }

    Ok(())
}

struct TmpGuard(PathBuf);
impl Drop for TmpGuard {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}

pub fn run_update_batch(
    mods_dir: &Path,
    target: TargetPlatform,
    packs: &[ReleaseAssetInfo],
    cancel: &AtomicBool,
    tx: &Sender<InstallProgress>,
    on_notify: impl Fn() + Send + Sync,
) {
    let send = |msg: InstallProgress| {
        let _ = tx.send(msg);
        on_notify();
    };

    if let Err(e) = fs::create_dir_all(mods_dir) {
        send(InstallProgress::Failed(format!(
            "Failed to create Mods directory {}: {e}",
            mods_dir.display()
        )));
        return;
    }

    let tmp_root = mods_dir.join(".ff_updater_tmp");
    if tmp_root.exists() {
        let _ = fs::remove_dir_all(&tmp_root);
    }
    if let Err(e) = fs::create_dir_all(&tmp_root) {
        send(InstallProgress::Failed(format!(
            "Failed to create temporary staging folder {}: {e}",
            tmp_root.display()
        )));
        return;
    }
    let _cleanup = TmpGuard(tmp_root.clone());

    let agent = build_http_agent();
    let total = packs.len();
    let mut installed_count = 0usize;

    for (idx, pack) in packs.iter().enumerate() {
        if cancel.load(Ordering::Relaxed) {
            send(InstallProgress::Log("Update cancelled by user.".to_string()));
            send(InstallProgress::Cancelled);
            return;
        }

        let folder = pack.plugin.folder_name();
        send(InstallProgress::PackStarted {
            plugin: pack.plugin,
            index: idx,
            total,
        });
        send(InstallProgress::Log(format!(
            "[{}/{}] Downloading {} ({})...",
            idx + 1,
            total,
            pack.asset_name,
            format_bytes(pack.size_bytes)
        )));

        let archive_path = tmp_root.join(&pack.asset_name);
        let dl_res = download_file(
            &agent,
            &pack.download_url,
            &archive_path,
            pack.size_bytes,
            cancel,
            |downloaded_bytes, total_bytes, speed_bps| {
                send(InstallProgress::Downloading {
                    plugin: pack.plugin,
                    downloaded_bytes,
                    total_bytes,
                    speed_bps,
                });
            },
        );

        match dl_res {
            Ok(bytes) => {
                send(InstallProgress::Log(format!(
                    "[{}/{}] Downloaded {} ({}). Extracting {}...",
                    idx + 1,
                    total,
                    pack.asset_name,
                    format_bytes(bytes),
                    target.smod_prefix()
                )));
            }
            Err(e) if e == "Cancelled" => {
                send(InstallProgress::Log("Download cancelled.".to_string()));
                send(InstallProgress::Cancelled);
                return;
            }
            Err(e) => {
                send(InstallProgress::Failed(format!(
                    "Failed downloading {}: {e}",
                    pack.asset_name
                )));
                return;
            }
        }

        let staging_dir = tmp_root.join(format!("{folder}_new"));
        let ext_res = extract_plugin_archive(
            &archive_path,
            target,
            folder,
            &staging_dir,
            cancel,
            |entry_index, total_entries| {
                send(InstallProgress::Extracting {
                    plugin: pack.plugin,
                    entry_index,
                    total_entries,
                });
            },
        );

        // Immediately delete downloaded archive to free disk space before next pack
        let _ = fs::remove_file(&archive_path);

        match ext_res {
            Ok(()) => {}
            Err(e) if e == "Cancelled" => {
                send(InstallProgress::Log("Extraction cancelled.".to_string()));
                send(InstallProgress::Cancelled);
                return;
            }
            Err(e) => {
                send(InstallProgress::Failed(format!(
                    "Failed extracting {}: {e}",
                    pack.asset_name
                )));
                return;
            }
        }

        if let Err(e) = swap_plugin_dir(mods_dir, &tmp_root, folder, &staging_dir) {
            send(InstallProgress::Failed(e));
            return;
        }

        installed_count += 1;
        send(InstallProgress::PackFinished {
            plugin: pack.plugin,
            version: pack.version.clone(),
        });
        send(InstallProgress::Log(format!(
            "[{}/{}] Installed {} v{} -> {}",
            idx + 1,
            total,
            folder,
            pack.version,
            mods_dir.join(folder).display()
        )));
    }

    send(InstallProgress::AllDone { installed_count });
}

#[cfg(test)]
mod tests {
    use super::*;
    use zip::write::SimpleFileOptions;
    use zip::ZipWriter;

    fn make_temp_dir(tag: &str) -> PathBuf {
        let dir = std::env::temp_dir().join(format!(
            "ff_updater_test_{tag}_{}_{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::create_dir_all(&dir).unwrap();
        dir
    }

    fn write_test_zip(path: &Path, entries: &[(&str, &[u8])]) {
        let f = File::create(path).unwrap();
        let mut zw = ZipWriter::new(f);
        let opts = SimpleFileOptions::default().compression_method(zip::CompressionMethod::Deflated);
        for (name, data) in entries {
            zw.start_file(*name, opts).unwrap();
            zw.write_all(data).unwrap();
        }
        zw.finish().unwrap();
    }

    #[test]
    fn semver_comparison_and_sml_threshold() {
        assert_eq!(
            needs_update(PluginId::FantisFactory, None, "0.9.13", false),
            PackSyncState::NotInstalled
        );
        assert_eq!(
            needs_update(PluginId::FantisFactory, Some("0.9.12"), "0.9.13", false),
            PackSyncState::UpdateAvailable
        );
        assert_eq!(
            needs_update(PluginId::FantisFactory, Some("0.9.13"), "0.9.13", false),
            PackSyncState::UpToDate
        );
        assert_eq!(
            needs_update(PluginId::FantisFactory, Some("0.9.13"), "0.9.13", true),
            PackSyncState::UpdateAvailable
        );
        // SML threshold checks >= 3.12.1
        assert_eq!(
            needs_update(PluginId::Sml, Some("3.11.0"), "3.12.1", false),
            PackSyncState::UpdateAvailable
        );
        assert_eq!(
            needs_update(PluginId::Sml, Some("3.12.1"), "3.12.2", false),
            PackSyncState::UpToDate
        );
    }

    #[test]
    fn extracts_multi_target_smod_and_strips_platform_prefix() {
        let tmp = make_temp_dir("smod");
        let zip_path = tmp.join("FantisFactory-0.9.13.smod");
        write_test_zip(
            &zip_path,
            &[
                ("Windows/FantisFactory.uplugin", br#"{"SemVersion":"0.9.13"}"#),
                ("Windows/Binaries/Win64/test.dll", b"win_dll"),
                ("LinuxServer/FantisFactory.uplugin", br#"{"SemVersion":"0.9.13"}"#),
                ("LinuxServer/Binaries/Linux/test.so", b"linux_so"),
            ],
        );

        let cancel = AtomicBool::new(false);
        let win_stage = tmp.join("stage_win");
        extract_plugin_archive(
            &zip_path,
            TargetPlatform::WindowsClient,
            "FantisFactory",
            &win_stage,
            &cancel,
            |_, _| {},
        )
        .unwrap();

        assert!(win_stage.join("FantisFactory.uplugin").is_file());
        assert_eq!(
            fs::read(win_stage.join("Binaries/Win64/test.dll")).unwrap(),
            b"win_dll"
        );
        assert!(!win_stage.join("Binaries/Linux/test.so").exists());

        let linux_stage = tmp.join("stage_linux");
        extract_plugin_archive(
            &zip_path,
            TargetPlatform::LinuxServer,
            "FantisFactory",
            &linux_stage,
            &cancel,
            |_, _| {},
        )
        .unwrap();
        assert!(linux_stage.join("FantisFactory.uplugin").is_file());
        assert_eq!(
            fs::read(linux_stage.join("Binaries/Linux/test.so")).unwrap(),
            b"linux_so"
        );
        assert!(!linux_stage.join("Binaries/Win64/test.dll").exists());

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn extracts_single_target_zip_and_rejects_zip_slip() {
        let tmp = make_temp_dir("single_zip");
        let sml_zip = tmp.join("SML-Windows.zip");
        write_test_zip(
            &sml_zip,
            &[
                ("SML.uplugin", br#"{"SemVersion":"3.12.1"}"#),
                ("Binaries/Win64/sml.dll", b"sml_bin"),
            ],
        );

        let cancel = AtomicBool::new(false);
        let stage = tmp.join("stage_sml");
        extract_plugin_archive(
            &sml_zip,
            TargetPlatform::WindowsClient,
            "SML",
            &stage,
            &cancel,
            |_, _| {},
        )
        .unwrap();
        assert!(stage.join("SML.uplugin").is_file());
        assert!(stage.join("Binaries/Win64/sml.dll").is_file());

        // Zip Slip archive must be rejected
        let evil_zip = tmp.join("evil.smod");
        write_test_zip(
            &evil_zip,
            &[
                ("Windows/FantisFactory.uplugin", br#"{"SemVersion":"0.1.0"}"#),
                ("../evil.txt", b"pwned"),
            ],
        );
        let evil_stage = tmp.join("stage_evil");
        let res = extract_plugin_archive(
            &evil_zip,
            TargetPlatform::WindowsClient,
            "FantisFactory",
            &evil_stage,
            &cancel,
            |_, _| {},
        );
        assert!(res.is_err());
        assert!(res.unwrap_err().contains("Zip Slip"));

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn atomic_swap_replaces_and_rolls_back_on_error() {
        let tmp = make_temp_dir("swap");
        let mods = tmp.join("Mods");
        let tmp_root = mods.join(".ff_updater_tmp");
        let existing = mods.join("FantisFactory");
        let staging = tmp_root.join("FantisFactory_new");
        fs::create_dir_all(&existing).unwrap();
        fs::create_dir_all(&staging).unwrap();
        fs::write(existing.join("FantisFactory.uplugin"), r#"{"SemVersion":"0.9.12"}"#).unwrap();
        fs::write(staging.join("FantisFactory.uplugin"), r#"{"SemVersion":"0.9.13"}"#).unwrap();

        swap_plugin_dir(&mods, &tmp_root, "FantisFactory", &staging).unwrap();
        assert_eq!(
            read_installed_version(&mods, "FantisFactory").as_deref(),
            Some("0.9.13")
        );

        // Attempt swap with missing staging dir -> must error without losing existing install
        let missing_stage = tmp_root.join("does_not_exist");
        assert!(swap_plugin_dir(&mods, &tmp_root, "FantisFactory", &missing_stage).is_err());
        assert_eq!(
            read_installed_version(&mods, "FantisFactory").as_deref(),
            Some("0.9.13")
        );

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn extracts_real_packaged_fauna_smod_if_present() {
        let repo_root = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .parent()
            .unwrap()
            .to_path_buf();
        let fauna_smod = repo_root.join("dist/FantisFactoryFauna-1.0.2.smod");
        if !fauna_smod.is_file() {
            return;
        }
        let tmp = make_temp_dir("real_fauna");
        let stage = tmp.join("stage");
        let cancel = AtomicBool::new(false);
        extract_plugin_archive(
            &fauna_smod,
            TargetPlatform::WindowsClient,
            "FantisFactoryFauna",
            &stage,
            &cancel,
            |_, _| {},
        )
        .unwrap();
        assert!(stage.join("FantisFactoryFauna.uplugin").is_file());
        assert!(stage.join("Content/Paks/Windows").is_dir());
        assert_eq!(
            read_installed_version(&tmp, "stage").is_none(),
            true
        );
        let _ = fs::remove_dir_all(&tmp);
    }
}
