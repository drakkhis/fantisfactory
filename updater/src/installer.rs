use crate::config::TargetPlatform;
use crate::github::{build_http_agent, PluginId, ReleaseAssetInfo, MIN_SML_VERSION};
use semver::Version;
use std::fs::{self, File, OpenOptions, TryLockError};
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

const MAX_UNCOMPRESSED_BYTES: u64 = 4 * 1024 * 1024 * 1024; // 4 GiB zip-bomb ceiling

/// Minimal, dependency-free FIPS 180-4 SHA-256 streaming hasher.
struct Sha256 {
    state: [u32; 8],
    total_bytes: u64,
    buf: [u8; 64],
    buf_len: usize,
}

impl Sha256 {
    const K: [u32; 64] = [
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
        0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
        0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
        0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
        0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
        0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
        0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
        0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
    ];

    fn new() -> Self {
        Self {
            state: [
                0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19,
            ],
            total_bytes: 0,
            buf: [0u8; 64],
            buf_len: 0,
        }
    }

    fn compress(&mut self, block: &[u8; 64]) {
        let mut w = [0u32; 64];
        let (words, _) = block.as_chunks::<4>();
        for (slot, chunk) in w[..16].iter_mut().zip(words) {
            *slot = u32::from_be_bytes(*chunk);
        }
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16]
                .wrapping_add(s0)
                .wrapping_add(w[i - 7])
                .wrapping_add(s1);
        }

        let [mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut h] = self.state;
        for (&k, &wi) in Self::K.iter().zip(w.iter()) {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ ((!e) & g);
            let temp1 = h
                .wrapping_add(s1)
                .wrapping_add(ch)
                .wrapping_add(k)
                .wrapping_add(wi);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let temp2 = s0.wrapping_add(maj);

            h = g;
            g = f;
            f = e;
            e = d.wrapping_add(temp1);
            d = c;
            c = b;
            b = a;
            a = temp1.wrapping_add(temp2);
        }

        let delta = [a, b, c, d, e, f, g, h];
        for (st, add) in self.state.iter_mut().zip(delta) {
            *st = st.wrapping_add(add);
        }
    }

    fn update(&mut self, mut data: &[u8]) {
        self.total_bytes = self.total_bytes.wrapping_add(data.len() as u64);
        if self.buf_len > 0 {
            let take = (64 - self.buf_len).min(data.len());
            self.buf[self.buf_len..self.buf_len + take].copy_from_slice(&data[..take]);
            self.buf_len += take;
            data = &data[take..];
            if self.buf_len == 64 {
                let block = self.buf;
                self.compress(&block);
                self.buf_len = 0;
            }
        }
        let (blocks, rem) = data.as_chunks::<64>();
        for block in blocks {
            self.compress(block);
        }
        if !rem.is_empty() {
            self.buf[..rem.len()].copy_from_slice(rem);
            self.buf_len = rem.len();
        }
    }

    fn finalize_hex(mut self) -> String {
        let bit_len = self.total_bytes.wrapping_mul(8);
        self.buf[self.buf_len] = 0x80;
        self.buf_len += 1;
        if self.buf_len > 56 {
            self.buf[self.buf_len..64].fill(0);
            let block = self.buf;
            self.compress(&block);
            self.buf_len = 0;
        }
        self.buf[self.buf_len..56].fill(0);
        self.buf[56..64].copy_from_slice(&bit_len.to_be_bytes());
        let block = self.buf;
        self.compress(&block);

        let mut hex = String::with_capacity(64);
        for word in self.state {
            use std::fmt::Write as _;
            let _ = write!(&mut hex, "{word:08x}");
        }
        hex
    }
}

