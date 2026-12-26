use directories::ProjectDirs;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::PathBuf;

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize, Default)]
pub enum TargetPlatform {
    #[default]
    WindowsClient,
    WindowsServer,
    LinuxServer,
}

impl TargetPlatform {
    pub const ALL: [TargetPlatform; 3] = [
        TargetPlatform::WindowsClient,
        TargetPlatform::WindowsServer,
        TargetPlatform::LinuxServer,
    ];

    pub fn smod_prefix(self) -> &'static str {
        match self {
            TargetPlatform::WindowsClient => "Windows",
            TargetPlatform::WindowsServer => "WindowsServer",
            TargetPlatform::LinuxServer => "LinuxServer",
        }
    }

    pub fn server_zip_suffix(self) -> Option<&'static str> {
        match self {
            TargetPlatform::WindowsClient => None,
            TargetPlatform::WindowsServer => Some("WindowsServer.zip"),
            TargetPlatform::LinuxServer => Some("LinuxServer.zip"),
        }
    }

    pub fn sml_zip_name(self) -> &'static str {
        match self {
            TargetPlatform::WindowsClient => "SML-Windows.zip",
            TargetPlatform::WindowsServer => "SML-WindowsServer.zip",
            TargetPlatform::LinuxServer => "SML-LinuxServer.zip",
        }
    }

    pub fn is_server(self) -> bool {
        !matches!(self, TargetPlatform::WindowsClient)
    }

    pub fn label(self) -> &'static str {
        match self {
            TargetPlatform::WindowsClient => "Windows Client",
            TargetPlatform::WindowsServer => "Windows Server",
            TargetPlatform::LinuxServer => "Linux Server",
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(default)]
pub struct AppConfig {
    pub mods_dir: Option<PathBuf>,
    pub target: TargetPlatform,
    pub include_prereleases: bool,
    pub install_media: bool,
    pub install_icons: bool,
}

impl Default for AppConfig {
    fn default() -> Self {
        Self {
            mods_dir: None,
            target: TargetPlatform::WindowsClient,
            include_prereleases: false,
            install_media: true,
            install_icons: true,
        }
    }
}

impl AppConfig {
    fn config_path() -> Option<PathBuf> {
        ProjectDirs::from("com", "FantisFactory", "FantisFactoryUpdater")
            .map(|dirs| dirs.config_dir().join("config.json"))
    }

    pub fn load() -> Self {
        let Some(path) = Self::config_path() else {
            return Self::default();
        };
        let Ok(raw) = fs::read_to_string(path) else {
            return Self::default();
        };
        serde_json::from_str(&raw).unwrap_or_default()
    }

    pub fn save(&self) {
        let Some(path) = Self::config_path() else {
            return;
        };
        if let Some(parent) = path.parent() {
            let _ = fs::create_dir_all(parent);
        }
        if let Ok(json) = serde_json::to_string_pretty(self) {
            let _ = fs::write(path, json);
        }
    }
}
