use crate::config::{AppConfig, TargetPlatform};
use crate::detect::{
    detect_installations, detect_running_satisfactory, detect_smm_lockfile, normalize_mods_dir,
    DetectedInstall,
};
use crate::github::{
    fetch_release_plan, is_safe_github_release_url, is_updater_newer, PluginId, ReleaseAssetInfo,
    ReleasePlan, UpdaterReleaseInfo, FANTIS_REPO,
};
use crate::installer::{
    format_bytes, needs_update, read_installed_version, run_update_batch, InstallProgress,
    PackSyncState,
};
use crate::self_update::{relaunch_updated_binary, run_self_update_async, SelfUpdateProgress};
use eframe::egui::{self, Color32, CornerRadius, RichText, Stroke, TextureHandle, Vec2};
use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{self, Receiver};
use std::sync::Arc;
use std::thread;

const LOGO_PNG: &[u8] = include_bytes!("../assets/logo.png");

// FantisFactory Arcane Obsidian + Forged Brass + Mana Cyan palette
const BG_OBSIDIAN: Color32 = Color32::from_rgb(0x12, 0x11, 0x16);
const BG_CARD: Color32 = Color32::from_rgb(0x1B, 0x19, 0x22);
const BG_INPUT: Color32 = Color32::from_rgb(0x15, 0x13, 0x1B);
const BORDER_BRASS_DIM: Color32 = Color32::from_rgb(0x47, 0x39, 0x24);
const BRASS_GOLD: Color32 = Color32::from_rgb(0xC9, 0xA0, 0x52);
const BRASS_HOVER: Color32 = Color32::from_rgb(0xE3, 0xC0, 0x78);
const MANA_CYAN: Color32 = Color32::from_rgb(0x3F, 0xD3, 0xFF);
const TEXT_PARCHMENT: Color32 = Color32::from_rgb(0xEF, 0xE8, 0xD8);
const TEXT_MUTED: Color32 = Color32::from_rgb(0xA6, 0x9E, 0x92);
const STATUS_GREEN: Color32 = Color32::from_rgb(0x4C, 0xD9, 0x8B);
const STATUS_AMBER: Color32 = Color32::from_rgb(0xF0, 0xB4, 0x4C);
const STATUS_RED: Color32 = Color32::from_rgb(0xEB, 0x57, 0x57);

#[derive(Debug, Clone)]
struct ActiveDownloadState {
    pack_index: usize,
    pack_total: usize,
    current_plugin: PluginId,
    phase_label: String,
    pack_fraction: f32,
    downloaded_bytes: u64,
    total_bytes: u64,
    speed_bps: f64,
}

pub struct UpdaterApp {
    config: AppConfig,
    mods_dir_input: String,
    detected: Vec<DetectedInstall>,
    running_process: Option<String>,
    smm_detected: bool,

    release_plan: Option<ReleasePlan>,
    installed_versions: HashMap<PluginId, Option<String>>,
    force_reinstall: bool,

    checking: bool,
    check_rx: Option<Receiver<Result<ReleasePlan, String>>>,
    browse_rx: Option<Receiver<Option<PathBuf>>>,

    updating: bool,
    cancel_flag: Arc<AtomicBool>,
    progress_rx: Option<Receiver<InstallProgress>>,
    active_state: Option<ActiveDownloadState>,
    pack_live_status: HashMap<PluginId, String>,

    self_updating: bool,
    self_update_cancel: Arc<AtomicBool>,
    self_update_rx: Option<Receiver<SelfUpdateProgress>>,
    self_update_status: Option<String>,
    self_update_fraction: f32,

    status_banner: Option<(Color32, String)>,
    logs: Vec<String>,
    log_open: bool,

    logo_texture: Option<TextureHandle>,
    logo_aspect: f32,
}

impl UpdaterApp {
    pub fn new(cc: &eframe::CreationContext<'_>) -> Self {
        apply_theme(&cc.egui_ctx);

        let (logo_texture, logo_aspect) = load_logo_texture(&cc.egui_ctx);
        let mut config = AppConfig::load();
        let detected = detect_installations(config.target);

        if config.mods_dir.is_none() {
            if let Some(first) = detected.first() {
                config.mods_dir = Some(first.path.clone());
            }
        }

        let mods_dir_input = config
            .mods_dir
            .as_ref()
            .map(|p| p.to_string_lossy().into_owned())
            .unwrap_or_default();

        let mut app = Self {
            config,
            mods_dir_input,
            detected,
            running_process: detect_running_satisfactory(),
            smm_detected: false,
            release_plan: None,
            installed_versions: HashMap::new(),
            force_reinstall: false,
            checking: false,
            check_rx: None,
            browse_rx: None,
            updating: false,
            cancel_flag: Arc::new(AtomicBool::new(false)),
            progress_rx: None,
            active_state: None,
            pack_live_status: HashMap::new(),
            self_updating: false,
            self_update_cancel: Arc::new(AtomicBool::new(false)),
            self_update_rx: None,
            self_update_status: None,
            self_update_fraction: 0.0,
            status_banner: None,
            logs: Vec::new(),
            log_open: false,
            logo_texture,
            logo_aspect,
        };

        app.push_log(format!(
            "FantisFactory Updater v{} initialized.",
            env!("CARGO_PKG_VERSION")
        ));
        app.refresh_local_scan();
        app.start_check_updates(&cc.egui_ctx);
        app
    }

    fn resolved_mods_dir(&self) -> Option<PathBuf> {
        let trimmed = self.mods_dir_input.trim();
        if trimmed.is_empty() {
            None
        } else {
            Some(normalize_mods_dir(std::path::Path::new(trimmed)))
        }
    }

    fn push_log(&mut self, msg: impl Into<String>) {
        self.logs.push(msg.into());
        if self.logs.len() > 300 {
            self.logs.drain(0..self.logs.len() - 300);
        }
    }

    fn refresh_local_scan(&mut self) {
        self.running_process = detect_running_satisfactory();
        self.installed_versions.clear();
        if let Some(dir) = self.resolved_mods_dir() {
            self.smm_detected = detect_smm_lockfile(&dir);
            for plugin in PluginId::ALL {
                let ver = read_installed_version(&dir, plugin.folder_name());
                self.installed_versions.insert(plugin, ver);
            }
        } else {
            self.smm_detected = false;
        }
    }

    fn is_busy(&self) -> bool {
        self.updating || self.self_updating
    }

    fn start_check_updates(&mut self, ctx: &egui::Context) {
        if self.checking || self.is_busy() {
            return;
        }
        self.checking = true;
        self.status_banner = None;
        let target = self.config.target;
        let prereleases = self.config.include_prereleases;
        self.push_log(format!(
            "Checking GitHub ({FANTIS_REPO}) for {} releases...",
            target.label()
        ));

        let (tx, rx) = mpsc::channel();
        let ctx_clone = ctx.clone();
        self.check_rx = Some(rx);
        thread::spawn(move || {
            let res = fetch_release_plan(target, prereleases);
            let _ = tx.send(res);
            ctx_clone.request_repaint();
        });
    }

