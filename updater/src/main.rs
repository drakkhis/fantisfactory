#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod app;
mod config;
mod detect;
mod github;
mod installer;

use crate::app::UpdaterApp;
use crate::config::{AppConfig, TargetPlatform};
use crate::detect::{detect_installations, normalize_mods_dir};
use crate::github::{fetch_release_plan, PluginId};
use crate::installer::{format_bytes, needs_update, read_installed_version, PackSyncState};
use eframe::egui;
use std::path::PathBuf;
use std::sync::Arc;

const ICON_PNG: &[u8] = include_bytes!("../assets/icon.png");

fn load_window_icon() -> Option<egui::IconData> {
    let img = image::load_from_memory(ICON_PNG).ok()?.to_rgba8();
    let (width, height) = img.dimensions();
    Some(egui::IconData {
        rgba: img.into_raw(),
        width,
        height,
    })
}

fn print_help() {
    println!(
        "FantisFactory Updater v{}\n\
         \n\
         Usage:\n\
           fantisfactory-updater [OPTIONS]\n\
         \n\
         Options:\n\
           --check                       Check installed versions vs latest GitHub release and exit\n\
           --target <windows|win-server|linux-server>  Target platform for --check\n\
           --mods-dir <PATH>             Override Mods folder path for --check\n\
           --prerelease                  Include pre-releases during --check\n\
           -h, --help                    Show this help text",
        env!("CARGO_PKG_VERSION")
    );
}

fn run_cli_check(args: &[String]) -> i32 {
    let cfg = AppConfig::load();
    let mut target = cfg.target;
    let mut mods_override: Option<PathBuf> = None;
    let mut prereleases = cfg.include_prereleases;

    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--target" => {
                if let Some(val) = args.get(i + 1) {
                    target = match val.to_ascii_lowercase().as_str() {
                        "windows" | "client" | "windows-client" => TargetPlatform::WindowsClient,
                        "win-server" | "windows-server" | "windowsserver" => {
                            TargetPlatform::WindowsServer
                        }
                        "linux-server" | "linuxserver" => TargetPlatform::LinuxServer,
                        other => {
                            eprintln!("Unknown --target value: {other}");
                            return 2;
                        }
                    };
                    i += 1;
                }
            }
            "--mods-dir" => {
                if let Some(val) = args.get(i + 1) {
                    mods_override = Some(normalize_mods_dir(std::path::Path::new(val)));
                    i += 1;
                }
            }
            "--prerelease" => prereleases = true,
            _ => {}
        }
        i += 1;
    }

    let detected = detect_installations(target);
    let mods_dir = mods_override
        .or(cfg.mods_dir)
        .or_else(|| detected.first().map(|d| d.path.clone()));

    println!("FantisFactory Updater v{} (--check)", env!("CARGO_PKG_VERSION"));
    println!("Target: {}", target.label());
    if !detected.is_empty() {
        println!("Detected installations:");
        for d in &detected {
            println!("  - {} -> {}", d.label, d.path.display());
        }
    }
    match &mods_dir {
        Some(dir) => println!("Active Mods folder: {}", dir.display()),
        None => println!("Active Mods folder: (none detected)"),
    }

    match fetch_release_plan(target, prereleases) {
        Ok(plan) => {
            println!("Latest GitHub release: {} ({})", plan.latest_tag, plan.release_name);
            println!("{:<22} {:<14} {:<14} {:<12} {}", "Pack", "Installed", "Latest", "Size", "Status");
            println!("{}", "-".repeat(76));
            for plugin in PluginId::ALL {
                if !plugin.applicable_to(target) {
                    continue;
                }
                let inst = mods_dir
                    .as_ref()
                    .and_then(|d| read_installed_version(d, plugin.folder_name()));
                let inst_str = inst.as_deref().unwrap_or("Not installed");
                if let Some(asset) = plan.assets.get(&plugin) {
                    let sync = needs_update(plugin, inst.as_deref(), &asset.version, false);
                    let status = match sync {
                        PackSyncState::UpToDate => "Up to date",
                        PackSyncState::UpdateAvailable => "Update available",
                        PackSyncState::NotInstalled => "Missing",
                    };
                    println!(
                        "{:<22} {:<14} {:<14} {:<12} {}",
                        plugin.folder_name(),
                        inst_str,
                        asset.version,
                        format_bytes(asset.size_bytes),
                        status
                    );
                } else {
                    println!(
                        "{:<22} {:<14} {:<14} {:<12} {}",
                        plugin.folder_name(),
                        inst_str,
                        "—",
                        "—",
                        "Unavailable"
                    );
                }
            }
            0
        }
        Err(e) => {
            eprintln!("ERROR: {e}");
            1
        }
    }
}

fn main() -> eframe::Result<()> {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.iter().any(|a| a == "-h" || a == "--help") {
        print_help();
        return Ok(());
    }
    if args.iter().any(|a| a == "--check") {
        let code = run_cli_check(&args);
        std::process::exit(code);
    }

    let mut viewport = egui::ViewportBuilder::default()
        .with_title("FantisFactory Updater")
        .with_inner_size([720.0, 620.0])
        .with_min_inner_size([620.0, 520.0]);
    if let Some(icon) = load_window_icon() {
        viewport = viewport.with_icon(Arc::new(icon));
    }

    let options = eframe::NativeOptions {
        viewport,
        ..Default::default()
    };

    eframe::run_native(
        "FantisFactory Updater",
        options,
        Box::new(|cc| Ok(Box::new(UpdaterApp::new(cc)))),
    )
}
