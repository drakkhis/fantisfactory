use crate::config::TargetPlatform;
use semver::Version;
use serde::Deserialize;
use std::collections::{HashMap, HashSet};
use std::io::Read;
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
    pub sha256: Option<String>,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct UpdaterReleaseInfo {
    pub version: String,
    pub tag_name: String,
    pub release_url: String,
    pub asset_name: String,
    pub download_url: String,
    pub size_bytes: u64,
    pub sha256: Option<String>,
}

#[derive(Debug, Clone)]
pub struct ReleasePlan {
    pub latest_tag: String,
    pub release_name: String,
    pub release_url: String,
    pub published_at: String,
    pub release_notes: String,
    pub assets: HashMap<PluginId, ReleaseAssetInfo>,
    pub updater_release: Option<UpdaterReleaseInfo>,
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
    #[serde(default)]
    pub digest: Option<String>,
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
        .timeout_recv_response(Some(Duration::from_secs(30)))
        .timeout_per_read(Some(Duration::from_secs(20)))
        .timeout_recv_body(None)
        .build();
    ureq::Agent::new_with_config(config)
}

/// Normalizes a SHA-256 digest string (accepting optional `sha256:` prefix) into lowercase 64-char hex.
pub fn parse_sha256_digest(raw: &str) -> Option<String> {
    let trimmed = raw.trim();
    let hex = if trimmed.len() >= 7 && trimmed[..7].eq_ignore_ascii_case("sha256:") {
        &trimmed[7..]
    } else {
        trimmed
    };
    if hex.len() == 64 && hex.bytes().all(|b| b.is_ascii_hexdigit()) {
        Some(hex.to_ascii_lowercase())
    } else {
        None
    }
}

/// Parses standard `sha256sum` output (`<64-hex>  <filename>` or `<64-hex> *<filename>`)
/// into a map of lowercased basename -> lowercase 64-char hex digest.
pub fn parse_sha256sums(text: &str) -> HashMap<String, String> {
    let mut out = HashMap::new();
    for line in text.lines() {
        let trimmed = line.trim();
        if trimmed.is_empty() || trimmed.starts_with('#') {
            continue;
        }
        let mut parts = trimmed.splitn(2, char::is_whitespace);
        let Some(hash_raw) = parts.next() else {
            continue;
        };
        let Some(rest) = parts.next() else {
            continue;
        };
        let Some(digest) = parse_sha256_digest(hash_raw) else {
            continue;
        };
        let raw_name = rest.trim().trim_start_matches('*');
        let basename = raw_name.rsplit(['/', '\\']).next().unwrap_or(raw_name);
        if !basename.is_empty() {
            out.insert(basename.to_ascii_lowercase(), digest);
        }
    }
    out
}

/// Backfills missing `sha256` digests on resolved plan assets from a release's `SHA256SUMS.txt`.
pub fn apply_sha256sums_to_plan(plan: &mut ReleasePlan, release_tag: &str, sums_text: &str) {
    let sums = parse_sha256sums(sums_text);
    if sums.is_empty() {
        return;
    }
    for asset in plan.assets.values_mut() {
        if asset.sha256.is_none() && asset.release_tag == release_tag {
            if let Some(digest) = sums.get(&asset.asset_name.to_ascii_lowercase()) {
                asset.sha256 = Some(digest.clone());
            }
        }
    }
}

/// Backfills missing `sha256` on an `UpdaterReleaseInfo` from a release's `SHA256SUMS.txt`.
pub fn apply_sha256sums_to_updater_release(
    info: &mut UpdaterReleaseInfo,
    release_tag: &str,
    sums_text: &str,
) {
    if info.sha256.is_some() || info.tag_name != release_tag {
        return;
    }
    let sums = parse_sha256sums(sums_text);
    if let Some(digest) = sums.get(&info.asset_name.to_ascii_lowercase()) {
        info.sha256 = Some(digest.clone());
    }
}