    fn start_browse_folder(&mut self, ctx: &egui::Context) {
        if self.browse_rx.is_some() || self.is_busy() {
            return;
        }
        let start_dir = self.resolved_mods_dir().filter(|p| p.exists());
        let (tx, rx) = mpsc::channel();
        let ctx_clone = ctx.clone();
        self.browse_rx = Some(rx);
        thread::spawn(move || {
            let mut dialog = rfd::FileDialog::new().set_title("Select Satisfactory Mods Folder");
            if let Some(dir) = start_dir {
                dialog = dialog.set_directory(dir);
            }
            let picked = dialog.pick_folder();
            let _ = tx.send(picked);
            ctx_clone.request_repaint();
        });
    }

    fn is_pack_enabled(&self, plugin: PluginId) -> bool {
        match plugin {
            PluginId::FantisFactoryMedia => self.config.install_media,
            PluginId::FantisFactoryIcons => self.config.install_icons,
            _ => true,
        }
    }

    fn compute_selected_packs(&self) -> Vec<ReleaseAssetInfo> {
        let Some(plan) = &self.release_plan else {
            return Vec::new();
        };
        let mut out = Vec::new();
        for plugin in PluginId::ALL {
            if !plugin.applicable_to(self.config.target) || !self.is_pack_enabled(plugin) {
                continue;
            }
            let Some(asset) = plan.assets.get(&plugin) else {
                continue;
            };
            let installed = self
                .installed_versions
                .get(&plugin)
                .and_then(|o| o.as_deref());
            let state = needs_update(plugin, installed, &asset.version, self.force_reinstall);
            if state != PackSyncState::UpToDate {
                out.push(asset.clone());
            }
        }
        out
    }

    fn start_install(&mut self, ctx: &egui::Context) {
        let packs = self.compute_selected_packs();
        self.start_install_packs(ctx, packs);
    }

    fn start_install_packs(&mut self, ctx: &egui::Context, packs: Vec<ReleaseAssetInfo>) {
        if self.is_busy() || self.checking || packs.is_empty() {
            return;
        }
        self.running_process = detect_running_satisfactory();
        if let Some(proc_name) = &self.running_process {
            self.status_banner = Some((
                STATUS_RED,
                format!("Close Satisfactory ({proc_name}) before installing or updating."),
            ));
            return;
        }
        let Some(mods_dir) = self.resolved_mods_dir() else {
            self.status_banner = Some((
                STATUS_RED,
                "Select a valid Satisfactory Mods folder first.".to_string(),
            ));
            return;
        };

        self.mods_dir_input = mods_dir.to_string_lossy().into_owned();
        self.config.mods_dir = Some(mods_dir.clone());
        self.config.save();

        self.updating = true;
        self.status_banner = None;
        self.pack_live_status.clear();
        self.cancel_flag = Arc::new(AtomicBool::new(false));
        self.active_state = Some(ActiveDownloadState {
            pack_index: 0,
            pack_total: packs.len(),
            current_plugin: packs[0].plugin,
            phase_label: "Preparing...".to_string(),
            pack_fraction: 0.0,
            downloaded_bytes: 0,
            total_bytes: packs[0].size_bytes,
            speed_bps: 0.0,
        });

        let target = self.config.target;
        let cancel = Arc::clone(&self.cancel_flag);
        let (tx, rx) = mpsc::channel();
        self.progress_rx = Some(rx);
        let ctx_clone = ctx.clone();

        thread::spawn(move || {
            run_update_batch(&mods_dir, target, &packs, &cancel, &tx, move || {
                ctx_clone.request_repaint();
            });
        });
    }

    fn start_self_update(&mut self, ctx: &egui::Context, info: UpdaterReleaseInfo) {
        if self.is_busy() || self.checking {
            return;
        }
        self.self_updating = true;
        self.status_banner = None;
        self.self_update_fraction = 0.0;
        self.self_update_status = Some(format!("Preparing updater v{}...", info.version));
        self.self_update_cancel = Arc::new(AtomicBool::new(false));
        self.push_log(format!(
            "Starting updater self-update to {} ({})...",
            info.tag_name,
            format_bytes(info.size_bytes)
        ));

        let cancel = Arc::clone(&self.self_update_cancel);
        let (tx, rx) = mpsc::channel();
        self.self_update_rx = Some(rx);
        let ctx_clone = ctx.clone();

        thread::spawn(move || {
            run_self_update_async(info, cancel, tx, move || {
                ctx_clone.request_repaint();
            });
        });
    }

