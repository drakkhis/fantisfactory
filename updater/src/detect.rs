use crate::config::TargetPlatform;
use std::collections::HashSet;
use std::fs;
use std::path::{Path, PathBuf};
use sysinfo::{ProcessRefreshKind, ProcessesToUpdate, System, UpdateKind};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DetectedInstall {
    pub path: PathBuf,
    pub label: String,
    pub is_server: bool,
}

/// Normalizes a user-chosen folder (game root, `FactoryGame`, or `Mods`) into the
/// actual mods target directory.
pub fn normalize_mods_dir(input: &Path) -> PathBuf {
    let file_name_lower = input
        .file_name()
        .map(|n| n.to_string_lossy().to_ascii_lowercase());

    if matches!(file_name_lower.as_deref(), Some("mods")) {
        return input.to_path_buf();
    }

    if input.join("FantisFactory").is_dir() || input.join("SML").is_dir() {
        return input.to_path_buf();
    }

    if input.join("FactoryGame").is_dir() {
        return input.join("FactoryGame").join("Mods");
    }

    if matches!(file_name_lower.as_deref(), Some("factorygame")) && input.is_dir() {
        return input.join("Mods");
    }

    input.to_path_buf()
}

/// Extracts every `"path"` value from a Valve VDF `libraryfolders.vdf` document.
pub fn parse_steam_library_folders(vdf_text: &str) -> Vec<PathBuf> {
    let mut paths = Vec::new();
    for line in vdf_text.lines() {
        let trimmed = line.trim();
        let tokens = extract_vdf_quoted_tokens(trimmed);
        if tokens.len() >= 2 && tokens[0].eq_ignore_ascii_case("path") {
            let unescaped = tokens[1].replace("\\\\", "\\");
            if !unescaped.is_empty() {
                paths.push(PathBuf::from(unescaped));
            }
        }
    }
    paths
}

fn extract_vdf_quoted_tokens(line: &str) -> Vec<String> {
    let mut tokens = Vec::new();
    let mut chars = line.chars().peekable();
    while let Some(c) = chars.next() {
        if c == '"' {
            let mut val = String::new();
            while let Some(ch) = chars.next() {
                if ch == '\\' {
                    if let Some(&next) = chars.peek() {
                        if next == '"' || next == '\\' {
                            val.push('\\');
                            val.push(chars.next().unwrap());
                            continue;
                        }
                    }
                    val.push(ch);
                } else if ch == '"' {
                    break;
                } else {
                    val.push(ch);
                }
            }
            tokens.push(val);
        }
    }
    tokens
}

pub fn detect_installations(target: TargetPlatform) -> Vec<DetectedInstall> {
    let mut candidates: Vec<DetectedInstall> = Vec::new();

    #[cfg(windows)]
    collect_windows_candidates(&mut candidates);

    #[cfg(unix)]
    collect_unix_candidates(&mut candidates);

    // Deduplicate by canonical path (or raw path when Mods/ doesn't exist yet)
    let mut seen: HashSet<PathBuf> = HashSet::new();
    let mut deduped = Vec::new();
    for item in candidates {
        let key = fs::canonicalize(&item.path).unwrap_or_else(|_| item.path.clone());
        if seen.insert(key) {
            deduped.push(item);
        }
    }

    // Prioritize entries matching the currently selected target mode (client vs server)
    let want_server = target.is_server();
    deduped.sort_by_key(|item| if item.is_server == want_server { 0 } else { 1 });
    deduped
}

fn push_steam_library_matches(lib_root: &Path, out: &mut Vec<DetectedInstall>) {
    let common = lib_root.join("steamapps").join("common");
    let client_fg = common.join("Satisfactory").join("FactoryGame");
    if client_fg.is_dir() {
        out.push(DetectedInstall {
            path: client_fg.join("Mods"),
            label: "Steam — Satisfactory".to_string(),
            is_server: false,
        });
    }

    let server_fg = common
        .join("SatisfactoryDedicatedServer")
        .join("FactoryGame");
    if server_fg.is_dir() {
        out.push(DetectedInstall {
            path: server_fg.join("Mods"),
            label: "Steam — Dedicated Server".to_string(),
            is_server: true,
        });
    }
}