/// Returns the expected GitHub release binary asset name for the host OS/architecture.
pub fn host_updater_asset_name() -> Option<&'static str> {
    #[cfg(all(windows, target_arch = "x86_64"))]
    {
        Some("FantisFactoryUpdater.exe")
    }
    #[cfg(all(target_os = "linux", target_arch = "x86_64"))]
    {
        Some("FantisFactoryUpdater-linux-x86_64")
    }
    #[cfg(not(any(
        all(windows, target_arch = "x86_64"),
        all(target_os = "linux", target_arch = "x86_64")
    )))]
    {
        None
    }
}

/// Parses an `updater-v<semver>` (or `updater-<semver>`) release tag into a strict `Version`.
/// Rejects prerelease tags unless `include_prereleases` is true.
pub fn parse_updater_tag_version(tag: &str, include_prereleases: bool) -> Option<Version> {
    let trimmed = tag.trim();
    if trimmed.len() <= "updater-".len()
        || !trimmed[.."updater-".len()].eq_ignore_ascii_case("updater-")
    {
        return None;
    }
    let rest = &trimmed["updater-".len()..];
    let ver_str = strip_leading_v(rest);
    let parsed = Version::parse(&ver_str).ok()?;
    if !include_prereleases && !parsed.pre.is_empty() {
        return None;
    }
    Some(parsed)
}

/// Strict SemVer comparison returning `true` only when `latest_version > current_version`.
pub fn is_updater_newer(current_version: &str, latest_version: &str) -> bool {
    match (Version::parse(current_version.trim()), Version::parse(latest_version.trim())) {
        (Ok(cur), Ok(lat)) => lat > cur,
        _ => false,
    }
}

/// Selects the highest-SemVer `updater-v*` release containing `host_asset_name` with a safe
/// `https://github.com/` download URL.
pub fn resolve_latest_updater_release(
    releases: &[GhRelease],
    host_asset_name: &str,
    include_prereleases: bool,
) -> Option<UpdaterReleaseInfo> {
    let mut best: Option<(Version, UpdaterReleaseInfo)> = None;
    for rel in releases {
        if rel.draft || (!include_prereleases && rel.prerelease) {
            continue;
        }
        let Some(ver) = parse_updater_tag_version(&rel.tag_name, include_prereleases) else {
            continue;
        };
        let Some(asset) = rel.assets.iter().find(|a| {
            a.name.eq_ignore_ascii_case(host_asset_name)
                && is_safe_github_release_url(&a.browser_download_url)
        }) else {
            continue;
        };
        let release_url = if is_safe_github_release_url(&rel.html_url) {
            rel.html_url.trim().to_string()
        } else {
            String::new()
        };
        let info = UpdaterReleaseInfo {
            version: ver.to_string(),
            tag_name: rel.tag_name.clone(),
            release_url,
            asset_name: asset.name.clone(),
            download_url: asset.browser_download_url.trim().to_string(),
            size_bytes: asset.size,
            sha256: asset.digest.as_deref().and_then(parse_sha256_digest),
        };
        let is_better = match &best {
            Some((best_ver, _)) => ver > *best_ver,
            None => true,
        };
        if is_better {
            best = Some((ver, info));
        }
    }
    best.map(|(_, info)| info)
}

fn fetch_release_sha256sums(agent: &ureq::Agent, release: &GhRelease) -> Option<String> {
    const MAX_SUMS_BYTES: u64 = 256 * 1024;
    let sums_asset = release.assets.iter().find(|a| {
        let lower = a.name.to_ascii_lowercase();
        lower == "sha256sums.txt"
            || lower.ends_with("sha256sums.txt")
            || lower == "sha256sums"
    })?;
    let resp = agent.get(&sums_asset.browser_download_url).call().ok()?;
    let mut buf = Vec::new();
    resp.into_body()
        .into_reader()
        .take(MAX_SUMS_BYTES)
        .read_to_end(&mut buf)
        .ok()?;
    String::from_utf8(buf).ok()
}

