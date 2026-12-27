use crate::config::TargetPlatform;
use serde::Deserialize;
use std::collections::HashMap;
use std::time::Duration;
use ureq::tls::{TlsConfig, TlsProvider};

pub const FANTIS_REPO: &str = "drakkhis/fantisfactory";
pub const SML_REPO: &str = "satisfactorymodding/SatisfactoryModLoader";
pub const MIN_SML_VERSION: &str = "3.12.1";

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum PluginId {
    FantisFactory,
    FantisFactoryMedia,
    FantisFactoryIcons,
    FantisFactoryFauna,
    Sml,
}

impl PluginId {
    pub const FANTIS_PACKS: [PluginId; 4] = [
        PluginId::FantisFactory,
        PluginId::FantisFactoryMedia,
        PluginId::FantisFactoryIcons,
        PluginId::FantisFactoryFauna,
    ];

    pub const ALL: [PluginId; 5] = [
        PluginId::FantisFactory,
        PluginId::FantisFactoryMedia,
        PluginId::FantisFactoryIcons,
        PluginId::FantisFactoryFauna,
        PluginId::Sml,
    ];

    pub fn folder_name(self) -> &'static str {
        match self {
            PluginId::FantisFactory => "FantisFactory",
            PluginId::FantisFactoryMedia => "FantisFactoryMedia",
            PluginId::FantisFactoryIcons => "FantisFactoryIcons",
            PluginId::FantisFactoryFauna => "FantisFactoryFauna",
            PluginId::Sml => "SML",
        }
    }

    pub fn display_name(self) -> &'static str {
        match self {
            PluginId::FantisFactory => "FantisFactory",
            PluginId::FantisFactoryMedia => "Media Pack",
            PluginId::FantisFactoryIcons => "Icons & UI Pack",
            PluginId::FantisFactoryFauna => "Fantasy Fauna Pack",
            PluginId::Sml => "Satisfactory Mod Loader",
        }
    }

    pub fn subtitle(self) -> &'static str {
        match self {
            PluginId::FantisFactory => "Core overhaul, meshes, materials & C++ runtime",
            PluginId::FantisFactoryMedia => "Audio, ADA voiceover, Boombox tapes & intro",
            PluginId::FantisFactoryIcons => "Standard/HC/Mono icons, Spire slides & UI theme",
            PluginId::FantisFactoryFauna => "Fantasy creatures, animations & hitboxes",
            PluginId::Sml => "Required mod loader dependency (>= 3.12.1)",
        }
    }

    pub fn applicable_to(self, target: TargetPlatform) -> bool {
        match self {
            PluginId::FantisFactoryMedia | PluginId::FantisFactoryIcons => !target.is_server(),
            PluginId::FantisFactory | PluginId::FantisFactoryFauna | PluginId::Sml => true,
        }
    }

    pub fn required_for(self, target: TargetPlatform) -> bool {
        match self {
            PluginId::FantisFactory | PluginId::FantisFactoryFauna | PluginId::Sml => true,
            PluginId::FantisFactoryMedia | PluginId::FantisFactoryIcons => {
                let _ = target;
                false
            }
        }
    }
}

#[derive(Debug, Clone)]
pub struct ReleaseAssetInfo {
    pub plugin: PluginId,
    pub version: String,
    pub asset_name: String,
    pub download_url: String,
    pub size_bytes: u64,
    pub release_tag: String,
}