fn collect_satisswap_profiles(base_dir: &Path, out: &mut Vec<DetectedInstall>) {
    let profiles_dir = base_dir.join("SatisSwap").join("profiles");
    let Ok(entries) = fs::read_dir(profiles_dir) else {
        return;
    };
    let mut dirs: Vec<PathBuf> = entries
        .flatten()
        .map(|e| e.path())
        .filter(|p| p.is_dir())
        .collect();
    dirs.sort();
    for dir in dirs {
        if let Some(name) = dir.file_name().map(|n| n.to_string_lossy().into_owned()) {
            out.push(DetectedInstall {
                path: dir,
                label: format!("SatisSwap — {name}"),
                is_server: false,
            });
        }
    }
}

#[cfg(windows)]
fn collect_windows_candidates(out: &mut Vec<DetectedInstall>) {
    use winreg::enums::{HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE};
    use winreg::RegKey;

    let mut steam_roots: Vec<PathBuf> = Vec::new();
    if let Ok(hkcu) = RegKey::predef(HKEY_CURRENT_USER).open_subkey("Software\\Valve\\Steam") {
        if let Ok(path) = hkcu.get_value::<String, _>("SteamPath") {
            steam_roots.push(PathBuf::from(path));
        }
    }
    if let Ok(hklm) =
        RegKey::predef(HKEY_LOCAL_MACHINE).open_subkey("SOFTWARE\\WOW6432Node\\Valve\\Steam")
    {
        if let Ok(path) = hklm.get_value::<String, _>("InstallPath") {
            steam_roots.push(PathBuf::from(path));
        }
    }

    for steam_root in &steam_roots {
        push_steam_library_matches(steam_root, out);
        let vdf = steam_root.join("steamapps").join("libraryfolders.vdf");
        if let Ok(content) = fs::read_to_string(&vdf) {
            for lib in parse_steam_library_folders(&content) {
                push_steam_library_matches(&lib, out);
            }
        }
    }

    // Epic Games manifests (%ProgramData%\Epic\EpicGamesLauncher\Data\Manifests\*.item)
    if let Ok(program_data) = std::env::var("ProgramData") {
        let manifests = PathBuf::from(program_data)
            .join("Epic")
            .join("EpicGamesLauncher")
            .join("Data")
            .join("Manifests");
        if let Ok(entries) = fs::read_dir(manifests) {
            for entry in entries.flatten() {
                let p = entry.path();
                if p.extension().and_then(|e| e.to_str()) != Some("item") {
                    continue;
                }
                let Ok(raw) = fs::read_to_string(&p) else {
                    continue;
                };
                let Ok(val) = serde_json::from_str::<serde_json::Value>(&raw) else {
                    continue;
                };
                let app_name = val.get("AppName").and_then(|v| v.as_str()).unwrap_or("");
                let display_name = val
                    .get("DisplayName")
                    .and_then(|v| v.as_str())
                    .unwrap_or("");
                let is_sat = app_name.starts_with("Crab")
                    || display_name.to_ascii_lowercase().contains("satisfactory");
                if is_sat {
                    if let Some(loc) = val.get("InstallLocation").and_then(|v| v.as_str()) {
                        let fg = PathBuf::from(loc).join("FactoryGame");
                        if fg.is_dir() {
                            let is_server = display_name.to_ascii_lowercase().contains("server");
                            out.push(DetectedInstall {
                                path: fg.join("Mods"),
                                label: format!("Epic — {display_name}"),
                                is_server,
                            });
                        }
                    }
                }
            }
        }
    }

    // Common fallback drives & folders
    let fallbacks = [
        ("C:\\Program Files (x86)\\Steam\\steamapps\\common\\Satisfactory", "Steam — Satisfactory", false),
        ("C:\\Program Files\\Epic Games\\Satisfactory", "Epic — Satisfactory", false),
        ("C:\\Program Files\\Epic Games\\SatisfactoryEarlyAccess", "Epic — Satisfactory", false),
    ];
    for (base, label, is_server) in fallbacks {
        let fg = PathBuf::from(base).join("FactoryGame");
        if fg.is_dir() {
            out.push(DetectedInstall {
                path: fg.join("Mods"),
                label: label.to_string(),
                is_server,
            });
        }
    }
    for drive in ['D', 'E', 'F', 'G'] {
        let lib = PathBuf::from(format!("{drive}:\\SteamLibrary"));
        if lib.is_dir() {
            push_steam_library_matches(&lib, out);
        }
    }

    if let Ok(local_app_data) = std::env::var("LOCALAPPDATA") {
        collect_satisswap_profiles(Path::new(&local_app_data), out);
    }
}