/// Parses `{plugin_folder}-{semver}.smod` using strict SemVer validation while
/// ensuring `FantisFactory` never matches `FantisFactoryMedia-1.2.7.smod`.
/// Rejects prerelease tags (including `-dev`) unless `include_prereleases` is true.
pub fn parse_plugin_asset_version(
    asset_name: &str,
    plugin_folder: &str,
    include_prereleases: bool,
) -> Option<String> {
    let prefix = format!("{plugin_folder}-");
    let lower = asset_name.to_ascii_lowercase();
    let prefix_lower = prefix.to_ascii_lowercase();
    if !lower.starts_with(&prefix_lower) || !lower.ends_with(".smod") {
        return None;
    }
    let ver_str = &asset_name[prefix.len()..asset_name.len() - ".smod".len()];
    let parsed = Version::parse(ver_str).ok()?;
    if !include_prereleases && !parsed.pre.is_empty() {
        return None;
    }
    Some(parsed.to_string())
}

fn strip_leading_v(tag: &str) -> String {
    tag.trim()
        .strip_prefix('v')
        .or_else(|| tag.trim().strip_prefix('V'))
        .unwrap_or(tag.trim())
        .to_string()
}

/// Validates that a GitHub release URL strictly uses `https://github.com/`
/// with no whitespace or control characters.
pub fn is_safe_github_release_url(url: &str) -> bool {
    let trimmed = url.trim();
    trimmed.starts_with("https://github.com/")
        && !trimmed.chars().any(|c| c.is_control() || c.is_whitespace())
}