    fn poll_background_channels(&mut self, ctx: &egui::Context) {
        if let Some(rx) = &self.check_rx {
            if let Ok(res) = rx.try_recv() {
                self.checking = false;
                self.check_rx = None;
                match res {
                    Ok(plan) => {
                        self.push_log(format!(
                            "Latest release: {} ({} pack(s) resolved).",
                            plan.latest_tag,
                            plan.assets.len()
                        ));
                        if let Some(u) = &plan.updater_release {
                            if is_updater_newer(env!("CARGO_PKG_VERSION"), &u.version) {
                                self.push_log(format!(
                                    "Newer updater available: v{} ({}).",
                                    u.version, u.tag_name
                                ));
                            }
                        }
                        if let Some(err) = &plan.sml_error {
                            self.push_log(format!("Warning (SML check): {err}"));
                        }
                        self.release_plan = Some(plan);
                        self.refresh_local_scan();
                    }
                    Err(e) => {
                        self.push_log(format!("Error checking updates: {e}"));
                        self.status_banner = Some((STATUS_RED, e));
                    }
                }
            }
        }

        if let Some(rx) = &self.browse_rx {
            if let Ok(picked) = rx.try_recv() {
                self.browse_rx = None;
                if let Some(path) = picked {
                    let normalized = normalize_mods_dir(&path);
                    self.mods_dir_input = normalized.to_string_lossy().into_owned();
                    self.config.mods_dir = Some(normalized);
                    self.config.save();
                    self.refresh_local_scan();
                }
            }
        }

        let mut finished = false;
        let mut drained = Vec::new();
        if let Some(rx) = &self.progress_rx {
            while let Ok(ev) = rx.try_recv() {
                drained.push(ev);
            }
        }
        for ev in drained {
            match ev {
                InstallProgress::PackStarted {
                    plugin,
                    index,
                    total,
                } => {
                    self.pack_live_status
                        .insert(plugin, "Downloading...".to_string());
                    self.active_state = Some(ActiveDownloadState {
                        pack_index: index,
                        pack_total: total,
                        current_plugin: plugin,
                        phase_label: format!("Downloading {}...", plugin.display_name()),
                        pack_fraction: 0.0,
                        downloaded_bytes: 0,
                        total_bytes: 0,
                        speed_bps: 0.0,
                    });
                }
                InstallProgress::Downloading {
                    plugin,
                    downloaded_bytes,
                    total_bytes,
                    speed_bps,
                } => {
                    if let Some(st) = &mut self.active_state {
                        st.current_plugin = plugin;
                        st.downloaded_bytes = downloaded_bytes;
                        st.total_bytes = total_bytes;
                        st.speed_bps = speed_bps;
                        st.pack_fraction = if total_bytes > 0 {
                            (downloaded_bytes as f32 / total_bytes as f32).clamp(0.0, 1.0) * 0.85
                        } else {
                            0.0
                        };
                        st.phase_label = format!("Downloading {}", plugin.display_name());
                    }
                }
                InstallProgress::Extracting {
                    plugin,
                    entry_index,
                    total_entries,
                } => {
                    self.pack_live_status
                        .insert(plugin, "Extracting...".to_string());
                    if let Some(st) = &mut self.active_state {
                        st.current_plugin = plugin;
                        let ext_frac = if total_entries > 0 {
                            (entry_index as f32 / total_entries as f32).clamp(0.0, 1.0)
                        } else {
                            1.0
                        };
                        st.pack_fraction = 0.85 + ext_frac * 0.15;
                        st.phase_label = format!(
                            "Extracting {} ({entry_index}/{total_entries} files)",
                            plugin.display_name()
                        );
                    }
                }
                InstallProgress::PackFinished { plugin, version } => {
                    self.pack_live_status
                        .insert(plugin, format!("Installed v{version}"));
                    self.installed_versions.insert(plugin, Some(version));
                }
                InstallProgress::Log(line) => self.push_log(line),
                InstallProgress::AllDone { installed_count } => {
                    finished = true;
                    self.force_reinstall = false;
                    self.refresh_local_scan();
                    self.status_banner = Some((
                        STATUS_GREEN,
                        format!("Successfully installed/updated {installed_count} pack(s)! Ready to play."),
                    ));
                }
                InstallProgress::Cancelled => {
                    finished = true;
                    self.refresh_local_scan();
                    self.status_banner = Some((
                        STATUS_AMBER,
                        "Update cancelled — existing mod files were left untouched.".to_string(),
                    ));
                }
                InstallProgress::Failed(err) => {
                    finished = true;
                    self.log_open = true;
                    self.push_log(format!("ERROR: {err}"));
                    self.refresh_local_scan();
                    self.status_banner = Some((STATUS_RED, err));
                }
            }
        }

        if finished {
            self.updating = false;
            self.progress_rx = None;
            self.active_state = None;
        }

        let mut self_update_finished = false;
        let mut self_events = Vec::new();
        if let Some(rx) = &self.self_update_rx {
            while let Ok(ev) = rx.try_recv() {
                self_events.push(ev);
            }
        }
        for ev in self_events {
            match ev {
                SelfUpdateProgress::Downloading {
                    downloaded_bytes,
                    total_bytes,
                    speed_bps,
                } => {
                    self.self_update_fraction = if total_bytes > 0 {
                        (downloaded_bytes as f32 / total_bytes as f32).clamp(0.0, 1.0) * 0.90
                    } else {
                        0.0
                    };
                    self.self_update_status = Some(if total_bytes > 0 && speed_bps > 1.0 {
                        format!(
                            "Downloading updater... {} / {}  •  {:.1} MB/s",
                            format_bytes(downloaded_bytes),
                            format_bytes(total_bytes),
                            speed_bps / (1024.0 * 1024.0)
                        )
                    } else if total_bytes > 0 {
                        format!(
                            "Downloading updater... {} / {}",
                            format_bytes(downloaded_bytes),
                            format_bytes(total_bytes)
                        )
                    } else {
                        format!("Downloading updater... {}", format_bytes(downloaded_bytes))
                    });
                }
                SelfUpdateProgress::Verifying => {
                    self.self_update_fraction = 0.94;
                    self.self_update_status =
                        Some("Verifying SHA-256 checksum & executable header...".to_string());
                }
                SelfUpdateProgress::Replacing => {
                    self.self_update_fraction = 0.98;
                    self.self_update_status =
                        Some("Replacing updater binary and restarting...".to_string());
                }
                SelfUpdateProgress::Done {
                    new_version,
                    exe_path,
                } => {
                    self_update_finished = true;
                    self.push_log(format!(
                        "Updater replaced with v{new_version} at {}. Relaunching...",
                        exe_path.display()
                    ));
                    match relaunch_updated_binary(&exe_path) {
                        Ok(()) => {
                            ctx.send_viewport_cmd(egui::ViewportCommand::Close);
                        }
                        Err(e) => {
                            self.log_open = true;
                            self.push_log(format!("Relaunch warning: {e}"));
                            self.status_banner = Some((
                                STATUS_GREEN,
                                format!(
                                    "Updated to v{new_version}, but could not restart automatically ({e}). Please reopen the updater."
                                ),
                            ));
                        }
                    }
                }
                SelfUpdateProgress::Cancelled => {
                    self_update_finished = true;
                    self.push_log("Updater self-update cancelled.".to_string());
                    self.status_banner = Some((
                        STATUS_AMBER,
                        "Updater self-update cancelled — current binary untouched.".to_string(),
                    ));
                }
                SelfUpdateProgress::Failed(err) => {
                    self_update_finished = true;
                    self.log_open = true;
                    self.push_log(format!("Self-update ERROR: {err}"));
                    self.status_banner = Some((STATUS_RED, err));
                }
            }
        }
        if self_update_finished {
            self.self_updating = false;
            self.self_update_rx = None;
            self.self_update_status = None;
            self.self_update_fraction = 0.0;
        }
    }
}

impl eframe::App for UpdaterApp {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        self.poll_background_channels(ctx);

        // Pinned bottom panel so Update/Install buttons, progress bar, and Activity Log
        // are always visible regardless of window size.
        egui::TopBottomPanel::bottom("footer_panel")
            .frame(
                egui::Frame::new()
                    .fill(BG_OBSIDIAN)
                    .stroke(Stroke::new(1.0_f32, BORDER_BRASS_DIM))
                    .inner_margin(egui::Margin::symmetric(16, 10)),
            )
            .show(ctx, |ui| {
                self.render_footer(ui, ctx);
                ui.add_space(6.0);
                self.render_activity_log(ui, ctx);
            });

        egui::CentralPanel::default()
            .frame(egui::Frame::new().fill(BG_OBSIDIAN).inner_margin(16.0))
            .show(ctx, |ui| {
                egui::ScrollArea::vertical()
                    .auto_shrink([false, false])
                    .show(ui, |ui| {
                        // Header banner
                        self.render_header(ui);
                        ui.add_space(10.0);

                        // Self-update banner (shown only when a newer updater release is available or active)
                        self.render_self_update_banner(ui, ctx);

                        // Target & Mods Folder card
                        self.render_target_card(ui, ctx);
                        ui.add_space(8.0);

                        // Contextual warning banners
                        self.render_warnings(ui);

                        // Status banner (success / error / cancelled)
                        if let Some((color, text)) = &self.status_banner {
                            egui::Frame::new()
                                .fill(Color32::from_rgba_unmultiplied(
                                    color.r(),
                                    color.g(),
                                    color.b(),
                                    26,
                                ))
                                .stroke(Stroke::new(1.0_f32, *color))
                                .corner_radius(CornerRadius::same(6))
                                .inner_margin(egui::Margin::symmetric(10, 7))
                                .show(ui, |ui| {
                                    ui.label(RichText::new(text).color(*color).strong());
                                });
                            ui.add_space(8.0);
                        }

                        // Pack status table
                        self.render_packs_card(ui, ctx);
                    });
            });
    }
}