fn stream_reader_to_file<R, F>(
    mut reader: R,
    dest_path: &Path,
    content_len: u64,
    expected_sha256: Option<&str>,
    cancel: &AtomicBool,
    mut on_progress: F,
) -> Result<u64, String>
where
    R: Read,
    F: FnMut(u64, u64, f64),
{
    let part_path = dest_path.with_extension("part");
    let file = File::create(&part_path)
        .map_err(|e| format!("Failed to create temp download file {}: {e}", part_path.display()))?;
    let mut writer = BufWriter::with_capacity(256 * 1024, file);
    let mut hasher = expected_sha256.map(|_| Sha256::new());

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

        let n = match reader.read(&mut buf) {
            Ok(n) => n,
            Err(e) => {
                drop(writer);
                let _ = fs::remove_file(&part_path);
                if cancel.load(Ordering::Relaxed) {
                    return Err("Cancelled".to_string());
                }
                return Err(format!(
                    "Network read error after {}: {e}",
                    format_bytes(downloaded)
                ));
            }
        };
        if n == 0 {
            break;
        }
        writer.write_all(&buf[..n]).map_err(|e| {
            let _ = fs::remove_file(&part_path);
            format!("Disk write error: {e}")
        })?;
        if let Some(h) = &mut hasher {
            h.update(&buf[..n]);
        }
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

    if content_len > 0 && downloaded != content_len {
        let _ = fs::remove_file(&part_path);
        return Err(format!(
            "Incomplete download: expected {} ({content_len} bytes), got {} ({downloaded} bytes).",
            format_bytes(content_len),
            format_bytes(downloaded)
        ));
    }

    if let (Some(expected), Some(h)) = (expected_sha256, hasher) {
        let actual = h.finalize_hex();
        if !actual.eq_ignore_ascii_case(expected) {
            let _ = fs::remove_file(&part_path);
            return Err(format!(
                "SHA-256 checksum mismatch for {}: expected {expected}, got {actual}",
                dest_path.display()
            ));
        }
    }

    fs::rename(&part_path, dest_path)
        .map_err(|e| format!("Failed to finalize temp download {}: {e}", dest_path.display()))?;

    let elapsed = start.elapsed().as_secs_f64().max(0.001);
    on_progress(downloaded, content_len.max(downloaded), downloaded as f64 / elapsed);
    Ok(downloaded)
}

pub fn download_file<F>(
    agent: &ureq::Agent,
    url: &str,
    dest_path: &Path,
    expected_size: u64,
    expected_sha256: Option<&str>,
    cancel: &AtomicBool,
    on_progress: F,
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

    let has_content_encoding = resp.headers().get("content-encoding").is_some();
    let content_len = if has_content_encoding {
        expected_size
    } else {
        resp.headers()
            .get("content-length")
            .and_then(|v| v.to_str().ok())
            .and_then(|s| s.parse::<u64>().ok())
            .filter(|&n| n > 0)
            .unwrap_or(expected_size)
    };

    // IMPORTANT (ureq v3): Always stream via into_reader() — read_to_vec() caps at 10 MiB.
    stream_reader_to_file(
        resp.into_body().into_reader(),
        dest_path,
        content_len,
        expected_sha256,
        cancel,
        on_progress,
    )
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum StripMode {
    TargetPrefix,
    PluginFolderPrefix,
    None,
}

fn strip_ascii_prefix_ignore_case<'a>(s: &'a str, prefix: &str) -> Option<&'a str> {
    if s.len() >= prefix.len()
        && s.is_char_boundary(prefix.len())
        && s[..prefix.len()].eq_ignore_ascii_case(prefix)
    {
        Some(&s[prefix.len()..])
    } else {
        None
    }
}