fn find_asset_in_release(
    release: &GhRelease,
    plugin: PluginId,
    target: TargetPlatform,
    include_prereleases: bool,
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
            // Infer exact plugin version from a companion `.smod` on the same release first.
            // Only the primary FantisFactory plugin may fall back to the release tag; companion
            // packs have independent SemVers and must never inherit the main release tag.
            let pack_version = release
                .assets
                .iter()
                .find_map(|a| parse_plugin_asset_version(&a.name, folder, include_prereleases))
                .or_else(|| {
                    if plugin == PluginId::FantisFactory {
                        let tag_ver = strip_leading_v(&release.tag_name);
                        let parsed = Version::parse(&tag_ver).ok()?;
                        if !include_prereleases && !parsed.pre.is_empty() {
                            return None;
                        }
                        Some(parsed.to_string())
                    } else {
                        None
                    }
                });

            if let Some(version) = pack_version {
                return Some(ReleaseAssetInfo {
                    plugin,
                    version,
                    asset_name: asset.name.clone(),
                    download_url: asset.browser_download_url.clone(),
                    size_bytes: asset.size,
                    release_tag: release.tag_name.clone(),
                    sha256: asset.digest.as_deref().and_then(parse_sha256_digest),
                });
            }
        }
    }

    // Standard multi-target `.smod`
    for asset in &release.assets {
        if let Some(ver) = parse_plugin_asset_version(&asset.name, folder, include_prereleases) {
            return Some(ReleaseAssetInfo {
                plugin,
                version: ver,
                asset_name: asset.name.clone(),
                download_url: asset.browser_download_url.clone(),
                size_bytes: asset.size,
                release_tag: release.tag_name.clone(),
                sha256: asset.digest.as_deref().and_then(parse_sha256_digest),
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
            if let Some(found) = find_asset_in_release(rel, plugin, target, include_prereleases) {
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
                    sha256: asset.digest.as_deref().and_then(parse_sha256_digest),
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

    let release_url = if is_safe_github_release_url(&primary.html_url) {
        primary.html_url.trim().to_string()
    } else {
        String::new()
    };

    let updater_release = host_updater_asset_name()
        .and_then(|name| resolve_latest_updater_release(releases, name, include_prereleases));

    Ok(ReleasePlan {
        latest_tag: primary.tag_name.clone(),
        release_name,
        release_url,
        published_at: primary.published_at.clone().unwrap_or_default(),
        release_notes: primary.body.clone().unwrap_or_default(),
        assets,
        updater_release,
        sml_error,
    })
}

pub fn fetch_release_plan(
    target: TargetPlatform,
    include_prereleases: bool,
) -> Result<ReleasePlan, String> {
    let agent = build_http_agent();
    let ff_url = format!("https://api.github.com/repos/{FANTIS_REPO}/releases?per_page=50");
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

    let mut plan = resolve_release_plan_from_releases(
        &releases,
        sml_release.as_ref(),
        sml_error,
        target,
        include_prereleases,
    )?;

    // Backfill any missing per-asset SHA-256 digests from a release's SHA256SUMS.txt asset if present.
    let missing_tags: HashSet<String> = plan
        .assets
        .values()
        .filter(|a| a.sha256.is_none())
        .map(|a| a.release_tag.clone())
        .collect();
    if !missing_tags.is_empty() {
        for tag in missing_tags {
            let matching_rel = releases
                .iter()
                .find(|r| r.tag_name == tag)
                .or_else(|| sml_release.as_ref().filter(|r| r.tag_name == tag));
            if let Some(rel) = matching_rel {
                if let Some(sums_text) = fetch_release_sha256sums(&agent, rel) {
                    apply_sha256sums_to_plan(&mut plan, &tag, &sums_text);
                }
            }
        }
    }

    if let Some(updater) = plan.updater_release.as_mut() {
        if updater.sha256.is_none() {
            if let Some(rel) = releases.iter().find(|r| r.tag_name == updater.tag_name) {
                if let Some(sums_text) = fetch_release_sha256sums(&agent, rel) {
                    apply_sha256sums_to_updater_release(updater, &rel.tag_name, &sums_text);
                }
            }
        }
    }

    Ok(plan)
}

/// Fetches the latest `updater-v*` release for the current host OS/architecture without
/// querying SML releases (used by `--self-update`).
pub fn fetch_latest_updater_release(
    include_prereleases: bool,
) -> Result<Option<UpdaterReleaseInfo>, String> {
    let Some(host_asset) = host_updater_asset_name() else {
        return Ok(None);
    };
    let agent = build_http_agent();
    let ff_url = format!("https://api.github.com/repos/{FANTIS_REPO}/releases?per_page=50");
    let releases: Vec<GhRelease> = agent
        .get(&ff_url)
        .header("Accept", "application/vnd.github+json")
        .call()
        .map_err(|e| format!("Failed to query GitHub releases for {FANTIS_REPO}: {e}"))?
        .into_body()
        .read_json()
        .map_err(|e| format!("Failed to parse GitHub releases JSON: {e}"))?;

    let mut found = resolve_latest_updater_release(&releases, host_asset, include_prereleases);
    if let Some(updater) = found.as_mut() {
        if updater.sha256.is_none() {
            if let Some(rel) = releases.iter().find(|r| r.tag_name == updater.tag_name) {
                if let Some(sums_text) = fetch_release_sha256sums(&agent, rel) {
                    apply_sha256sums_to_updater_release(updater, &rel.tag_name, &sums_text);
                }
            }
        }
    }
    Ok(found)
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
                    digest: None,
                })
                .collect(),
        }
    }

    #[test]
    fn parses_plugin_smod_versions_without_prefix_collisions() {
        assert_eq!(
            parse_plugin_asset_version("FantisFactory-0.9.13.smod", "FantisFactory", false),
            Some("0.9.13".to_string())
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactoryMedia-1.2.7.smod", "FantisFactory", false),
            None
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactory-LinuxServer.zip", "FantisFactory", false),
            None
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactoryMedia-1.2.7.smod", "FantisFactoryMedia", false),
            Some("1.2.7".to_string())
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactoryFauna-1.0.2.smod", "FantisFactoryFauna", false),
            Some("1.0.2".to_string())
        );
        // Strict semver & prerelease/-dev filtering
        assert_eq!(
            parse_plugin_asset_version("FantisFactory-0.9.20-dev.smod", "FantisFactory", false),
            None
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactory-0.9.20-dev.smod", "FantisFactory", true),
            Some("0.9.20-dev".to_string())
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactory-1/../../evil.smod", "FantisFactory", true),
            None
        );
        assert_eq!(
            parse_plugin_asset_version("FantisFactory-0.9.smod", "FantisFactory", true),
            None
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

    #[test]
    fn validates_and_sanitizes_github_release_urls() {
        assert!(is_safe_github_release_url(
            "https://github.com/drakkhis/fantisfactory/releases/tag/v0.9.20"
        ));
        assert!(!is_safe_github_release_url("file:///C:/Windows/calc.exe"));
        assert!(!is_safe_github_release_url("ms-msdt:/id"));
        assert!(!is_safe_github_release_url("http://github.com/drakkhis/fantisfactory"));
        assert!(!is_safe_github_release_url("https://evil.example/releases"));
        assert!(!is_safe_github_release_url("https://github.com/a b"));
        assert!(!is_safe_github_release_url("https://github.com/a\nc"));

        let mut bad_rel = sample_release(
            "v0.9.20",
            vec![("FantisFactory-0.9.20.smod", 868_000_000)],
        );
        bad_rel.html_url = "file:///C:/Windows/System32/calc.exe".to_string();

        let plan = resolve_release_plan_from_releases(
            &[bad_rel],
            None,
            None,
            TargetPlatform::WindowsClient,
            false,
        )
        .unwrap();
        assert!(plan.release_url.is_empty());
    }

    #[test]
    fn companion_server_zip_does_not_inherit_main_release_tag() {
        // v0.9.20 has an orphan FantisFactoryFauna-LinuxServer.zip without a Fauna .smod;
        // it must NOT receive version "0.9.20", instead falling back to v0.9.19 where 1.0.2 lives.
        let r_new = sample_release(
            "v0.9.20",
            vec![
                ("FantisFactory-LinuxServer.zip", 3_600_000),
                ("FantisFactoryFauna-LinuxServer.zip", 784_000),
            ],
        );
        let r_old = sample_release(
            "v0.9.19",
            vec![
                ("FantisFactory-0.9.19.smod", 830_000_000),
                ("FantisFactoryFauna-1.0.2.smod", 66_000_000),
                ("FantisFactoryFauna-LinuxServer.zip", 784_000),
            ],
        );

        let plan = resolve_release_plan_from_releases(
            &[r_new, r_old],
            None,
            None,
            TargetPlatform::LinuxServer,
            false,
        )
        .unwrap();

        // Primary FantisFactory server zip still infers 0.9.20 from main tag
        assert_eq!(plan.assets[&PluginId::FantisFactory].version, "0.9.20");
        assert_eq!(plan.assets[&PluginId::FantisFactory].release_tag, "v0.9.20");
        // Companion Fauna resolves to its true 1.0.2 version from v0.9.19
        assert_eq!(plan.assets[&PluginId::FantisFactoryFauna].version, "1.0.2");
        assert_eq!(plan.assets[&PluginId::FantisFactoryFauna].release_tag, "v0.9.19");
        assert_eq!(
            plan.assets[&PluginId::FantisFactoryFauna].asset_name,
            "FantisFactoryFauna-LinuxServer.zip"
        );
    }

    #[test]
    fn parses_asset_digests_and_backfills_sha256sums() {
        let valid_hex = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
        assert_eq!(
            parse_sha256_digest(&format!("sha256:{}", valid_hex.to_uppercase())),
            Some(valid_hex.to_string())
        );
        assert_eq!(parse_sha256_digest(valid_hex), Some(valid_hex.to_string()));
        assert_eq!(parse_sha256_digest("sha256:deadbeef"), None);
        assert_eq!(parse_sha256_digest("md5:ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"), None);

        let mut rel = sample_release(
            "v0.9.20",
            vec![
                ("FantisFactory-0.9.20.smod", 832_000_000),
                ("FantisFactoryFauna-1.0.2.smod", 66_000_000),
            ],
        );
        rel.assets[0].digest = Some(format!("sha256:{valid_hex}"));

        let mut plan = resolve_release_plan_from_releases(
            &[rel],
            None,
            None,
            TargetPlatform::WindowsClient,
            false,
        )
        .unwrap();

        assert_eq!(
            plan.assets[&PluginId::FantisFactory].sha256.as_deref(),
            Some(valid_hex)
        );
        assert_eq!(plan.assets[&PluginId::FantisFactoryFauna].sha256, None);

        let fauna_hex = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
        let sums = format!(
            "# release checksums\n{fauna_hex}  *dist/FantisFactoryFauna-1.0.2.smod\n"
        );
        apply_sha256sums_to_plan(&mut plan, "v0.9.20", &sums);
        assert_eq!(
            plan.assets[&PluginId::FantisFactoryFauna].sha256.as_deref(),
            Some(fauna_hex)
        );
    }

    #[test]
    fn parses_updater_tag_versions_and_filters_prereleases() {
        assert_eq!(
            parse_updater_tag_version("updater-v0.2.0", false),
            Some(Version::new(0, 2, 0))
        );
        assert_eq!(
            parse_updater_tag_version("UPDATER-0.1.1", false),
            Some(Version::new(0, 1, 1))
        );
        assert_eq!(parse_updater_tag_version("updater-v0.3.0-rc.1", false), None);
        assert_eq!(
            parse_updater_tag_version("updater-v0.3.0-rc.1", true),
            Some(Version::parse("0.3.0-rc.1").unwrap())
        );
        assert_eq!(parse_updater_tag_version("v0.9.20", true), None);
        assert_eq!(parse_updater_tag_version("updater-notsemver", true), None);
    }

    #[test]
    fn is_updater_newer_compares_semver_safely() {
        assert!(is_updater_newer("0.1.1", "0.2.0"));
        assert!(is_updater_newer("0.2.0", "0.10.0"));
        assert!(!is_updater_newer("0.2.0", "0.2.0"));
        assert!(!is_updater_newer("0.2.0", "0.1.9"));
        assert!(!is_updater_newer("0.2.0", "invalid"));
        assert!(!is_updater_newer("invalid", "0.2.0"));
    }

    #[test]
    fn resolves_highest_updater_release_and_backfills_sha256sums() {
        let make_updater = |tag: &str, url_prefix: &str, digest: Option<&str>| GhRelease {
            tag_name: tag.to_string(),
            name: Some(format!("FantisFactory Updater {tag}")),
            html_url: format!("https://github.com/{FANTIS_REPO}/releases/tag/{tag}"),
            published_at: Some("2026-12-30T10:00:00Z".to_string()),
            body: Some("Updater notes".to_string()),
            draft: false,
            prerelease: false,
            assets: vec![
                GhAsset {
                    name: "FantisFactoryUpdater.exe".to_string(),
                    size: 4_600_000,
                    browser_download_url: format!(
                        "{url_prefix}/{tag}/FantisFactoryUpdater.exe"
                    ),
                    digest: digest.map(|s| s.to_string()),
                },
                GhAsset {
                    name: "FantisFactoryUpdater-linux-x86_64".to_string(),
                    size: 8_400_000,
                    browser_download_url: format!(
                        "{url_prefix}/{tag}/FantisFactoryUpdater-linux-x86_64"
                    ),
                    digest: None,
                },
            ],
        };

        let dl_base = format!("https://github.com/{FANTIS_REPO}/releases/download");
        let r_old = make_updater("updater-v0.1.1", &dl_base, None);
        let r_new = make_updater("updater-v0.2.0", &dl_base, None);
        let r_evil = make_updater("updater-v9.9.9", "https://evil.example/dl", None);
        let mut r_pre = make_updater("updater-v0.3.0-beta.1", &dl_base, None);
        r_pre.prerelease = true;

        // Out-of-order list: 0.2.0 must win over 0.1.1; 9.9.9 rejected due to non-GitHub URL;
        // 0.3.0-beta.1 skipped when include_prereleases == false.
        let releases = vec![r_old, r_evil, r_pre, r_new];

        let mut resolved = resolve_latest_updater_release(
            &releases,
            "FantisFactoryUpdater-linux-x86_64",
            false,
        )
        .unwrap();
        assert_eq!(resolved.version, "0.2.0");
        assert_eq!(resolved.tag_name, "updater-v0.2.0");
        assert_eq!(resolved.sha256, None);

        let hex = "a014050d0c95390b9b1bf9a3538fb6cd1a4fd2edc828d948a092ac7eebc67109";
        let sums = format!("{hex}  FantisFactoryUpdater-linux-x86_64\n");
        apply_sha256sums_to_updater_release(&mut resolved, "updater-v0.2.0", &sums);
        assert_eq!(resolved.sha256.as_deref(), Some(hex));

        // When prereleases are enabled, 0.3.0-beta.1 wins.
        let pre_resolved = resolve_latest_updater_release(
            &releases,
            "FantisFactoryUpdater.exe",
            true,
        )
        .unwrap();
        assert_eq!(pre_resolved.version, "0.3.0-beta.1");
        assert_eq!(pre_resolved.asset_name, "FantisFactoryUpdater.exe");
    }
}