impl UpdaterApp {
    fn render_header(&self, ui: &mut egui::Ui) {
        ui.vertical_centered(|ui| {
            if let Some(tex) = &self.logo_texture {
                let max_h = 66.0;
                let max_w = (ui.available_width() - 40.0).min(380.0);
                let mut w = max_h * self.logo_aspect;
                let mut h = max_h;
                if w > max_w {
                    w = max_w;
                    h = w / self.logo_aspect;
                }
                ui.add(egui::Image::new((tex.id(), Vec2::new(w, h))));
            } else {
                ui.label(
                    RichText::new("FANTISFACTORY")
                        .size(26.0)
                        .strong()
                        .color(BRASS_GOLD),
                );
            }

            ui.add_space(4.0);
            ui.label(
                RichText::new(format!(
                    "FantisFactory Updater v{}  •  {FANTIS_REPO}",
                    env!("CARGO_PKG_VERSION")
                ))
                .size(12.0)
                .color(TEXT_MUTED),
            );
            if let Some(plan) = &self.release_plan {
                ui.add_space(4.0);
                egui::Frame::new()
                    .fill(Color32::from_rgb(0x16, 0x29, 0x33))
                    .stroke(Stroke::new(1.0_f32, MANA_CYAN))
                    .corner_radius(CornerRadius::same(10))
                    .inner_margin(egui::Margin::symmetric(10, 2))
                    .show(ui, |ui| {
                        let lbl = ui.label(
                            RichText::new(format!("Latest Release: {}", plan.latest_tag))
                                .size(11.5)
                                .strong()
                                .color(MANA_CYAN),
                        );
                        if !plan.published_at.is_empty() {
                            lbl.on_hover_text(format!(
                                "{}\nPublished: {}",
                                plan.release_name, plan.published_at
                            ));
                        }
                    });
            } else if self.checking {
                ui.add_space(4.0);
                ui.spinner();
            }
        });
    }

