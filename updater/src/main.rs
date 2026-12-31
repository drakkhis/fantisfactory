#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod app;
mod config;
mod detect;
mod github;
mod installer;
mod self_update;

use crate::app::UpdaterApp;
use crate::config::{AppConfig, TargetPlatform};
use crate::detect::{detect_installations, normalize_mods_dir};
use crate::github::{
    fetch_latest_updater_release, fetch_release_plan, is_updater_newer, PluginId,
};
use crate::installer::{format_bytes, needs_update, read_installed_version, PackSyncState};
use crate::self_update::{
    cleanup_old_binary_async, cleanup_old_binary_sync, perform_self_update, SelfUpdateOutcome,
    SelfUpdateProgress,
};
use eframe::egui;
use std::path::PathBuf;
use std::sync::atomic::AtomicBool;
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
           --self-update                 Check for a newer FantisFactory Updater and update this binary in place\n\
           --target <windows|win-server|linux-server>  Target platform for --check\n\
           --mods-dir <PATH>             Override Mods folder path for --check\n\
           --prerelease                  Include pre-releases during --check or --self-update\n\
           -h, --help                    Show this help text",
        env!("CARGO_PKG_VERSION")
    );
}

fn run_cli_self_update(args: &[String]) -> i32 {
    cleanup_old_binary_sync();
    let cfg = AppConfig::load();
    let prereleases = cfg.include_prereleases || args.iter().any(|a| a == "--prerelease");
    let current = env!("CARGO_PKG_VERSION");

    println!("FantisFactory Updater v{current} (--self-update)");
    let latest = match fetch_latest_updater_release(prereleases) {
        Ok(Some(info)) => info,
        Ok(None) => {
            println!("No compatible updater release found for this platform.");
            return 0;
        }
        Err(e) => {
            eprintln!("ERROR: {e}");
            return 1;
        }
    };

    if !is_updater_newer(current, &latest.version) {
        println!(
            "FantisFactory Updater v{current} is already up to date (latest: {}).",
            latest.tag_name
        );
        return 0;
    }

    let sha_preview = latest
        .sha256
        .as_deref()
        .map(|s| &s[..s.len().min(12)])
        .unwrap_or("missing");
    println!(
        "Found newer updater {} ({}, sha256: {}...) — downloading...",
        latest.tag_name,
        format_bytes(latest.size_bytes),
        sha_preview
    );

    let cancel = AtomicBool::new(false);
    let mut last_pct: u32 = 101;
    match perform_self_update(&latest, &cancel, |ev| match ev {
        SelfUpdateProgress::Downloading {
            downloaded_bytes,
            total_bytes,
            ..
        } => {
            if let Some(pct) = downloaded_bytes.saturating_mul(100).checked_div(total_bytes) {
                let pct = pct as u32;
                if pct >= 100 || last_pct == 101 || pct >= last_pct.saturating_add(25) {
                    println!(
                        "  Downloading... {pct}% ({} / {})",
                        format_bytes(downloaded_bytes),
                        format_bytes(total_bytes)
                    );
                    last_pct = pct;
                }
            }
        }
        SelfUpdateProgress::Verifying => println!("  Verifying SHA-256 and executable header..."),
        SelfUpdateProgress::Replacing => println!("  Replacing binary in place..."),
        _ => {}
    }) {
        Ok(SelfUpdateOutcome::AlreadyUpToDate {
            current_version, ..
        }) => {
            println!("FantisFactory Updater v{current_version} is already up to date.");
            0
        }
        Ok(SelfUpdateOutcome::Updated {
            previous_version,
            new_version,
            exe_path,
        }) => {
            println!(
                "Successfully updated FantisFactory Updater v{previous_version} -> v{new_version} at {}.",
                exe_path.display()
            );
            println!("Re-run the command to use the new version.");
            0
        }
        Err(e) => {
            eprintln!("ERROR: {e}");
            1
        }
    }
}

fn run_cli_check(args: &[String]) -> i32 {
    cleanup_old_binary_sync();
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
            let cur_updater = env!("CARGO_PKG_VERSION");
            match &plan.updater_release {
                Some(u) if is_updater_newer(cur_updater, &u.version) => {
                    println!(
                        "Updater: v{cur_updater} -> v{} ({}) available — run with --self-update to upgrade",
                        u.version, u.tag_name
                    );
                }
                Some(u) => {
                    println!("Updater: v{cur_updater} (up to date, latest: {})", u.tag_name);
                }
                None => {
                    println!("Updater: v{cur_updater}");
                }
            }
            println!("{:<22} {:<14} {:<14} {:<12} Status", "Pack", "Installed", "Latest", "Size");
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
                        "{:<22} {:<14} {:<14} {:<12} Unavailable",
                        plugin.folder_name(),
                        inst_str,
                        "—",
                        "—"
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
    if args.iter().any(|a| a == "--self-update") {
        let code = run_cli_self_update(&args);
        std::process::exit(code);
    }
    if args.iter().any(|a| a == "--check") {
        let code = run_cli_check(&args);
        std::process::exit(code);
    }

    cleanup_old_binary_async();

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