#[derive(Debug, Clone)]
pub struct ReleasePlan {
    pub latest_tag: String,
    pub release_name: String,
    pub release_url: String,
    pub published_at: String,
    pub release_notes: String,
    pub assets: HashMap<PluginId, ReleaseAssetInfo>,
    pub sml_error: Option<String>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct GhRelease {
    pub tag_name: String,
    #[serde(default)]
    pub name: Option<String>,
    #[serde(default)]
    pub html_url: String,
    #[serde(default)]
    pub published_at: Option<String>,
    #[serde(default)]
    pub body: Option<String>,
    #[serde(default)]
    pub draft: bool,
    #[serde(default)]
    pub prerelease: bool,
    #[serde(default)]
    pub assets: Vec<GhAsset>,
}

#[derive(Debug, Clone, Deserialize)]
pub struct GhAsset {
    pub name: String,
    pub size: u64,
    pub browser_download_url: String,
}

pub fn build_http_agent() -> ureq::Agent {
    #[cfg(windows)]
    let tls_provider = TlsProvider::NativeTls;
    #[cfg(not(windows))]
    let tls_provider = TlsProvider::Rustls;

    let tls = TlsConfig::builder().provider(tls_provider).build();
    let config = ureq::Agent::config_builder()
        .tls_config(tls)
        .user_agent(format!(
            "FantisFactory-Updater/{}",
            env!("CARGO_PKG_VERSION")
        ))
        .timeout_connect(Some(Duration::from_secs(20)))
        .timeout_recv_body(None)
        .build();
    ureq::Agent::new_with_config(config)
}

/// Parses `{plugin_folder}-{semver}.smod` while ensuring `FantisFactory` never
/// accidentally matches `FantisFactoryMedia-1.2.7.smod`.
pub fn parse_plugin_asset_version(asset_name: &str, plugin_folder: &str) -> Option<String> {
    let prefix = format!("{plugin_folder}-");
    let lower = asset_name.to_ascii_lowercase();
    let prefix_lower = prefix.to_ascii_lowercase();
    if !lower.starts_with(&prefix_lower) || !lower.ends_with(".smod") {
        return None;
    }
    let ver = &asset_name[prefix.len()..asset_name.len() - ".smod".len()];
    let first = ver.chars().next()?;
    if !first.is_ascii_digit() {
        return None;
    }
    Some(ver.to_string())
}

fn strip_leading_v(tag: &str) -> String {
    tag.trim()
        .strip_prefix('v')
        .or_else(|| tag.trim().strip_prefix('V'))
        .unwrap_or(tag.trim())
        .to_string()
}

fn find_asset_in_release(
    release: &GhRelease,
    plugin: PluginId,
    target: TargetPlatform,
) -> Option<ReleaseAssetInfo> {
    let folder = plugin.folder_name();

    // Server bandwidth optimization: prefer lightweight `{Plugin}-{TargetServer}.zip` (e.g. 3 MB vs 828 MB .smod)
    if let Some(suffix) = target.server_zip_suffix() {
        let server_zip_name = format!("{folder}-{suffix}");
        if let Some(asset) = release
            .assets
            .iter()
            .find(|a| a.name.eq_ignore_ascii_case(&server_zip_name))
        {
            // Try to infer exact plugin version from companion `.smod` on the same release first, else release tag
            let version = release
                .assets
                .iter()
                .find_map(|a| parse_plugin_asset_version(&a.name, folder))
                .unwrap_or_else(|| strip_leading_v(&release.tag_name));
            return Some(ReleaseAssetInfo {
                plugin,
                version,
                asset_name: asset.name.clone(),
                download_url: asset.browser_download_url.clone(),
                size_bytes: asset.size,
                release_tag: release.tag_name.clone(),
            });
        }
    }

    // Standard multi-target `.smod`
    for asset in &release.assets {
        if let Some(ver) = parse_plugin_asset_version(&asset.name, folder) {
            return Some(ReleaseAssetInfo {
                plugin,
                version: ver,
                asset_name: asset.name.clone(),
                download_url: asset.browser_download_url.clone(),
                size_bytes: asset.size,
                release_tag: release.tag_name.clone(),
            });
        }
    }

    None
}

fn is_mod_release(release: &GhRelease) -> bool {
    if release.tag_name.to_ascii_lowercase().starts_with("updater-") {
        return false;
    }
    release.assets.iter().any(|a| {
        let lower = a.name.to_ascii_lowercase();
        lower.ends_with(".smod") || lower.ends_with("server.zip")
    })
}

pub fn resolve_release_plan_from_releases(
    releases: &[GhRelease],
    sml_release: Option<&GhRelease>,
    sml_error: Option<String>,
    target: TargetPlatform,
    include_prereleases: bool,
) -> Result<ReleasePlan, String> {
    let eligible: Vec<&GhRelease> = releases
        .iter()
        .filter(|r| !r.draft && (include_prereleases || !r.prerelease) && is_mod_release(r))
        .collect();

    let primary = eligible
        .first()
        .copied()
        .ok_or_else(|| "No matching GitHub release found for drakkhis/fantisfactory.".to_string())?;

    let mut assets = HashMap::new();
    for plugin in PluginId::FANTIS_PACKS {
        if !plugin.applicable_to(target) {
            continue;
        }
        // Look on the primary release first, then fall back to earlier releases
        // in case a future release omits unchanged companion packs.
        for rel in &eligible {
            if let Some(found) = find_asset_in_release(rel, plugin, target) {
                assets.insert(plugin, found);
                break;
            }
        }
    }

    if let Some(sml_rel) = sml_release {
        let preferred_name = target.sml_zip_name();
        let chosen = sml_rel
            .assets
            .iter()
            .find(|a| a.name.eq_ignore_ascii_case(preferred_name))
            .or_else(|| {
                sml_rel
                    .assets
                    .iter()
                    .find(|a| a.name.eq_ignore_ascii_case("SML.zip"))
            });
        if let Some(asset) = chosen {
            assets.insert(
                PluginId::Sml,
                ReleaseAssetInfo {
                    plugin: PluginId::Sml,
                    version: strip_leading_v(&sml_rel.tag_name),
                    asset_name: asset.name.clone(),
                    download_url: asset.browser_download_url.clone(),
                    size_bytes: asset.size,
                    release_tag: sml_rel.tag_name.clone(),
                },
            );
        }
    }

    let release_name = primary
        .name
        .as_deref()
        .filter(|s| !s.trim().is_empty())
        .unwrap_or(&primary.tag_name)
        .to_string();

    Ok(ReleasePlan {
        latest_tag: primary.tag_name.clone(),
        release_name,
        release_url: primary.html_url.clone(),
        published_at: primary.published_at.clone().unwrap_or_default(),
        release_notes: primary.body.clone().unwrap_or_default(),
        assets,
        sml_error,
    })
}

pub fn fetch_release_plan(
    target: TargetPlatform,
    include_prereleases: bool,
) -> Result<ReleasePlan, String> {
    let agent = build_http_agent();
    let ff_url = format!("https://api.github.com/repos/{FANTIS_REPO}/releases?per_page=15");
    let releases: Vec<GhRelease> = agent
        .get(&ff_url)
        .header("Accept", "application/vnd.github+json")
        .call()
        .map_err(|e| format!("Failed to query GitHub releases for {FANTIS_REPO}: {e}"))?
        .into_body()
        .read_json()
        .map_err(|e| format!("Failed to parse GitHub releases JSON: {e}"))?;

    let sml_url = format!("https://api.github.com/repos/{SML_REPO}/releases/latest");
    let (sml_release, sml_error) = match agent
        .get(&sml_url)
        .header("Accept", "application/vnd.github+json")
        .call()
    {
        Ok(resp) => match resp.into_body().read_json::<GhRelease>() {
            Ok(rel) => (Some(rel), None),
            Err(e) => (None, Some(format!("Failed to parse SML release JSON: {e}"))),
        },
        Err(e) => (None, Some(format!("Could not query SML latest release: {e}"))),
    };

    resolve_release_plan_from_releases(
        &releases,
        sml_release.as_ref(),
        sml_error,
        target,
        include_prereleases,
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_release(tag: &str, assets: Vec<(&str, u64)>) -> GhRelease {
        GhRelease {
            tag_name: tag.to_string(),
            name: Some(format!("FantisFactory {tag}")),
            html_url: format!("https://github.com/{FANTIS_REPO}/releases/tag/{tag}"),
            published_at: Some("2026-12-26T12:00:00Z".to_string()),
            body: Some("Notes".to_string()),
            draft: false,
            prerelease: false,
            assets: assets
                .into_iter()
                .map(|(name, size)| GhAsset {
                    name: name.to_string(),
                    size,
                    browser_download_url: format!("https://example.invalid/{name}"),
                })
                .collect(),
        }
    }

    #[test]
    fn parses_plugin_smod_versions_without_prefix_collisions() {
        assert_eq!(
            parse_plugin_asset_version("FantisFactory-0.9.13.smod", "FantisFactory"),
            Some("0.9.13".to_string())
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactoryMedia-1.2.7.smod", "FantisFactory"),
            None
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactory-LinuxServer.zip", "FantisFactory"),
            None
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactoryMedia-1.2.7.smod", "FantisFactoryMedia"),
            Some("1.2.7".to_string())
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactoryFauna-1.0.2.smod", "FantisFactoryFauna"),
            Some("1.0.2".to_string())
        );
    }

    #[test]
    fn resolves_client_packs_with_multi_release_fallback() {
        let r_new = sample_release(
            "v0.9.14",
            vec![
                ("FantisFactory-0.9.14.smod", 868_000_000),
                ("FantisFactory-LinuxServer.zip", 3_400_000),
            ],
        );
        let r_old = sample_release(
            "v0.9.13",
            vec![
                ("FantisFactory-0.9.13.smod", 868_000_000),
                ("FantisFactoryMedia-1.2.7.smod", 611_000_000),
                ("FantisFactoryIcons-1.2.5.smod", 140_000_000),
                ("FantisFactoryFauna-1.0.2.smod", 69_000_000),
            ],
        );
        let sml = sample_release(
            "v3.12.1",
            vec![
                ("SML-Windows.zip", 38_000_000),
                ("SML-LinuxServer.zip", 6_500_000),
                ("SML.zip", 63_000_000),
            ],
        );

        let plan = resolve_release_plan_from_releases(
            &[r_new, r_old],
            Some(&sml),
            None,
            TargetPlatform::WindowsClient,
            false,
        )
        .unwrap();

        assert_eq!(plan.latest_tag, "v0.9.14");
        assert_eq!(plan.assets[&PluginId::FantisFactory].version, "0.9.14");
        assert_eq!(plan.assets[&PluginId::FantisFactoryMedia].version, "1.2.7");
        assert_eq!(plan.assets[&PluginId::FantisFactoryMedia].release_tag, "v0.9.13");
        assert_eq!(plan.assets[&PluginId::FantisFactoryIcons].version, "1.2.5");
        assert_eq!(plan.assets[&PluginId::FantisFactoryFauna].version, "1.0.2");
        assert_eq!(plan.assets[&PluginId::Sml].asset_name, "SML-Windows.zip");
        assert_eq!(plan.assets[&PluginId::Sml].version, "3.12.1");
    }

    #[test]
    fn prefers_lightweight_server_zip_and_skips_client_only_packs() {
        let rel = sample_release(
            "v0.9.13",
            vec![
                ("FantisFactory-0.9.13.smod", 868_000_000),
                ("FantisFactoryMedia-1.2.7.smod", 611_000_000),
                ("FantisFactoryIcons-1.2.5.smod", 140_000_000),
                ("FantisFactoryFauna-1.0.2.smod", 69_000_000),
                ("FantisFactory-LinuxServer.zip", 3_483_388),
            ],
        );
        let sml = sample_release(
            "v3.12.1",
            vec![
                ("SML-Windows.zip", 38_000_000),
                ("SML-LinuxServer.zip", 6_589_677),
            ],
        );

        let plan = resolve_release_plan_from_releases(
            &[rel],
            Some(&sml),
            None,
            TargetPlatform::LinuxServer,
            false,
        )
        .unwrap();

        assert_eq!(
            plan.assets[&PluginId::FantisFactory].asset_name,
            "FantisFactory-LinuxServer.zip"
        );
        assert_eq!(plan.assets[&PluginId::FantisFactory].version, "0.9.13");
        assert_eq!(
            plan.assets[&PluginId::FantisFactoryFauna].asset_name,
            "FantisFactoryFauna-1.0.2.smod"
        );
        assert!(!plan.assets.contains_key(&PluginId::FantisFactoryMedia));
        assert!(!plan.assets.contains_key(&PluginId::FantisFactoryIcons));
        assert_eq!(
            plan.assets[&PluginId::Sml].asset_name,
            "SML-LinuxServer.zip"
        );
    }

    #[test]
    fn ignores_updater_tool_releases() {
        let updater_rel = sample_release(
            "updater-v0.1.0",
            vec![
                ("FantisFactoryUpdater.exe", 4_700_000),
                ("FantisFactoryUpdater-linux-x86_64", 8_500_000),
                ("FantisFactoryUpdater-SHA256SUMS.txt", 200),
            ],
        );
        let mod_rel = sample_release(
            "v0.9.13",
            vec![
                ("FantisFactory-0.9.13.smod", 868_000_000),
                ("FantisFactoryMedia-1.2.7.smod", 611_000_000),
                ("FantisFactoryIcons-1.2.5.smod", 140_000_000),
                ("FantisFactoryFauna-1.0.2.smod", 69_000_000),
            ],
        );

        let plan = resolve_release_plan_from_releases(
            &[updater_rel, mod_rel],
            None,
            None,
            TargetPlatform::WindowsClient,
            false,
        )
        .unwrap();

        assert_eq!(plan.latest_tag, "v0.9.13");
        assert_eq!(plan.assets[&PluginId::FantisFactory].version, "0.9.13");
        assert_eq!(plan.assets[&PluginId::FantisFactoryMedia].version, "1.2.7");
    }
}