    fn render_self_update_banner(&mut self, ui: &mut egui::Ui, ctx: &egui::Context) {
        let current_ver = env!("CARGO_PKG_VERSION");
        let newer_info = self
            .release_plan
            .as_ref()
            .and_then(|p| p.updater_release.as_ref())
            .filter(|u| is_updater_newer(current_ver, &u.version))
            .cloned();

        if !self.self_updating && newer_info.is_none() {
            return;
        }

        let mut trigger_update: Option<UpdaterReleaseInfo> = None;

        egui::Frame::new()
            .fill(Color32::from_rgb(0x16, 0x29, 0x33))
            .stroke(Stroke::new(1.0_f32, MANA_CYAN))
            .corner_radius(CornerRadius::same(8))
            .inner_margin(egui::Margin::symmetric(12, 8))
            .show(ui, |ui| {
                if self.self_updating {
                    let status = self
                        .self_update_status
                        .clone()
                        .unwrap_or_else(|| "Updating FantisFactory Updater...".to_string());
                    ui.horizontal(|ui| {
                        ui.label(RichText::new(&status).strong().color(MANA_CYAN));
                        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                            let cancel_btn = egui::Button::new(
                                RichText::new("Cancel").size(12.0).strong().color(STATUS_RED),
                            )
                            .stroke(Stroke::new(1.0_f32, STATUS_RED));
                            if ui.add(cancel_btn).clicked() {
                                self.self_update_cancel.store(true, Ordering::Relaxed);
                                self.push_log("Cancelling updater self-update...".to_string());
                            }
                        });
                    });
                    ui.add_space(6.0);
                    ui.add(
                        egui::ProgressBar::new(self.self_update_fraction.clamp(0.0, 1.0))
                            .fill(MANA_CYAN)
                            .corner_radius(CornerRadius::same(4))
                            .show_percentage(),
                    );
                } else if let Some(info) = newer_info {
                    ui.horizontal(|ui| {
                        ui.label(
                            RichText::new(format!(
                                "Updater v{} available (current: v{}, {})",
                                info.version,
                                current_ver,
                                format_bytes(info.size_bytes)
                            ))
                            .strong()
                            .color(MANA_CYAN),
                        );

                        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                            if is_safe_github_release_url(&info.release_url)
                                && ui
                                    .add(egui::Button::new(RichText::new("Notes").size(12.0)))
                                    .clicked()
                            {
                                open_external_url(&info.release_url);
                            }

                            let can_self_update =
                                !self.is_busy() && !self.checking && info.sha256.is_some();
                            let disabled_tip = if info.sha256.is_none() {
                                "SHA-256 checksum unavailable for this release — download manually via Notes."
                            } else if self.updating {
                                "Wait for the active mod update to finish first."
                            } else {
                                "Checking GitHub releases..."
                            };
                            let btn = egui::Button::new(
                                RichText::new("Update & Restart")
                                    .size(12.0)
                                    .strong()
                                    .color(if can_self_update {
                                        Color32::from_rgb(0x0B, 0x13, 0x18)
                                    } else {
                                        TEXT_MUTED
                                    }),
                            )
                            .fill(if can_self_update { MANA_CYAN } else { BG_INPUT })
                            .stroke(Stroke::new(
                                1.0_f32,
                                if can_self_update {
                                    Color32::from_rgb(0x7A, 0xE4, 0xFF)
                                } else {
                                    BORDER_BRASS_DIM
                                },
                            ))
                            .corner_radius(CornerRadius::same(6));
                            if ui
                                .add_enabled(can_self_update, btn)
                                .on_disabled_hover_text(disabled_tip)
                                .clicked()
                            {
                                trigger_update = Some(info);
                            }
                        });
                    });
                }
            });
        ui.add_space(8.0);

        if let Some(info) = trigger_update {
            self.start_self_update(ctx, info);
        }
    }

    fn render_target_card(&mut self, ui: &mut egui::Ui, ctx: &egui::Context) {
        let busy = self.is_busy();
        card_frame().show(ui, |ui| {
            ui.horizontal(|ui| {
                ui.label(RichText::new("Target:").strong().color(TEXT_PARCHMENT));
                let mut changed_target = false;
                ui.add_enabled_ui(!busy && !self.checking, |ui| {
                    for plat in TargetPlatform::ALL {
                        let selected = self.config.target == plat;
                        let btn = egui::Button::new(
                            RichText::new(plat.label())
                                .size(12.0)
                                .color(if selected { BG_OBSIDIAN } else { TEXT_PARCHMENT })
                                .strong(),
                        )
                        .fill(if selected { BRASS_GOLD } else { BG_INPUT })
                        .stroke(Stroke::new(
                            1.0_f32,
                            if selected { BRASS_HOVER } else { BORDER_BRASS_DIM },
                        ))
                        .corner_radius(CornerRadius::same(5));
                        if ui.add(btn).clicked() && !selected {
                            self.config.target = plat;
                            self.config.save();
                            changed_target = true;
                        }
                    }
                });
                if changed_target {
                    self.detected = detect_installations(self.config.target);
                    self.start_check_updates(ctx);
                }
            });

            ui.add_space(6.0);

            ui.horizontal(|ui| {
                ui.label(RichText::new("Mods Folder:").strong().color(TEXT_PARCHMENT));
                let resp = ui.add_enabled(
                    !busy,
                    egui::TextEdit::singleline(&mut self.mods_dir_input)
                        .desired_width((ui.available_width() - 180.0).max(160.0))
                        .hint_text("Path to Satisfactory/FactoryGame/Mods"),
                );
                if resp.lost_focus() {
                    if let Some(dir) = self.resolved_mods_dir() {
                        self.mods_dir_input = dir.to_string_lossy().into_owned();
                        self.config.mods_dir = Some(dir);
                        self.config.save();
                        self.refresh_local_scan();
                    }
                }

                if ui
                    .add_enabled(!busy, egui::Button::new("Browse..."))
                    .clicked()
                {
                    self.start_browse_folder(ctx);
                }

                if ui
                    .add_enabled(!busy, egui::Button::new("Auto-Detect"))
                    .clicked()
                {
                    self.detected = detect_installations(self.config.target);
                    if let Some(first) = self.detected.first().cloned() {
                        self.mods_dir_input = first.path.to_string_lossy().into_owned();
                        self.config.mods_dir = Some(first.path.clone());
                        self.config.save();
                        self.refresh_local_scan();
                        self.push_log(format!(
                            "Auto-detected {}: {}",
                            first.label,
                            first.path.display()
                        ));
                    } else {
                        self.status_banner = Some((
                            STATUS_AMBER,
                            "Could not auto-detect Satisfactory — use Browse... to select FactoryGame/Mods.".to_string(),
                        ));
                    }
                }
            });

            if !self.detected.is_empty() {
                ui.add_space(4.0);
                ui.horizontal_wrapped(|ui| {
                    ui.label(RichText::new("Detected:").size(11.5).color(TEXT_MUTED));
                    let current = self.resolved_mods_dir();
                    let detected_clone = self.detected.clone();
                    for item in detected_clone {
                        let is_current = current.as_ref() == Some(&item.path);
                        let chip = egui::Button::new(
                            RichText::new(&item.label).size(11.0).color(if is_current {
                                MANA_CYAN
                            } else {
                                TEXT_PARCHMENT
                            }),
                        )
                        .fill(if is_current {
                            Color32::from_rgb(0x16, 0x29, 0x33)
                        } else {
                            BG_INPUT
                        })
                        .stroke(Stroke::new(
                            1.0_f32,
                            if is_current {
                                MANA_CYAN
                            } else {
                                BORDER_BRASS_DIM
                            },
                        ))
                        .corner_radius(CornerRadius::same(10));
                        if ui
                            .add_enabled(!busy, chip)
                            .on_hover_text(item.path.to_string_lossy().as_ref())
                            .clicked()
                        {
                            self.mods_dir_input = item.path.to_string_lossy().into_owned();
                            self.config.mods_dir = Some(item.path);
                            self.config.save();
                            self.refresh_local_scan();
                        }
                    }
                });
            }
        });
    }

    fn render_warnings(&mut self, ui: &mut egui::Ui) {
        if let Some(proc_name) = self.running_process.clone() {
            egui::Frame::new()
                .fill(Color32::from_rgba_unmultiplied(0xF0, 0xB4, 0x4C, 25))
                .stroke(Stroke::new(1.0_f32, STATUS_AMBER))
                .corner_radius(CornerRadius::same(6))
                .inner_margin(egui::Margin::symmetric(10, 6))
                .show(ui, |ui| {
                    ui.horizontal(|ui| {
                        ui.label(
                            RichText::new(format!(
                                "Satisfactory is running ({proc_name}). Close the game before updating."
                            ))
                            .color(STATUS_AMBER)
                            .strong(),
                        );
                        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                            if ui.button("Recheck").clicked() {
                                self.running_process = detect_running_satisfactory();
                            }
                        });
                    });
                });
            ui.add_space(6.0);
        }

        if self.smm_detected {
            egui::Frame::new()
                .fill(Color32::from_rgba_unmultiplied(0x3F, 0xD3, 0xFF, 16))
                .stroke(Stroke::new(1.0_f32, Color32::from_rgb(0x28, 0x62, 0x78)))
                .corner_radius(CornerRadius::same(6))
                .inner_margin(egui::Margin::symmetric(10, 5))
                .show(ui, |ui| {
                    ui.label(
                        RichText::new(
                            "Note: SMM lockfile detected in this folder — Satisfactory Mod Manager may overwrite manually extracted mods on its next sync.",
                        )
                        .size(11.5)
                        .color(Color32::from_rgb(0xB8, 0xE7, 0xF7)),
                    );
                });
            ui.add_space(6.0);
        }
    }

    fn render_packs_card(&mut self, ui: &mut egui::Ui, ctx: &egui::Context) {
        let mut pending_single_pack: Option<ReleaseAssetInfo> = None;

        card_frame().show(ui, |ui| {
            ui.horizontal(|ui| {
                ui.label(
                    RichText::new("Mod Packs")
                        .size(14.0)
                        .strong()
                        .color(BRASS_GOLD),
                );
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    let mut pre_changed = false;
                    ui.add_enabled_ui(!self.is_busy() && !self.checking, |ui| {
                        if ui
                            .checkbox(&mut self.config.include_prereleases, "Pre-releases")
                            .changed()
                        {
                            self.config.save();
                            pre_changed = true;
                        }
                        ui.checkbox(&mut self.force_reinstall, "Force reinstall all");
                    });
                    if pre_changed {
                        self.start_check_updates(ctx);
                    }
                });
            });

            ui.add_space(8.0);

            let row_inner_w = (ui.available_width() - 16.0).max(520.0);
            let w_installed = 96.0_f32;
            let w_latest = 96.0_f32;
            let w_download = 96.0_f32;
            let w_action = 112.0_f32;
            let col_gap = 8.0_f32;
            let w_pack =
                (row_inner_w - w_installed - w_latest - w_download - w_action - col_gap * 4.0)
                    .max(180.0);

            // Table column header row
            egui::Frame::new()
                .inner_margin(egui::Margin::symmetric(8, 2))
                .show(ui, |ui| {
                    ui.horizontal(|ui| {
                        ui.spacing_mut().item_spacing.x = col_gap;
                        ui.allocate_ui_with_layout(
                            Vec2::new(w_pack, 18.0),
                            egui::Layout::left_to_right(egui::Align::Center),
                            |ui| {
                                ui.label(RichText::new("Pack").size(12.0).strong().color(TEXT_MUTED));
                            },
                        );
                        ui.allocate_ui_with_layout(
                            Vec2::new(w_installed, 18.0),
                            egui::Layout::left_to_right(egui::Align::Center),
                            |ui| {
                                ui.label(
                                    RichText::new("Installed").size(12.0).strong().color(TEXT_MUTED),
                                );
                            },
                        );
                        ui.allocate_ui_with_layout(
                            Vec2::new(w_latest, 18.0),
                            egui::Layout::left_to_right(egui::Align::Center),
                            |ui| {
                                ui.label(
                                    RichText::new("Latest").size(12.0).strong().color(TEXT_MUTED),
                                );
                            },
                        );
                        ui.allocate_ui_with_layout(
                            Vec2::new(w_download, 18.0),
                            egui::Layout::left_to_right(egui::Align::Center),
                            |ui| {
                                ui.label(
                                    RichText::new("Download").size(12.0).strong().color(TEXT_MUTED),
                                );
                            },
                        );
                        ui.allocate_ui_with_layout(
                            Vec2::new(w_action, 18.0),
                            egui::Layout::left_to_right(egui::Align::Center),
                            |ui| {
                                ui.label(
                                    RichText::new("Action").size(12.0).strong().color(TEXT_MUTED),
                                );
                            },
                        );
                    });
                });

            ui.add_space(4.0);

            let can_run_actions = !self.checking
                && !self.is_busy()
                && self.resolved_mods_dir().is_some()
                && self.running_process.is_none();
            let disabled_reason = if self.running_process.is_some() {
                "Close Satisfactory before updating"
            } else if self.resolved_mods_dir().is_none() {
                "Select a Mods folder first"
            } else if self.self_updating {
                "Updater self-update in progress"
            } else if self.updating {
                "Update already in progress"
            } else {
                "Checking GitHub releases..."
            };

            let mut row_idx = 0usize;
            for plugin in PluginId::ALL {
                if !plugin.applicable_to(self.config.target) {
                    continue;
                }

                let installed = self
                    .installed_versions
                    .get(&plugin)
                    .and_then(|o| o.as_deref())
                    .map(str::to_string);
                let asset = self
                    .release_plan
                    .as_ref()
                    .and_then(|p| p.assets.get(&plugin))
                    .cloned();
                let enabled = self.is_pack_enabled(plugin);
                let live = self.pack_live_status.get(&plugin).cloned();

                let row_bg = if row_idx.is_multiple_of(2) {
                    Color32::from_rgb(0x20, 0x1D, 0x29)
                } else {
                    Color32::from_rgb(0x18, 0x16, 0x20)
                };
                row_idx += 1;

                egui::Frame::new()
                    .fill(row_bg)
                    .corner_radius(CornerRadius::same(6))
                    .inner_margin(egui::Margin::symmetric(8, 6))
                    .show(ui, |ui| {
                        let row_h = 36.0_f32;
                        ui.horizontal(|ui| {
                            ui.spacing_mut().item_spacing.x = col_gap;

                            // Column 1: Checkbox + single-line Pack Name & Subtitle
                            ui.allocate_ui_with_layout(
                                Vec2::new(w_pack, row_h),
                                egui::Layout::left_to_right(egui::Align::Center),
                                |ui| {
                                    if plugin.required_for(self.config.target) {
                                        let mut locked = true;
                                        ui.add_enabled(
                                            false,
                                            egui::Checkbox::without_text(&mut locked),
                                        );
                                    } else {
                                        let busy = self.is_busy();
                                        let opt = match plugin {
                                            PluginId::FantisFactoryMedia => {
                                                &mut self.config.install_media
                                            }
                                            PluginId::FantisFactoryIcons => {
                                                &mut self.config.install_icons
                                            }
                                            _ => unreachable!(),
                                        };
                                        if ui
                                            .add_enabled(
                                                !busy,
                                                egui::Checkbox::without_text(opt),
                                            )
                                            .changed()
                                        {
                                            self.config.save();
                                        }
                                    }

                                    let text_w = (w_pack - 28.0).max(140.0);
                                    ui.allocate_ui_with_layout(
                                        Vec2::new(text_w, row_h),
                                        egui::Layout::top_down(egui::Align::LEFT),
                                        |ui| {
                                            ui.spacing_mut().item_spacing.y = 1.0;
                                            ui.add(
                                                egui::Label::new(
                                                    RichText::new(plugin.display_name())
                                                        .size(13.5)
                                                        .strong()
                                                        .color(TEXT_PARCHMENT),
                                                )
                                                .truncate(),
                                            );
                                            ui.add(
                                                egui::Label::new(
                                                    RichText::new(plugin.subtitle())
                                                        .size(11.0)
                                                        .color(TEXT_MUTED),
                                                )
                                                .truncate(),
                                            );
                                        },
                                    );
                                },
                            );

                            // Column 2: Installed version
                            ui.allocate_ui_with_layout(
                                Vec2::new(w_installed, row_h),
                                egui::Layout::left_to_right(egui::Align::Center),
                                |ui| match &installed {
                                    Some(v) => {
                                        ui.add(
                                            egui::Label::new(
                                                RichText::new(format!("v{v}"))
                                                    .color(TEXT_PARCHMENT),
                                            )
                                            .truncate(),
                                        );
                                    }
                                    None => {
                                        ui.add(
                                            egui::Label::new(
                                                RichText::new("Not installed").color(TEXT_MUTED),
                                            )
                                            .truncate(),
                                        );
                                    }
                                },
                            );

                            // Column 3: Latest version
                            ui.allocate_ui_with_layout(
                                Vec2::new(w_latest, row_h),
                                egui::Layout::left_to_right(egui::Align::Center),
                                |ui| match &asset {
                                    Some(a) => {
                                        ui.add(
                                            egui::Label::new(
                                                RichText::new(format!("v{}", a.version))
                                                    .color(TEXT_PARCHMENT),
                                            )
                                            .truncate(),
                                        )
                                        .on_hover_text(format!(
                                            "{} (from {})",
                                            a.asset_name, a.release_tag
                                        ));
                                    }
                                    None if self.checking => {
                                        ui.label(RichText::new("...").color(TEXT_MUTED));
                                    }
                                    None => {
                                        ui.label(RichText::new("—").color(TEXT_MUTED));
                                    }
                                },
                            );

                            // Column 4: Download size
                            let sync = asset.as_ref().map(|a| {
                                needs_update(
                                    plugin,
                                    installed.as_deref(),
                                    &a.version,
                                    self.force_reinstall,
                                )
                            });
                            ui.allocate_ui_with_layout(
                                Vec2::new(w_download, row_h),
                                egui::Layout::left_to_right(egui::Align::Center),
                                |ui| {
                                    if !enabled {
                                        ui.label(RichText::new("—").color(TEXT_MUTED));
                                    } else if let (Some(a), Some(st)) = (&asset, sync) {
                                        match st {
                                            PackSyncState::UpToDate => {
                                                ui.label(RichText::new("—").color(TEXT_MUTED));
                                            }
                                            PackSyncState::UpdateAvailable => {
                                                ui.label(
                                                    RichText::new(format_bytes(a.size_bytes))
                                                        .color(MANA_CYAN),
                                                );
                                            }
                                            PackSyncState::NotInstalled => {
                                                ui.label(
                                                    RichText::new(format_bytes(a.size_bytes))
                                                        .color(STATUS_AMBER),
                                                );
                                            }
                                        }
                                    } else {
                                        ui.label(RichText::new("—").color(TEXT_MUTED));
                                    }
                                },
                            );

                            // Column 5: Interactive per-pack Action Button or compact Status Pill
                            ui.allocate_ui_with_layout(
                                Vec2::new(w_action, row_h),
                                egui::Layout::left_to_right(egui::Align::Center),
                                |ui| {
                                    let btn_size = Vec2::new(w_action - 4.0, 26.0);
                                    if !enabled {
                                        status_pill(ui, "Skipped", TEXT_MUTED, w_action - 4.0);
                                    } else if let Some(live_text) = &live {
                                        let col = if live_text.starts_with("Installed") {
                                            STATUS_GREEN
                                        } else {
                                            MANA_CYAN
                                        };
                                        status_pill(ui, live_text, col, w_action - 4.0);
                                    } else if let (Some(a), Some(st)) = (&asset, sync) {
                                        match st {
                                            PackSyncState::UpToDate => {
                                                status_pill(
                                                    ui,
                                                    "Up to date",
                                                    STATUS_GREEN,
                                                    w_action - 4.0,
                                                );
                                            }
                                            PackSyncState::UpdateAvailable => {
                                                let lbl = if self.force_reinstall {
                                                    "Reinstall"
                                                } else {
                                                    "Update"
                                                };
                                                let btn = egui::Button::new(
                                                    RichText::new(lbl)
                                                        .size(12.0)
                                                        .strong()
                                                        .color(if can_run_actions {
                                                            Color32::from_rgb(0x0B, 0x13, 0x18)
                                                        } else {
                                                            TEXT_MUTED
                                                        }),
                                                )
                                                .fill(if can_run_actions {
                                                    MANA_CYAN
                                                } else {
                                                    BG_INPUT
                                                })
                                                .stroke(Stroke::new(
                                                    1.0_f32,
                                                    if can_run_actions {
                                                        Color32::from_rgb(0x7A, 0xE4, 0xFF)
                                                    } else {
                                                        BORDER_BRASS_DIM
                                                    },
                                                ))
                                                .corner_radius(CornerRadius::same(6))
                                                .min_size(btn_size);
                                                let resp = ui
                                                    .add_enabled(can_run_actions, btn)
                                                    .on_disabled_hover_text(disabled_reason)
                                                    .on_hover_text(format!(
                                                        "Download & install {} v{} ({})",
                                                        plugin.display_name(),
                                                        a.version,
                                                        format_bytes(a.size_bytes)
                                                    ));
                                                if resp.clicked() {
                                                    pending_single_pack = Some(a.clone());
                                                }
                                            }
                                            PackSyncState::NotInstalled => {
                                                let btn = egui::Button::new(
                                                    RichText::new("Install")
                                                        .size(12.0)
                                                        .strong()
                                                        .color(if can_run_actions {
                                                            BG_OBSIDIAN
                                                        } else {
                                                            TEXT_MUTED
                                                        }),
                                                )
                                                .fill(if can_run_actions {
                                                    STATUS_AMBER
                                                } else {
                                                    BG_INPUT
                                                })
                                                .stroke(Stroke::new(
                                                    1.0_f32,
                                                    if can_run_actions {
                                                        BRASS_HOVER
                                                    } else {
                                                        BORDER_BRASS_DIM
                                                    },
                                                ))
                                                .corner_radius(CornerRadius::same(6))
                                                .min_size(btn_size);
                                                let resp = ui
                                                    .add_enabled(can_run_actions, btn)
                                                    .on_disabled_hover_text(disabled_reason)
                                                    .on_hover_text(format!(
                                                        "Download & install {} v{} ({})",
                                                        plugin.display_name(),
                                                        a.version,
                                                        format_bytes(a.size_bytes)
                                                    ));
                                                if resp.clicked() {
                                                    pending_single_pack = Some(a.clone());
                                                }
                                            }
                                        }
                                    } else {
                                        status_pill(
                                            ui,
                                            if self.checking {
                                                "Checking..."
                                            } else {
                                                "Unavailable"
                                            },
                                            TEXT_MUTED,
                                            w_action - 4.0,
                                        );
                                    }
                                },
                            );
                        });
                    });

                ui.add_space(4.0);
            }
        });

        if let Some(pack) = pending_single_pack {
            self.start_install_packs(ctx, vec![pack]);
        }
    }

    fn render_footer(&mut self, ui: &mut egui::Ui, ctx: &egui::Context) {
        if self.updating {
            card_frame().show(ui, |ui| {
                if let Some(st) = &self.active_state {
                    let overall = if st.pack_total > 0 {
                        ((st.pack_index as f32) + st.pack_fraction) / (st.pack_total as f32)
                    } else {
                        0.0
                    };
                    ui.horizontal(|ui| {
                        ui.label(
                            RichText::new(format!(
                                "[{}/{}] {}",
                                st.pack_index + 1,
                                st.pack_total,
                                st.phase_label
                            ))
                            .strong()
                            .color(TEXT_PARCHMENT),
                        );
                        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                            if st.speed_bps > 1.0 && st.total_bytes > 0 {
                                let rem = st.total_bytes.saturating_sub(st.downloaded_bytes);
                                let eta_secs = (rem as f64 / st.speed_bps).ceil() as u64;
                                let eta = if eta_secs >= 60 {
                                    format!("{}m {:02}s", eta_secs / 60, eta_secs % 60)
                                } else {
                                    format!("{eta_secs}s")
                                };
                                ui.label(
                                    RichText::new(format!(
                                        "{} / {}  •  {:.1} MB/s  •  ETA {}",
                                        format_bytes(st.downloaded_bytes),
                                        format_bytes(st.total_bytes),
                                        st.speed_bps / (1024.0 * 1024.0),
                                        eta
                                    ))
                                    .size(11.5)
                                    .color(MANA_CYAN),
                                );
                            }
                        });
                    });

                    ui.add_space(6.0);
                    ui.add(
                        egui::ProgressBar::new(overall.clamp(0.0, 1.0))
                            .fill(MANA_CYAN)
                            .corner_radius(CornerRadius::same(4))
                            .show_percentage(),
                    );
                    ui.add_space(6.0);
                    ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                        let cancel_btn = egui::Button::new(
                            RichText::new("Cancel").strong().color(STATUS_RED),
                        )
                        .stroke(Stroke::new(1.0_f32, STATUS_RED));
                        if ui.add(cancel_btn).clicked() {
                            self.cancel_flag.store(true, Ordering::Relaxed);
                            self.push_log("Cancelling update...".to_string());
                        }
                    });
                }
            });
            return;
        }

        let selected = self.compute_selected_packs();
        let total_bytes: u64 = selected.iter().map(|p| p.size_bytes).sum();
        let any_installed = self
            .installed_versions
            .get(&PluginId::FantisFactory)
            .and_then(|v| v.as_ref())
            .is_some();

        let primary_label = if self.checking {
            "Checking GitHub...".to_string()
        } else if selected.is_empty() {
            "All Packs Up to Date".to_string()
        } else if self.force_reinstall {
            format!(
                "Reinstall {} Pack{} ({})",
                selected.len(),
                if selected.len() == 1 { "" } else { "s" },
                format_bytes(total_bytes)
            )
        } else if !any_installed {
            format!("Install FantisFactory ({})", format_bytes(total_bytes))
        } else {
            format!(
                "Update {} Pack{} ({})",
                selected.len(),
                if selected.len() == 1 { "" } else { "s" },
                format_bytes(total_bytes)
            )
        };

        let can_install = !self.checking
            && !self.is_busy()
            && !selected.is_empty()
            && self.resolved_mods_dir().is_some()
            && self.running_process.is_none();

        ui.horizontal(|ui| {
            let primary_btn = egui::Button::new(
                RichText::new(primary_label)
                    .size(14.5)
                    .strong()
                    .color(if can_install { BG_OBSIDIAN } else { TEXT_MUTED }),
            )
            .fill(if can_install { BRASS_GOLD } else { BG_CARD })
            .stroke(Stroke::new(
                1.0_f32,
                if can_install {
                    BRASS_HOVER
                } else {
                    BORDER_BRASS_DIM
                },
            ))
            .corner_radius(CornerRadius::same(6))
            .min_size(Vec2::new(235.0, 36.0));

            if ui.add_enabled(can_install, primary_btn).clicked() {
                self.start_install(ctx);
            }

            ui.add_space(6.0);

            if ui
                .add_enabled(
                    !self.checking && !self.is_busy(),
                    egui::Button::new("Check for Updates").min_size(Vec2::new(0.0, 34.0)),
                )
                .clicked()
            {
                self.refresh_local_scan();
                self.start_check_updates(ctx);
            }

            if let Some(dir) = self.resolved_mods_dir() {
                if ui
                    .add_enabled(
                        dir.exists(),
                        egui::Button::new("Open Mods Folder").min_size(Vec2::new(0.0, 34.0)),
                    )
                    .clicked()
                {
                    open_directory(&dir);
                }
            }

            if let Some(plan) = &self.release_plan {
                if is_safe_github_release_url(&plan.release_url) {
                    let resp = ui.add(
                        egui::Button::new("Release Notes").min_size(Vec2::new(0.0, 34.0)),
                    );
                    let resp = if !plan.release_notes.trim().is_empty() {
                        let preview: String = plan.release_notes.chars().take(280).collect();
                        resp.on_hover_text(preview)
                    } else {
                        resp
                    };
                    if resp.clicked() {
                        open_external_url(&plan.release_url);
                    }
                }
            }
        });
    }

    fn render_activity_log(&mut self, ui: &mut egui::Ui, ctx: &egui::Context) {
        ui.horizontal(|ui| {
            let arrow = if self.log_open { "▼" } else { "▶" };
            if ui
                .add(
                    egui::Button::new(
                        RichText::new(format!("{arrow} Activity Log ({})", self.logs.len()))
                            .size(12.0)
                            .color(TEXT_MUTED),
                    )
                    .frame(false),
                )
                .clicked()
            {
                self.log_open = !self.log_open;
            }
            if self.log_open {
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    if ui
                        .add(egui::Button::new(RichText::new("Copy Log").size(11.5)))
                        .clicked()
                    {
                        ctx.copy_text(self.logs.join("\n"));
                        self.push_log("Copied log to clipboard.".to_string());
                    }
                });
            }
        });

        if self.log_open {
            egui::Frame::new()
                .fill(BG_INPUT)
                .stroke(Stroke::new(1.0_f32, BORDER_BRASS_DIM))
                .corner_radius(CornerRadius::same(6))
                .inner_margin(8.0)
                .show(ui, |ui| {
                    egui::ScrollArea::vertical()
                        .max_height(110.0)
                        .stick_to_bottom(true)
                        .show(ui, |ui| {
                            for line in &self.logs {
                                ui.label(
                                    RichText::new(line)
                                        .monospace()
                                        .size(11.0)
                                        .color(TEXT_MUTED),
                                );
                            }
                        });
                });
        }
    }
}