#[cfg(unix)]
fn collect_unix_candidates(out: &mut Vec<DetectedInstall>) {
    if let Ok(home) = std::env::var("HOME") {
        let home_path = PathBuf::from(&home);
        let steam_roots = [
            home_path.join(".local/share/Steam"),
            home_path.join(".steam/steam"),
            home_path.join(".var/app/com.valvesoftware.Steam/.local/share/Steam"),
        ];
        for steam_root in &steam_roots {
            if !steam_root.is_dir() {
                continue;
            }
            push_steam_library_matches(steam_root, out);
            let vdf = steam_root.join("steamapps").join("libraryfolders.vdf");
            if let Ok(content) = fs::read_to_string(&vdf) {
                for lib in parse_steam_library_folders(&content) {
                    push_steam_library_matches(&lib, out);
                }
            }
        }

        // SatisSwap profiles (~/.local/share/SatisSwap/profiles/*)
        collect_satisswap_profiles(&home_path.join(".local/share"), out);

        // Common dedicated server paths
        let server_candidates = [
            home_path.join("SatisfactoryDedicatedServer/FactoryGame"),
            PathBuf::from("/opt/satisfactory/FactoryGame"),
        ];
        for fg in server_candidates {
            if fg.is_dir() {
                out.push(DetectedInstall {
                    path: fg.join("Mods"),
                    label: "Linux Dedicated Server".to_string(),
                    is_server: true,
                });
            }
        }
    }
}

/// Checks whether a Satisfactory Mod Manager lockfile exists in `mods_dir`.
pub fn detect_smm_lockfile(mods_dir: &Path) -> bool {
    let Ok(entries) = fs::read_dir(mods_dir) else {
        return false;
    };
    for entry in entries.flatten() {
        let name = entry.file_name().to_string_lossy().to_ascii_lowercase();
        if name == "mods.lock" || name.ends_with("-lock.json") {
            return true;
        }
    }
    false
}

// All needles are <= 15 bytes so they match Linux `/proc/<pid>/stat` (comm)
// truncation (`TASK_COMM_LEN - 1 == 15`) as well as full Windows/Unix filenames.
const SATISFACTORY_PROCESS_NEEDLES: [&str; 5] = [
    "factorygamestea",
    "factorygameegs",
    "factorygame-win",
    "factoryserver-w",
    "factoryserver-l",
];

fn match_satisfactory_process(
    name: &str,
    exe_name: Option<&str>,
    cmd_args: &[String],
) -> Option<String> {
    if let Some(exe) = exe_name {
        let exe_lower = exe.to_ascii_lowercase();
        if SATISFACTORY_PROCESS_NEEDLES
            .iter()
            .any(|needle| exe_lower.contains(needle))
        {
            return Some(exe.to_string());
        }
    }

    let name_lower = name.to_ascii_lowercase();
    if SATISFACTORY_PROCESS_NEEDLES
        .iter()
        .any(|needle| name_lower.contains(needle))
    {
        return Some(exe_name.unwrap_or(name).to_string());
    }

    for arg in cmd_args {
        let basename = arg.rsplit(['/', '\\']).next().unwrap_or("");
        let base_lower = basename.to_ascii_lowercase();
        if SATISFACTORY_PROCESS_NEEDLES
            .iter()
            .any(|needle| base_lower.starts_with(needle))
        {
            return Some(basename.to_string());
        }
    }

    None
}