fn safe_archive_filename(raw_name: &str) -> Result<String, String> {
    let normalized = raw_name.replace('\\', "/");
    let path = Path::new(&normalized);
    if path.components().count() != 1 {
        return Err(format!("Blocked unsafe archive filename: {raw_name}"));
    }
    let file_name = path
        .file_name()
        .and_then(|n| n.to_str())
        .filter(|n| !n.is_empty() && *n != "." && *n != "..")
        .ok_or_else(|| format!("Blocked unsafe archive filename: {raw_name}"))?;
    Ok(file_name.to_string())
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
/// or a single-target `.zip` into `staging_dir`, defending against Zip Slip, Zip Bombs, and
/// verifying `<plugin_folder>.uplugin` lands directly at `staging_dir/<plugin_folder>.uplugin`.
pub fn extract_plugin_archive<F>(
    archive_path: &Path,
    target: TargetPlatform,
    plugin_folder: &str,
    staging_dir: &Path,
    cancel: &AtomicBool,
    on_progress: F,
) -> Result<(), String>
where
    F: FnMut(usize, usize),
{
    extract_plugin_archive_with_limit(
        archive_path,
        target,
        plugin_folder,
        staging_dir,
        MAX_UNCOMPRESSED_BYTES,
        cancel,
        on_progress,
    )
}

fn extract_plugin_archive_with_limit<F>(
    archive_path: &Path,
    target: TargetPlatform,
    plugin_folder: &str,
    staging_dir: &Path,
    max_uncompressed_bytes: u64,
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
        if strip_ascii_prefix_ignore_case(&norm, &target_prefix).is_some() {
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
            StripMode::TargetPrefix => strip_ascii_prefix_ignore_case(&norm, &target_prefix).is_some(),
            StripMode::PluginFolderPrefix => strip_ascii_prefix_ignore_case(&norm, &plugin_prefix).is_some(),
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
    let mut total_extracted: u64 = 0;
    for (idx, zip_idx) in selected_indices.into_iter().enumerate() {
        if cancel.load(Ordering::Relaxed) {
            return Err("Cancelled".to_string());
        }

        let entry = archive
            .by_index(zip_idx)
            .map_err(|e| format!("Failed reading archive entry #{zip_idx}: {e}"))?;
        let norm = entry.name().replace('\\', "/");
        let stripped = match strip_mode {
            StripMode::TargetPrefix => strip_ascii_prefix_ignore_case(&norm, &target_prefix).unwrap_or(&norm),
            StripMode::PluginFolderPrefix => strip_ascii_prefix_ignore_case(&norm, &plugin_prefix).unwrap_or(&norm),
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
            let remaining = max_uncompressed_bytes.saturating_sub(total_extracted);
            let mut limited = entry.take(remaining.saturating_add(1));
            let copied = io::copy(&mut limited, &mut writer)
                .map_err(|e| format!("Failed extracting {}: {e}", rel.display()))?;
            total_extracted = total_extracted.saturating_add(copied);
            if total_extracted > max_uncompressed_bytes {
                drop(writer);
                let _ = fs::remove_dir_all(staging_dir);
                return Err(format!(
                    "Archive {} exceeded maximum uncompressed size limit ({}).",
                    archive_path.display(),
                    format_bytes(max_uncompressed_bytes)
                ));
            }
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

pub struct UpdateLock {
    _file: File,
}

/// Acquires an exclusive OS lock on `<mods_dir>/.ff_updater.lock` so concurrent
/// updater instances cannot race on `.ff_updater_tmp` or live plugin swaps.
pub fn acquire_update_lock(mods_dir: &Path) -> Result<UpdateLock, String> {
    let lock_path = mods_dir.join(".ff_updater.lock");
    let file = OpenOptions::new()
        .read(true)
        .write(true)
        .create(true)
        .truncate(false)
        .open(&lock_path)
        .map_err(|e| format!("Failed to open update lockfile {}: {e}", lock_path.display()))?;

    match file.try_lock() {
        Ok(()) => Ok(UpdateLock { _file: file }),
        Err(TryLockError::WouldBlock) => Err(format!(
            "Another FantisFactory Updater instance is already modifying {} (lock held on {}).",
            mods_dir.display(),
            lock_path.display()
        )),
        Err(TryLockError::Error(e)) => Err(format!(
            "Failed to acquire exclusive lock on {}: {e}",
            lock_path.display()
        )),
    }
}

fn rollback_backup_dir(live_dir: &Path, backup_dir: &Path, move_err: &io::Error) -> String {
    match fs::rename(backup_dir, live_dir) {
        Ok(()) => format!(
            "Failed to move new {} into place (rolled back previous install): {move_err}",
            live_dir.display()
        ),
        Err(rollback_err) => format!(
            "Failed to move new {} into place ({move_err}), AND rollback failed ({rollback_err}). Previous install backup was preserved at: {}",
            live_dir.display(),
            backup_dir.display()
        ),
    }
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

    let had_existing = live_dir.exists();
    if had_existing && backup_dir.exists() {
        fs::remove_dir_all(&backup_dir).map_err(|e| {
            format!(
                "Could not clear stale backup directory {}: {e}",
                backup_dir.display()
            )
        })?;
    }

    if had_existing {
        fs::rename(&live_dir, &backup_dir).map_err(|e| {
            format!(
                "Could not move existing {} (is Satisfactory running or holding a file lock?): {e}",
                live_dir.display()
            )
        })?;
    }

    if let Err(err) = fs::rename(staging_dir, &live_dir) {
        if had_existing && backup_dir.exists() {
            return Err(rollback_backup_dir(&live_dir, &backup_dir, &err));
        }
        return Err(format!(
            "Failed to move new {} into place: {err}",
            live_dir.display()
        ));
    }

    if had_existing && backup_dir.exists() {
        let _ = fs::remove_dir_all(&backup_dir);
    }

    Ok(())
}

struct TmpGuard {
    path: PathBuf,
    keep_on_drop: bool,
}

impl TmpGuard {
    fn new(path: PathBuf) -> Self {
        Self {
            path,
            keep_on_drop: false,
        }
    }

    fn disarm(&mut self) {
        self.keep_on_drop = true;
    }
}

impl Drop for TmpGuard {
    fn drop(&mut self) {
        if !self.keep_on_drop {
            let _ = fs::remove_dir_all(&self.path);
        }
    }
}

fn prepare_tmp_root(mods_dir: &Path, tmp_root: &Path) -> Result<(), String> {
    if tmp_root.exists() {
        if let Ok(entries) = fs::read_dir(tmp_root) {
            for entry in entries.flatten() {
                let p = entry.path();
                let name = entry.file_name();
                let name_str = name.to_string_lossy();
                if let Some(plugin_folder) = name_str.strip_suffix("_backup") {
                    if !mods_dir.join(plugin_folder).exists() {
                        continue;
                    }
                }
                if p.is_dir() {
                    let _ = fs::remove_dir_all(&p);
                } else {
                    let _ = fs::remove_file(&p);
                }
            }
        }
    }
    fs::create_dir_all(tmp_root).map_err(|e| {
        format!(
            "Failed to create temporary staging folder {}: {e}",
            tmp_root.display()
        )
    })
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

    // Hold exclusive lock for the full lifetime of the batch (dropped AFTER TmpGuard).
    let _lock = match acquire_update_lock(mods_dir) {
        Ok(lock) => lock,
        Err(e) => {
            send(InstallProgress::Failed(e));
            return;
        }
    };

    let tmp_root = mods_dir.join(".ff_updater_tmp");
    if let Err(e) = prepare_tmp_root(mods_dir, &tmp_root) {
        send(InstallProgress::Failed(e));
        return;
    }
    let mut cleanup = TmpGuard::new(tmp_root.clone());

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

        let safe_name = match safe_archive_filename(&pack.asset_name) {
            Ok(name) => name,
            Err(e) => {
                send(InstallProgress::Failed(e));
                return;
            }
        };
        let archive_path = tmp_root.join(&safe_name);
        let dl_res = download_file(
            &agent,
            &pack.download_url,
            &archive_path,
            pack.size_bytes,
            pack.sha256.as_deref(),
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
            let backup_dir = tmp_root.join(format!("{folder}_backup"));
            if backup_dir.exists() {
                cleanup.disarm();
            }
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
    fn update_lock_blocks_concurrent_runs_and_releases_on_drop() {
        let tmp = make_temp_dir("lock");
        let lock1 = acquire_update_lock(&tmp).expect("first lock should succeed");
        let err = acquire_update_lock(&tmp)
            .err()
            .expect("second concurrent lock must fail");
        assert!(
            err.contains("already modifying") && err.contains(".ff_updater.lock"),
            "unexpected contention error: {err}"
        );

        drop(lock1);
        let lock2 = acquire_update_lock(&tmp).expect("lock after drop should succeed");
        drop(lock2);
        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn rollback_failure_reports_preserved_backup_and_disarms_tmp_guard() {
        let tmp = make_temp_dir("rollback_fail");
        let tmp_root = tmp.join(".ff_updater_tmp");
        let backup_dir = tmp_root.join("FantisFactory_backup");
        fs::create_dir_all(&backup_dir).unwrap();
        fs::write(backup_dir.join("FantisFactory.uplugin"), r#"{"SemVersion":"0.9.19"}"#).unwrap();

        // Missing parent directory guarantees fs::rename(backup_dir, bad_live_dir) fails deterministically
        let bad_live_dir = tmp.join("missing_parent").join("FantisFactory");
        let sim_err = io::Error::new(io::ErrorKind::PermissionDenied, "simulated lock");
        let msg = rollback_backup_dir(&bad_live_dir, &backup_dir, &sim_err);
        assert!(
            !msg.contains("rolled back previous install"),
            "must not falsely claim rollback succeeded: {msg}"
        );
        assert!(
            msg.contains("rollback failed") && msg.contains(&backup_dir.display().to_string()),
            "must surface preserved backup path: {msg}"
        );
        assert!(backup_dir.is_dir());

        // Disarmed TmpGuard preserves backup_dir on drop
        {
            let mut guard = TmpGuard::new(tmp_root.clone());
            guard.disarm();
        }
        assert!(backup_dir.join("FantisFactory.uplugin").is_file());

        // Armed TmpGuard removes tmp_root on drop
        {
            let _guard = TmpGuard::new(tmp_root.clone());
        }
        assert!(!tmp_root.exists());

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn sha256_matches_nist_vectors() {
        let h_empty = Sha256::new().finalize_hex();
        assert_eq!(
            h_empty,
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        );

        let mut h_abc = Sha256::new();
        h_abc.update(b"abc");
        assert_eq!(
            h_abc.finalize_hex(),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
        );

        // 56-byte input exercises 2-block padding boundary
        let mut h_two = Sha256::new();
        h_two.update(b"abcdbcdecdefdefgefghfghighijhijk");
        h_two.update(b"ijkljklmklmnlmnomnopnopq");
        assert_eq!(
            h_two.finalize_hex(),
            "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1"
        );
    }

    #[test]
    fn stream_reader_verifies_content_length_and_sha256() {
        let tmp = make_temp_dir("stream_verify");
        let cancel = AtomicBool::new(false);
        let payload = b"abc";
        let good_sha = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";

        // Matching length & SHA-256 succeeds
        let ok_path = tmp.join("ok.smod");
        let n = stream_reader_to_file(
            &payload[..],
            &ok_path,
            3,
            Some(good_sha),
            &cancel,
            |_, _, _| {},
        )
        .expect("matching length and checksum should succeed");
        assert_eq!(n, 3);
        assert_eq!(fs::read(&ok_path).unwrap(), payload);

        // Truncated stream (content_len > downloaded) fails and cleans .part
        let trunc_path = tmp.join("trunc.smod");
        let err = stream_reader_to_file(
            &payload[..],
            &trunc_path,
            10,
            Some(good_sha),
            &cancel,
            |_, _, _| {},
        )
        .unwrap_err();
        assert!(err.contains("Incomplete download"), "unexpected error: {err}");
        assert!(!trunc_path.exists());
        assert!(!trunc_path.with_extension("part").exists());

        // Mismatched SHA-256 fails and cleans .part
        let bad_sha = "0000000000000000000000000000000000000000000000000000000000000000";
        let corrupt_path = tmp.join("corrupt.smod");
        let err = stream_reader_to_file(
            &payload[..],
            &corrupt_path,
            3,
            Some(bad_sha),
            &cancel,
            |_, _, _| {},
        )
        .unwrap_err();
        assert!(err.contains("SHA-256 checksum mismatch"), "unexpected error: {err}");
        assert!(!corrupt_path.exists());
        assert!(!corrupt_path.with_extension("part").exists());

        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn extracts_case_insensitive_plugin_folder_prefix() {
        let tmp = make_temp_dir("case_prefix");
        let zip_path = tmp.join("SML-Windows.zip");
        write_test_zip(
            &zip_path,
            &[
                ("sml/SML.uplugin", br#"{"SemVersion":"3.12.1"}"#),
                ("Sml/Binaries/Win64/sml.dll", b"sml_bin"),
            ],
        );

        let stage = tmp.join("stage");
        let cancel = AtomicBool::new(false);
        extract_plugin_archive(
            &zip_path,
            TargetPlatform::WindowsClient,
            "SML",
            &stage,
            &cancel,
            |_, _| {},
        )
        .expect("case-insensitive plugin folder prefix must extract cleanly");

        assert!(stage.join("SML.uplugin").is_file());
        assert_eq!(fs::read(stage.join("Binaries/Win64/sml.dll")).unwrap(), b"sml_bin");
        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn rejects_zip_bomb_exceeding_uncompressed_limit() {
        let tmp = make_temp_dir("zip_bomb");
        let zip_path = tmp.join("bomb.smod");
        let big_zeros = vec![0u8; 4096];
        write_test_zip(
            &zip_path,
            &[
                ("Windows/FantisFactory.uplugin", br#"{"SemVersion":"0.9.20"}"#),
                ("Windows/Content/bomb.bin", &big_zeros),
            ],
        );

        let stage = tmp.join("stage_bomb");
        let cancel = AtomicBool::new(false);
        let err = extract_plugin_archive_with_limit(
            &zip_path,
            TargetPlatform::WindowsClient,
            "FantisFactory",
            &stage,
            1024,
            &cancel,
            |_, _| {},
        )
        .unwrap_err();
        assert!(err.contains("maximum uncompressed size limit"), "unexpected error: {err}");
        assert!(!stage.exists());
        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn safe_archive_filename_rejects_traversal_and_accepts_plain_names() {
        assert_eq!(
            safe_archive_filename("FantisFactory-0.9.20.smod").unwrap(),
            "FantisFactory-0.9.20.smod"
        );
        assert!(safe_archive_filename("../evil.smod").is_err());
        assert!(safe_archive_filename("FantisFactory-1/../../evil.smod").is_err());
        assert!(safe_archive_filename(r"sub\evil.smod").is_err());
        assert!(safe_archive_filename("").is_err());
        assert!(safe_archive_filename("..").is_err());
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
        assert!(read_installed_version(&tmp, "stage").is_none());
        let _ = fs::remove_dir_all(&tmp);
    }
}