fn card_frame() -> egui::Frame {
    egui::Frame::new()
        .fill(BG_CARD)
        .stroke(Stroke::new(1.0_f32, BORDER_BRASS_DIM))
        .corner_radius(CornerRadius::same(8))
        .inner_margin(12.0)
}

fn status_pill(ui: &mut egui::Ui, text: &str, color: Color32, width: f32) {
    egui::Frame::new()
        .fill(Color32::from_rgba_unmultiplied(
            color.r(),
            color.g(),
            color.b(),
            28,
        ))
        .stroke(Stroke::new(1.0_f32, color))
        .corner_radius(CornerRadius::same(10))
        .inner_margin(egui::Margin::symmetric(6, 3))
        .show(ui, |ui| {
            ui.allocate_ui_with_layout(
                Vec2::new((width - 12.0).max(56.0), 16.0),
                egui::Layout::centered_and_justified(egui::Direction::LeftToRight),
                |ui| {
                    ui.add(
                        egui::Label::new(RichText::new(text).size(11.0).strong().color(color))
                            .truncate(),
                    );
                },
            );
        });
}

fn apply_theme(ctx: &egui::Context) {
    let mut visuals = egui::Visuals::dark();
    visuals.window_fill = BG_OBSIDIAN;
    visuals.panel_fill = BG_OBSIDIAN;
    visuals.faint_bg_color = Color32::from_rgb(0x21, 0x1E, 0x2A);
    visuals.extreme_bg_color = BG_INPUT;
    visuals.override_text_color = Some(TEXT_PARCHMENT);

    visuals.widgets.noninteractive.bg_fill = BG_CARD;
    visuals.widgets.noninteractive.bg_stroke = Stroke::new(1.0_f32, BORDER_BRASS_DIM);
    visuals.widgets.noninteractive.corner_radius = CornerRadius::same(5);

    visuals.widgets.inactive.bg_fill = Color32::from_rgb(0x2B, 0x27, 0x38);
    visuals.widgets.inactive.bg_stroke = Stroke::new(1.0_f32, Color32::from_rgb(0x78, 0x61, 0x3B));
    visuals.widgets.inactive.corner_radius = CornerRadius::same(5);

    visuals.widgets.hovered.bg_fill = Color32::from_rgb(0x30, 0x2A, 0x3C);
    visuals.widgets.hovered.bg_stroke = Stroke::new(1.0_f32, BRASS_GOLD);
    visuals.widgets.hovered.corner_radius = CornerRadius::same(5);

    visuals.widgets.active.bg_fill = Color32::from_rgb(0x3A, 0x31, 0x45);
    visuals.widgets.active.bg_stroke = Stroke::new(1.0_f32, BRASS_HOVER);
    visuals.widgets.active.corner_radius = CornerRadius::same(5);

    visuals.selection.bg_fill = Color32::from_rgb(0x2A, 0x56, 0x6B);
    visuals.selection.stroke = Stroke::new(1.0_f32, MANA_CYAN);

    ctx.set_visuals(visuals);
}