/// Returns the name of a currently running Satisfactory client/server process, if any.
pub fn detect_running_satisfactory() -> Option<String> {
    let mut sys = System::new();
    sys.refresh_processes_specifics(
        ProcessesToUpdate::All,
        true,
        ProcessRefreshKind::nothing()
            .with_exe(UpdateKind::OnlyIfNotSet)
            .with_cmd(UpdateKind::OnlyIfNotSet),
    );
    for proc_ in sys.processes().values() {
        let name = proc_.name().to_string_lossy();
        let exe_name = proc_
            .exe()
            .and_then(|p| p.file_name())
            .map(|n| n.to_string_lossy());
        let cmd_args: Vec<String> = proc_
            .cmd()
            .iter()
            .map(|a| a.to_string_lossy().into_owned())
            .collect();
        if let Some(matched) = match_satisfactory_process(&name, exe_name.as_deref(), &cmd_args) {
            return Some(matched);
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_steam_libraryfolders_vdf_windows_and_linux() {
        let vdf = r#"
"libraryfolders"
{
    "0"
    {
        "path"      "C:\\Program Files (x86)\\Steam"
        "label"     ""
    }
    "1"
    {
        "path"      "D:\\SteamLibrary"
    }
    "2"
    {
        "path"      "/mnt/Games/SteamLibrary"
    }
}
"#;
        let libs = parse_steam_library_folders(vdf);
        assert_eq!(libs.len(), 3);
        assert_eq!(libs[0], PathBuf::from(r"C:\Program Files (x86)\Steam"));
        assert_eq!(libs[1], PathBuf::from(r"D:\SteamLibrary"));
        assert_eq!(libs[2], PathBuf::from("/mnt/Games/SteamLibrary"));
    }

    #[test]
    fn normalizes_game_root_factorygame_and_mods_paths() {
        let base = std::env::temp_dir().join(format!(
            "ff_updater_detect_test_{}",
            std::process::id()
        ));
        let fg = base.join("Satisfactory").join("FactoryGame");
        let mods = fg.join("Mods");
        fs::create_dir_all(&mods).unwrap();

        assert_eq!(normalize_mods_dir(&base.join("Satisfactory")), mods);
        assert_eq!(normalize_mods_dir(&fg), mods);
        assert_eq!(normalize_mods_dir(&mods), mods);

        let _ = fs::remove_dir_all(&base);
    }

    #[test]
    fn matches_linux_truncated_comm_exe_and_proton_cmd_args() {
        for needle in SATISFACTORY_PROCESS_NEEDLES {
            assert!(
                needle.len() <= 15,
                "needle '{needle}' exceeds 15-byte Linux comm limit"
            );
        }

        // Linux 15-byte truncated /proc/<pid>/stat comm names
        assert!(match_satisfactory_process("FactoryGameStea", None, &[]).is_some());
        assert!(match_satisfactory_process("FactoryServer-L", None, &[]).is_some());
        assert!(match_satisfactory_process("FactoryGame-Win", None, &[]).is_some());
        assert!(match_satisfactory_process("FactoryServer-W", None, &[]).is_some());
        assert!(match_satisfactory_process("FactoryGameEGS", None, &[]).is_some());

        // Full exe name matched even when comm is a generic wrapper
        assert_eq!(
            match_satisfactory_process(
                "wine64-preloader",
                Some("FactoryGameSteam-Win64-Shipping.exe"),
                &[]
            )
            .as_deref(),
            Some("FactoryGameSteam-Win64-Shipping.exe")
        );

        // Proton/Wine cmdline fallback
        let cmd = vec![
            "/usr/bin/wine64".to_string(),
            r"Z:\mnt\Games\Satisfactory\FactoryGame\Binaries\Win64\FactoryGameSteam-Win64-Shipping.exe"
                .to_string(),
        ];
        assert_eq!(
            match_satisfactory_process("wine64-preloader", Some("wine64-preloader"), &cmd)
                .as_deref(),
            Some("FactoryGameSteam-Win64-Shipping.exe")
        );

        // Non-game processes must not match
        assert!(match_satisfactory_process("fantisfactory-updater", None, &[]).is_none());
        assert!(match_satisfactory_process("FactoryEditor", Some("FactoryEditor"), &[]).is_none());
        assert!(match_satisfactory_process("firefox", Some("firefox"), &["/tmp/logs/foo.txt".to_string()]).is_none());
    }
}