fn load_logo_texture(ctx: &egui::Context) -> (Option<TextureHandle>, f32) {
    let Ok(img) = image::load_from_memory(LOGO_PNG) else {
        return (None, 4.0);
    };
    let rgba = img.to_rgba8();
    let (w, h) = rgba.dimensions();
    let color_image = egui::ColorImage::from_rgba_unmultiplied([w as usize, h as usize], &rgba);
    let tex = ctx.load_texture("ff_logo", color_image, egui::TextureOptions::LINEAR);
    (Some(tex), w as f32 / (h.max(1) as f32))
}

fn open_directory(dir: &Path) {
    if !dir.is_dir() {
        return;
    }
    #[cfg(windows)]
    {
        let _ = Command::new("explorer.exe").arg(dir).spawn();
    }
    #[cfg(target_os = "macos")]
    {
        let _ = Command::new("open").arg(dir).spawn();
    }
    #[cfg(all(unix, not(target_os = "macos")))]
    {
        let _ = Command::new("xdg-open").arg(dir).spawn();
    }
}

fn open_external_url(url: &str) {
    if !is_safe_github_release_url(url) {
        return;
    }
    #[cfg(windows)]
    {
        open_url_windows_shell_execute(url);
    }
    #[cfg(target_os = "macos")]
    {
        let _ = Command::new("open").arg(url).spawn();
    }
    #[cfg(all(unix, not(target_os = "macos")))]
    {
        let _ = Command::new("xdg-open").arg(url).spawn();
    }
}

#[cfg(windows)]
fn open_url_windows_shell_execute(url: &str) {
    use std::ffi::OsStr;
    use std::os::windows::ffi::OsStrExt;
    use std::ptr::{null, null_mut};

    #[link(name = "shell32")]
    extern "system" {
        fn ShellExecuteW(
            hwnd: *mut std::ffi::c_void,
            lp_operation: *const u16,
            lp_file: *const u16,
            lp_parameters: *const u16,
            lp_directory: *const u16,
            n_show_cmd: i32,
        ) -> isize;
    }

    const SW_SHOWNORMAL: i32 = 1;
    let op: Vec<u16> = OsStr::new("open").encode_wide().chain(Some(0)).collect();
    let file: Vec<u16> = OsStr::new(url).encode_wide().chain(Some(0)).collect();
    // SAFETY: `op` and `file` are valid NUL-terminated UTF-16 buffers alive across the call.
    unsafe {
        ShellExecuteW(
            null_mut(),
            op.as_ptr(),
            file.as_ptr(),
            null(),
            null(),
            SW_SHOWNORMAL,
        );
    }
}
