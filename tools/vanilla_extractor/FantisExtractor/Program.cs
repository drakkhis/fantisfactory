using System.Text;
using System.Text.Json;
using System.Text.Json.Serialization;
using CUE4Parse.Compression;
using CUE4Parse.FileProvider;
using CUE4Parse.FileProvider.Objects;
using CUE4Parse.MappingsProvider.Usmap;
using CUE4Parse.UE4.Assets;
using CUE4Parse.UE4.Assets.Exports;
using CUE4Parse.UE4.Assets.Exports.Component.StaticMesh;
using CUE4Parse.UE4.Assets.Exports.Engine;
using CUE4Parse.UE4.Assets.Exports.SkeletalMesh;
using CUE4Parse.UE4.Assets.Exports.StaticMesh;
using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse.UE4.Assets.Exports.Wwise;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Assets.Objects.Properties;
using CUE4Parse.UE4.Localization;
using CUE4Parse.UE4.Objects.Core.i18N;
using CUE4Parse.UE4.Objects.Core.Math;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Objects.Core.Serialization;
using CUE4Parse.UE4.Objects.Engine;
using CUE4Parse.UE4.Objects.UObject;
using CUE4Parse.UE4.Versions;
using CUE4Parse_Conversion;
using CUE4Parse_Conversion.Options;
using CUE4Parse_Conversion.Textures;
using Newtonsoft.Json.Linq;

namespace FantisExtractor;

internal static class Program
{
    private const string DefaultGameRoot = "/mnt/Games/SteamLibrary/steamapps/common/Satisfactory";
    private const string DefaultRepoRoot = "/mnt/Workspace/Antigravity/fantisfactory";

    private static readonly string[] ScanPrefixes =
    [
        "FactoryGame/Content/FactoryGame/Buildable/",
        "FactoryGame/Content/FactoryGame/Equipment/",
        "FactoryGame/Content/FactoryGame/Resource/",
    ];

    private static readonly string[] SkipSubstrings =
    [
        "/UI/",
        "/Audio/",
        "/Sound/",
        "/Sounds/",
        "/VFX/",
        "/Particle",
        "/Particles/",
        "/Material/",
        "/Materials/",
        "/Texture/",
        "/Textures/",
        "/Animation/",
        "/Animations/",
    ];

    private static readonly string[] SkipFilePrefixes =
    [
        "MI_",
        "M_",
        "T_",
        "Icon",
        "Anim_",
        "Montage_",
        "ABP_",
        "BS_",
    ];

    public static async Task<int> Main(string[] args)
    {
        var repoRoot = Environment.GetEnvironmentVariable("FANTIS_REPO_ROOT") ?? DefaultRepoRoot;
        var gameRoot = Environment.GetEnvironmentVariable("SATISFACTORY_GAME_ROOT") ?? DefaultGameRoot;

        var smokeTest = args.Contains("--smoke-test", StringComparer.OrdinalIgnoreCase);
        var extractAll = args.Contains("--extract-all", StringComparer.OrdinalIgnoreCase);
        var withMaterials = args.Contains("--with-materials", StringComparer.OrdinalIgnoreCase);

        string? filter = null;
        string? dumpSpecsOut = null;
        string? dumpNarrativeOut = null;
        string? inspectTex = null;
        string? dumpAssets = null;
        string? exportIconsCatalog = null;
        string? outDir = Path.Combine(repoRoot, "assets", "reference_models", "raw_glbs");

        for (var i = 0; i < args.Length; i++)
        {
            if (args[i].Equals("--filter", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                filter = args[++i];
            else if (args[i].Equals("--dump-specs", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                dumpSpecsOut = args[++i];
            else if (args[i].Equals("--dump-narrative", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                dumpNarrativeOut = args[++i];
            else if (args[i].Equals("--inspect-tex", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                inspectTex = args[++i];
            else if (args[i].Equals("--dump-assets", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                dumpAssets = args[++i];
            else if (args[i].Equals("--export-icons", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                exportIconsCatalog = args[++i];
            else if (args[i].Equals("--out", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                outDir = args[++i];
        }

        if (!smokeTest && !extractAll && filter is null && dumpSpecsOut is null && dumpNarrativeOut is null && inspectTex is null && dumpAssets is null && exportIconsCatalog is null)
        {
            Console.WriteLine("Usage: FantisExtractor [--smoke-test] [--extract-all] [--filter <sub>] [--with-materials] [--out <dir>] [--dump-specs <json_out>] [--dump-narrative <json_out>] [--inspect-tex <sub>]");
            return 1;
        }

        var oodlePath = Path.Combine(repoRoot, "tools", "bin", "liboo2corelinux64.so.9");
        var paksDir = Path.Combine(gameRoot, "FactoryGame", "Content", "Paks");
        var usmapPath = Path.Combine(gameRoot, "CommunityResources", "FactoryGame.usmap");
        var customVersionsPath = Path.Combine(gameRoot, "CommunityResources", "CustomVersions.json");
        var errorsLogPath = Path.Combine(repoRoot, "build", "extract_errors.log");
        Directory.CreateDirectory(Path.GetDirectoryName(errorsLogPath)!);
        File.WriteAllText(errorsLogPath, string.Empty);

        Console.WriteLine($"Initializing Oodle from: {oodlePath}");
        OodleHelper.Initialize(oodlePath);

        var customVersions = LoadCustomVersions(customVersionsPath);
        Console.WriteLine($"Loaded {customVersions.Versions.Length} custom version entries.");

        var versionContainer = new VersionContainer(EGame.GAME_UE5_6, customVersions: customVersions);
        using var provider = new DefaultFileProvider(paksDir, SearchOption.AllDirectories, versionContainer, StringComparer.OrdinalIgnoreCase);
        provider.MappingsContainer = new SatisfactoryUsmapMappingsProvider(usmapPath);
        provider.Initialize();
        provider.Mount();
        provider.LoadVirtualPaths();

        Console.WriteLine($"Mounted provider with {provider.Files.Count} virtual files.");

        int locEntriesLoaded = 0;
        var locFallback = new Dictionary<string, Dictionary<string, string>>(StringComparer.OrdinalIgnoreCase);
        if (dumpNarrativeOut is not null)
        {
            var locFiles = provider.Files.Values
                .Where(f => f.Path.EndsWith(".locres", StringComparison.OrdinalIgnoreCase)
                         || f.Path.EndsWith(".locmeta", StringComparison.OrdinalIgnoreCase))
                .OrderBy(f => f.Path, StringComparer.OrdinalIgnoreCase)
                .ToList();
            Console.WriteLine($"Found {locFiles.Count} .locres/.locmeta file(s) in mounted containers.");
            foreach (var lf in locFiles.Where(f => f.Path.EndsWith(".locmeta", StringComparison.OrdinalIgnoreCase)))
            {
                if (lf.TryCreateReader(out var metaAr))
                {
                    using (metaAr)
                    {
                        var meta = new FTextLocalizationMetaDataResource(metaAr);
                        Console.WriteLine($"  LocMeta {lf.Path}: Native={meta.NativeCulture}, Cultures=[{string.Join(", ", meta.CompiledCultures ?? [])}]");
                    }
                }
            }

            try
            {
                provider.LoadLocalization(ELanguage.English);
            }
            catch (Exception ex)
            {
                Console.WriteLine($"Info: provider.LoadLocalization(English) skipped: {ex.Message}");
            }

            locEntriesLoaded = provider.Internationalization.Values.Sum(d => d.Count);
            if (locEntriesLoaded == 0)
            {
                foreach (var culture in new[] { "en-US", "en", "en-GB" })
                {
                    if (provider.TryChangeCulture(culture))
                    {
                        locEntriesLoaded = provider.Internationalization.Values.Sum(d => d.Count);
                        if (locEntriesLoaded > 0) break;
                    }
                }
            }

            // Direct .locres fallback for English when Internationalization.AvailableCultures wasn't populated
            foreach (var lf in locFiles.Where(f =>
                f.Path.EndsWith(".locres", StringComparison.OrdinalIgnoreCase)
                && (f.Path.Contains("/en/", StringComparison.OrdinalIgnoreCase)
                    || f.Path.Contains("/en-US/", StringComparison.OrdinalIgnoreCase))))
            {
                if (!lf.TryCreateReader(out var locAr)) continue;
                using (locAr)
                {
                    var res = new FTextLocalizationResource(locAr);
                    foreach (var (nsKey, entries) in res.Entries)
                    {
                        if (!locFallback.TryGetValue(nsKey.Str, out var dict))
                        {
                            dict = new Dictionary<string, string>(StringComparer.Ordinal);
                            locFallback[nsKey.Str] = dict;
                        }
                        foreach (var (strKey, entry) in entries)
                        {
                            dict[strKey.Str] = entry.LocalizedString;
                        }
                    }
                }
            }

            var fallbackCount = locFallback.Values.Sum(d => d.Count);
            locEntriesLoaded = Math.Max(locEntriesLoaded, fallbackCount);
            Console.WriteLine($"Loaded {locEntriesLoaded} English localization entries ({locFallback.Count} fallback namespaces).");
        }

        if (smokeTest)
        {
            await RunMeshExtraction(
                provider,
                outDir,
                errorsLogPath,
                withMaterials,
                f =>
                {
                    var p = f.Path;
                    if (!p.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase)) return false;
                    return (p.Contains("/SmelterMk1/", StringComparison.OrdinalIgnoreCase) && p.Contains("SmelterMk1", StringComparison.OrdinalIgnoreCase))
                        || (p.Contains("/ConstructorMk1/", StringComparison.OrdinalIgnoreCase) && p.Contains("ConstructorMk1", StringComparison.OrdinalIgnoreCase))
                        || (p.Contains("/Chainsaw/", StringComparison.OrdinalIgnoreCase) && p.Contains("Chainsaw", StringComparison.OrdinalIgnoreCase));
                },
                maxMeshes: 6);
        }
        else if (extractAll || filter is not null)
        {
            await RunMeshExtraction(
                provider,
                outDir,
                errorsLogPath,
                withMaterials,
                f => ShouldScanForMesh(f.Path, filter),
                maxMeshes: null);
        }

        if (dumpSpecsOut is not null)
        {
            DumpBuildableSpecs(provider, dumpSpecsOut, errorsLogPath);
        }

        if (dumpNarrativeOut is not null)
        {
            DumpNarrativeCatalog(provider, dumpNarrativeOut, locEntriesLoaded, locFallback, errorsLogPath);
        }

        if (inspectTex is not null)
        {
            InspectTextureChannels(provider, inspectTex);
        }

        if (dumpAssets is not null)
        {
            DumpAssetsGeneric(provider, dumpAssets, outDir);
        }

        if (exportIconsCatalog is not null)
        {
            ExportIconsFromCatalog(provider, exportIconsCatalog, outDir);
        }

        return 0;
    }

    /// <summary>Lists every package whose path contains <paramref name="sub"/> and dumps all exports as JSON (read-only research aid).</summary>
    private static void DumpAssetsGeneric(DefaultFileProvider provider, string sub, string outDir)
    {
        Directory.CreateDirectory(outDir);
        var files = provider.Files.Values
            .Where(f => (f.Path.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase)
                      || f.Path.EndsWith(".umap", StringComparison.OrdinalIgnoreCase))
                     && f.Path.Contains(sub, StringComparison.OrdinalIgnoreCase))
            .OrderBy(f => f.Path, StringComparer.OrdinalIgnoreCase).ToList();
        Console.WriteLine($"dump-assets: {files.Count} package(s) match '{sub}'");
        foreach (var f in files)
        {
            Console.WriteLine("  " + f.Path);
            try
            {
                if (!provider.TryLoadPackage(f, out var pkg)) { Console.WriteLine("    ! load failed"); continue; }
                var objs = pkg.GetExports().ToList();
                var json = Newtonsoft.Json.JsonConvert.SerializeObject(objs, Newtonsoft.Json.Formatting.Indented);
                File.WriteAllText(Path.Combine(outDir, f.Path.Replace("/", "__") + ".json"), json);
            }
            catch (Exception ex) { Console.WriteLine("    ! " + ex.Message); }
        }
    }

    private static FCustomVersionContainer LoadCustomVersions(string path)
    {
        if (!File.Exists(path))
            return new FCustomVersionContainer();

        var bytes = File.ReadAllBytes(path);
        string jsonText;
        if (bytes.Length >= 2 && bytes[0] == 0xFF && bytes[1] == 0xFE)
            jsonText = Encoding.Unicode.GetString(bytes, 2, bytes.Length - 2);
        else if (bytes.Length >= 2 && bytes[0] == 0xFE && bytes[1] == 0xFF)
            jsonText = Encoding.BigEndianUnicode.GetString(bytes, 2, bytes.Length - 2);
        else if (bytes.Length >= 2 && bytes[1] == 0x00)
            jsonText = Encoding.Unicode.GetString(bytes);
        else
            jsonText = Encoding.UTF8.GetString(bytes);

        var arr = JArray.Parse(jsonText);
        var list = new List<FCustomVersion>(arr.Count);
        foreach (var item in arr)
        {
            var key = item["Key"]?.Value<string>();
            var ver = item["Version"]?.Value<int>() ?? 0;
            if (string.IsNullOrWhiteSpace(key)) continue;
            list.Add(new FCustomVersion(new FGuid(key.Replace("-", "")), ver));
        }
        return new FCustomVersionContainer(list);
    }

    private static bool ShouldScanForMesh(string path, string? filter)
    {
        if (!path.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase))
            return false;

        if (filter is not null)
            return path.Contains(filter, StringComparison.OrdinalIgnoreCase);

        var inPrefix = false;
        foreach (var prefix in ScanPrefixes)
        {
            if (path.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
            {
                inPrefix = true;
                break;
            }
        }
        if (!inPrefix) return false;

        foreach (var skip in SkipSubstrings)
        {
            if (path.Contains(skip, StringComparison.OrdinalIgnoreCase))
                return false;
        }

        var fileName = Path.GetFileName(path);
        foreach (var pfx in SkipFilePrefixes)
        {
            if (fileName.StartsWith(pfx, StringComparison.OrdinalIgnoreCase))
                return false;
        }

        return true;
    }

    private static async Task RunMeshExtraction(
        DefaultFileProvider provider,
        string outDir,
        string errorsLogPath,
        bool withMaterials,
        Func<GameFile, bool> predicate,
        int? maxMeshes)
    {
        Directory.CreateDirectory(outDir);
        var candidates = provider.Files.Values
            .Where(predicate)
            .OrderBy(f => f.Path, StringComparer.OrdinalIgnoreCase)
            .ToList();

        Console.WriteLine($"Scanning {candidates.Count} candidate packages for StaticMesh/SkeletalMesh exports...");

        var errorLines = new List<string>();
        var meshes = new List<(string PackagePath, UObject Export)>();

        for (var i = 0; i < candidates.Count; i++)
        {
            var gf = candidates[i];
            if ((i + 1) % 500 == 0)
                Console.WriteLine($"  Scanned {i + 1}/{candidates.Count} packages, found {meshes.Count} meshes...");

            try
            {
                if (!provider.TryLoadPackage(gf, out var pkg))
                    continue;

                foreach (var exp in pkg.GetExports())
                {
                    if (exp is UStaticMesh || exp is USkeletalMesh)
                    {
                        meshes.Add((gf.Path, exp));
                        if (maxMeshes.HasValue && meshes.Count >= maxMeshes.Value)
                            break;
                    }
                }
            }
            catch (Exception ex)
            {
                errorLines.Add($"[SCAN] {gf.Path}: {ex.GetType().Name}: {ex.Message}");
            }

            if (maxMeshes.HasValue && meshes.Count >= maxMeshes.Value)
                break;
        }

        Console.WriteLine($"Discovered {meshes.Count} mesh asset(s). Exporting GLB in chunks of 150...");

        var options = new ExportOptions(
            meshFormat: EMeshFormat.Gltf2,
            naniteMeshFormat: ENaniteMeshFormat.NaniteLast,
            meshQuality: EMeshQuality.Highest,
            exportMaterials: withMaterials,
            socketFormat: ESocketFormat.Bone);

        var okCount = 0;
        var failCount = 0;
        const int chunkSize = 150;

        for (var offset = 0; offset < meshes.Count; offset += chunkSize)
        {
            var chunk = meshes.Skip(offset).Take(chunkSize).ToList();
            var session = new ExportSession
            {
                MaxDegreeOfParallelism = Math.Min(8, Environment.ProcessorCount),
            };

            foreach (var (pkgPath, exp) in chunk)
            {
                try
                {
                    session.Add(exp);
                }
                catch (Exception ex)
                {
                    failCount++;
                    errorLines.Add($"[QUEUE] {pkgPath} ({exp.Name}): {ex.Message}");
                }
            }

            var results = await session.RunAsync(outDir, options);
            foreach (var res in results)
            {
                if (res.Success)
                    okCount++;
                else
                {
                    failCount++;
                    errorLines.Add($"[EXPORT] {res.ObjectPath}: {res.Error?.GetType().Name}: {res.Error?.Message}");
                }
            }

            Console.WriteLine($"  Exported chunk {Math.Min(offset + chunkSize, meshes.Count)}/{meshes.Count} (ok={okCount}, failed={failCount})");
        }

        if (errorLines.Count > 0)
            await File.AppendAllLinesAsync(errorsLogPath, errorLines);

        Console.WriteLine($"Extraction complete: {okCount} succeeded, {failCount} failed. Output dir: {outDir}");
    }

    private sealed class BuildableSpec
    {
        public string BlueprintClass { get; set; } = "";
        public string PackagePath { get; set; } = "";
        public List<string> Meshes { get; set; } = [];
        public List<ConnectorSpec> ConveyorConnections { get; set; } = [];
        public List<ConnectorSpec> PipeConnections { get; set; } = [];
        public List<ConnectorSpec> PowerConnections { get; set; } = [];
        public List<ClearanceBoxSpec> Clearances { get; set; } = [];
    }

    private sealed class ConnectorSpec
    {
        public string Name { get; set; } = "";
        public string Type { get; set; } = "";
        public string DirectionOrKind { get; set; } = "";
        public float[] RelativeLocationCm { get; set; } = [0, 0, 0];
        public float[] RelativeRotationDeg { get; set; } = [0, 0, 0];
    }

    private sealed class ClearanceBoxSpec
    {
        public string Type { get; set; } = "";
        public float[] BoxMinCm { get; set; } = [0, 0, 0];
        public float[] BoxMaxCm { get; set; } = [0, 0, 0];
    }

    private static void DumpBuildableSpecs(DefaultFileProvider provider, string jsonOut, string errorsLogPath)
    {
        var bpFiles = provider.Files.Values
            .Where(f =>
            {
                var p = f.Path;
                if (!p.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase))
                    return false;
                if (!p.StartsWith("FactoryGame/Content/FactoryGame/Buildable/", StringComparison.OrdinalIgnoreCase))
                    return false;
                var fileName = Path.GetFileName(p);
                if (fileName.StartsWith("Build_", StringComparison.OrdinalIgnoreCase))
                    return true;
                return p.StartsWith("FactoryGame/Content/FactoryGame/Buildable/Vehicle/", StringComparison.OrdinalIgnoreCase)
                    && fileName.StartsWith("BP_", StringComparison.OrdinalIgnoreCase);
            })
            .OrderBy(f => f.Path, StringComparer.OrdinalIgnoreCase)
            .ToList();

        Console.WriteLine($"Dumping Blueprint specs for {bpFiles.Count} Build_*/Vehicle BP_* assets...");
        var specs = new List<BuildableSpec>();
        var errors = new List<string>();

        foreach (var gf in bpFiles)
        {
            try
            {
                if (!provider.TryLoadPackage(gf, out var pkg))
                    continue;

                var bpClass = pkg.GetExports().OfType<UBlueprintGeneratedClass>().FirstOrDefault();
                if (bpClass is null)
                    continue;

                var spec = ExtractBlueprintSpec(bpClass, gf.Path);
                specs.Add(spec);
            }
            catch (Exception ex)
            {
                errors.Add($"[SPEC] {gf.Path}: {ex}");
            }
        }

        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(jsonOut))!);
        var json = JsonSerializer.Serialize(
            new { count = specs.Count, buildables = specs },
            new JsonSerializerOptions { WriteIndented = true, DefaultIgnoreCondition = JsonIgnoreCondition.Never });
        File.WriteAllText(jsonOut, json);

        if (errors.Count > 0)
            File.AppendAllLines(errorsLogPath, errors);

        Console.WriteLine($"Wrote {specs.Count} buildable specs -> {jsonOut} ({errors.Count} spec warnings/errors)");
    }

    private static List<USCS_Node> GetScsNodesSafe(USimpleConstructionScript scs)
    {
        var result = new List<USCS_Node>();
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        void VisitNode(USCS_Node? node)
        {
            if (node is null) return;
            var key = node.GetPathName();
            if (!seen.Add(key)) return;
            result.Add(node);
            if (node.ChildNodes is { Length: > 0 } children)
            {
                foreach (var childIdx in children)
                {
                    if (childIdx is { IsNull: false } && childIdx.TryLoad<USCS_Node>(out var child))
                        VisitNode(child);
                }
            }
        }

        if (scs.AllNodes is { Length: > 0 } allNodes)
        {
            foreach (var idx in allNodes)
            {
                if (idx is { IsNull: false } && idx.TryLoad<USCS_Node>(out var node))
                    VisitNode(node);
            }
        }

        if (scs.RootNodes is { Length: > 0 } rootNodes)
        {
            foreach (var idx in rootNodes)
            {
                if (idx is { IsNull: false } && idx.TryLoad<USCS_Node>(out var node))
                    VisitNode(node);
            }
        }

        return result;
    }

    private static BuildableSpec ExtractBlueprintSpec(UBlueprintGeneratedClass blueprint, string packagePath)
    {
        var spec = new BuildableSpec
        {
            BlueprintClass = blueprint.Name ?? "",
            PackagePath = packagePath,
        };

        var chain = new List<UBlueprintGeneratedClass>();
        var seenBp = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var current = blueprint;
        while (current != null && seenBp.Add(current.GetPathName()))
        {
            chain.Add(current);
            current = current.SuperStruct is { IsNull: false } super && super.TryLoad<UBlueprintGeneratedClass>(out var parent)
                ? parent
                : null;
        }

        // Collect InheritableComponentHandler overrides from derived -> base
        var overridesByGuid = new Dictionary<FGuid, FPackageIndex>();
        var overridesByKey = new Dictionary<(string Owner, string Var), FPackageIndex>();
        for (var i = chain.Count - 1; i >= 0; i--)
        {
            if (chain[i].InheritableComponentHandler is not { IsNull: false } ichIdx
                || !ichIdx.TryLoad<UInheritableComponentHandler>(out var ich))
            {
                continue;
            }
            foreach (var rec in ich.GetRecords() ?? [])
            {
                if (rec.ComponentTemplate is not { IsNull: false } tpl) continue;
                if (rec.ComponentKey.AssociatedGuid.IsValid())
                    overridesByGuid[rec.ComponentKey.AssociatedGuid] = tpl;
                var ownerName = rec.ComponentKey.OwnerClass?.Name;
                if (!string.IsNullOrEmpty(ownerName) && rec.ComponentKey.SCSVariableName is { IsNone: false } v && !string.IsNullOrEmpty(v.Text))
                    overridesByKey[(ownerName, v.Text)] = tpl;
            }
        }

        var seenMeshes = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var seenComponents = new HashSet<string>(StringComparer.OrdinalIgnoreCase);

        void TryAddMeshIndex(FPackageIndex? idx)
        {
            if (idx is not { IsNull: false }) return;
            var meshPath = idx.ResolvedObject?.GetPathName();
            if (!string.IsNullOrEmpty(meshPath) && seenMeshes.Add(meshPath))
                spec.Meshes.Add(meshPath);
        }

        void InspectComponent(UObject comp, string compName)
        {
            if (string.IsNullOrEmpty(compName))
                compName = comp.Name ?? comp.GetPathName();
            if (!seenComponents.Add(compName)) return;
            var exportType = comp.ExportType ?? "";

            if (comp is UStaticMeshComponent smc)
            {
                TryAddMeshIndex(smc.GetStaticMesh());
            }

            // Generic property lookup handles FGColoredInstanceMeshProxy, SkeletalMesh, spline/beam meshes, etc.
            TryAddMeshIndex(comp.GetOrDefault<FPackageIndex?>("StaticMesh"));
            TryAddMeshIndex(comp.GetOrDefault<FPackageIndex?>("SkeletalMesh") ?? comp.GetOrDefault<FPackageIndex?>("SkinnedAsset"));
            TryAddMeshIndex(comp.GetOrDefault<FPackageIndex?>("mMesh") ?? comp.GetOrDefault<FPackageIndex?>("mDefaultMesh"));
            TryAddMeshIndex(comp.GetOrDefault<FPackageIndex?>("mSplineMesh"));

            if (exportType.Contains("FGFactoryConnection", StringComparison.OrdinalIgnoreCase))
            {
                spec.ConveyorConnections.Add(BuildConnector(comp, compName, exportType, "mDirection"));
            }
            else if (exportType.Contains("FGPipeConnection", StringComparison.OrdinalIgnoreCase))
            {
                spec.PipeConnections.Add(BuildConnector(comp, compName, exportType, "mPipeConnectionType"));
            }
            else if (exportType.Contains("FGPowerConnection", StringComparison.OrdinalIgnoreCase))
            {
                spec.PowerConnections.Add(BuildConnector(comp, compName, exportType, null));
            }
        }

        // 1. Inspect native CDO subobjects & direct CDO mesh properties
        foreach (var bp in chain)
        {
            var cdoPtr = bp.ClassDefaultObject;
            if (cdoPtr is not { IsNull: false }) continue;

            if (cdoPtr.TryLoad(out var cdoObj) && cdoObj != null)
            {
                foreach (var propName in new[] { "mMesh", "mDefaultMesh", "mMesh1", "StaticMesh", "mSplineMesh", "mBeamMesh" })
                {
                    TryAddMeshIndex(cdoObj.GetOrDefault<FPackageIndex?>(propName));
                }

                if (bp == blueprint)
                {
                    TryReadClearances(cdoObj, spec.Clearances);
                }
            }

            if (cdoPtr.ResolvedObject is not { ExportIndex: >= 0 } cdoRes) continue;
            var pkg = cdoRes.Package;
            for (var idx = 0; idx < pkg.ExportMapLength; idx++)
            {
                var ptr = new FPackageIndex(pkg, idx + 1);
                var resolved = pkg.ResolvePackageIndex(ptr);
                if (resolved?.Outer is not { } outer || outer.ExportIndex != cdoRes.ExportIndex || !ReferenceEquals(outer.Package, pkg))
                    continue;
                if (ptr.TryLoad(out var obj) && obj != null)
                    InspectComponent(obj, resolved.Name.Text ?? obj.Name ?? obj.GetPathName());
            }
        }

        // 2. Inspect SimpleConstructionScript nodes across inheritance chain
        for (var i = chain.Count - 1; i >= 0; i--)
        {
            var owner = chain[i];
            if (owner.SimpleConstructionScript is not { IsNull: false } scsIdx
                || !scsIdx.TryLoad<USimpleConstructionScript>(out var scs))
            {
                continue;
            }
            foreach (var node in GetScsNodesSafe(scs))
            {
                var varName = node.InternalVariableName.Text ?? "";
                FPackageIndex? tpl = null;
                if (node.VariableGuid.IsValid() && overridesByGuid.TryGetValue(node.VariableGuid, out var byGuid))
                    tpl = byGuid;
                else if (!string.IsNullOrEmpty(varName) && overridesByKey.TryGetValue((owner.Name ?? "", varName), out var byKey))
                    tpl = byKey;
                else
                    tpl = node.ComponentTemplate;

                if (tpl is { IsNull: false } && tpl.TryLoad(out var compObj) && compObj != null)
                    InspectComponent(compObj, string.IsNullOrEmpty(varName) ? (compObj.Name ?? compObj.GetPathName()) : varName);
            }
        }

        return spec;
    }

    private static ConnectorSpec BuildConnector(UObject comp, string name, string exportType, string? dirPropName)
    {
        var loc = comp.GetOrDefault<FVector>("RelativeLocation");
        var rot = comp.GetOrDefault<FRotator>("RelativeRotation");
        var dir = dirPropName is not null ? ReadPropertyString(comp, dirPropName) : "";
        return new ConnectorSpec
        {
            Name = name,
            Type = exportType,
            DirectionOrKind = dir,
            RelativeLocationCm = [loc.X, loc.Y, loc.Z],
            RelativeRotationDeg = [rot.Pitch, rot.Yaw, rot.Roll],
        };
    }

    private static string ReadPropertyString(UObject obj, string propName)
    {
        var prop = obj.Properties?.FirstOrDefault(p => p.Name.Text != null && p.Name.Text.Equals(propName, StringComparison.OrdinalIgnoreCase));
        return prop?.Tag?.GenericValue?.ToString() ?? "";
    }

    private static void TryReadClearances(UObject cdo, List<ClearanceBoxSpec> clearances)
    {
        var prop = cdo.Properties?.FirstOrDefault(p => p.Name.Text != null && p.Name.Text.Equals("mClearanceData", StringComparison.OrdinalIgnoreCase));
        if (prop?.Tag?.GenericValue is null) return;

        try
        {
            var json = Newtonsoft.Json.JsonConvert.SerializeObject(prop.Tag.GenericValue);
            var arr = JArray.Parse(json);
            foreach (var entry in arr)
            {
                var typeStr = entry["Type"]?.ToString() ?? "";
                var box = entry["ClearanceBox"];
                if (box is null) continue;
                var min = box["Min"];
                var max = box["Max"];
                if (min is null || max is null) continue;
                clearances.Add(new ClearanceBoxSpec
                {
                    Type = typeStr,
                    BoxMinCm = [min["X"]?.Value<float>() ?? 0, min["Y"]?.Value<float>() ?? 0, min["Z"]?.Value<float>() ?? 0],
                    BoxMaxCm = [max["X"]?.Value<float>() ?? 0, max["Y"]?.Value<float>() ?? 0, max["Z"]?.Value<float>() ?? 0],
                });
            }
        }
        catch
        {
            // Ignore optional clearance parse edge cases
        }
    }

    private static void InspectTextureChannels(DefaultFileProvider provider, string filter)
    {
        var texFiles = provider.Files.Values
            .Where(f => f.Path.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase)
                && f.Path.Contains(filter, StringComparison.OrdinalIgnoreCase))
            .OrderBy(f => f.Path, StringComparer.OrdinalIgnoreCase)
            .ToList();

        var options = new ExportOptions();
        foreach (var gf in texFiles)
        {
            if (!provider.TryLoadPackage(gf, out var pkg))
                continue;

            foreach (var tex in pkg.GetExports().OfType<UTexture>())
            {
                try
                {
                    var decoded = tex.Decode(options);
                    if (decoded is null || decoded.Data.Length == 0)
                        continue;

                    var w = decoded.Width;
                    var h = decoded.Height;
                    var fmt = decoded.PixelFormat;
                    var bpp = decoded.Data.Length / Math.Max(1, w * h);
                    Console.WriteLine($"TEX {gf.Path} -> {w}x{h} fmt={fmt} bpp={bpp}");
                    if (bpp != 4) continue;

                    var isBgra = fmt.ToString().Contains("B8G8R8A8", StringComparison.OrdinalIgnoreCase);
                    int[] idx = isBgra ? [2, 1, 0, 3] : [0, 1, 2, 3];
                    string[] names = ["R", "G", "B", "A"];
                    for (var half = 0; half < 2; half++)
                    {
                        var min = new int[] { 255, 255, 255, 255 };
                        var max = new int[4];
                        var sum = new long[4];
                        long cnt = 0;
                        var xStart = half == 0 ? 0 : w / 2;
                        var xEnd = half == 0 ? w / 2 : w;
                        for (var y = 0; y < h; y++)
                        {
                            for (var x = xStart; x < xEnd; x++)
                            {
                                var p = (y * w + x) * 4;
                                cnt++;
                                for (var c = 0; c < 4; c++)
                                {
                                    var v = decoded.Data[p + idx[c]];
                                    if (v < min[c]) min[c] = v;
                                    if (v > max[c]) max[c] = v;
                                    sum[c] += v;
                                }
                            }
                        }
                        var side = half == 0 ? "LEFT(rails)" : "RIGHT(belt)";
                        Console.Write($"  {side,-11}: ");
                        for (var c = 0; c < 4; c++)
                            Console.Write($"{names[c]}=[{min[c]}..{sum[c] / Math.Max(1, cnt)}..{max[c]}] ");
                        Console.WriteLine();
                    }
                }
                catch (Exception ex)
                {
                    Console.WriteLine($"TEX_ERR {gf.Path}: {ex.Message}");
                }
            }
        }
    }

    private sealed class IconCatalogRoot
    {
        [JsonPropertyName("items")]
        public List<IconCatalogEntry> Items { get; set; } = [];
    }

    private sealed class IconCatalogEntry
    {
        [JsonPropertyName("assetId")]
        public string AssetId { get; set; } = "";
        [JsonPropertyName("descriptorPackagePath")]
        public string DescriptorPackagePath { get; set; } = "";
        [JsonPropertyName("vanillaIconPath")]
        public string VanillaIconPath { get; set; } = "";
        [JsonPropertyName("status")]
        public string Status { get; set; } = "";
    }

    private static string ToGameFilePath(string uePath)
    {
        var s = uePath.Trim();
        if (s.StartsWith("Texture2D ", StringComparison.OrdinalIgnoreCase))
            s = s.Substring("Texture2D ".Length).Trim();
        var lastSlash = s.LastIndexOf('/');
        var lastDot = s.LastIndexOf('.');
        if (lastDot > lastSlash && lastDot > 0)
            s = s.Substring(0, lastDot);
        if (s.StartsWith("/Game/", StringComparison.OrdinalIgnoreCase))
            s = "FactoryGame/Content/" + s.Substring("/Game/".Length);
        else if (s.StartsWith("/", StringComparison.Ordinal))
            s = "FactoryGame/Content/" + s.Substring(1);
        if (!s.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase))
            s += ".uasset";
        return s;
    }

    private static UTexture? ResolveTextureFromObjPath(DefaultFileProvider provider, string? uePath)
    {
        if (string.IsNullOrWhiteSpace(uePath))
            return null;
        var filePath = ToGameFilePath(uePath);
        if (!provider.Files.TryGetValue(filePath, out var gf))
            return null;
        if (!provider.TryLoadPackage(gf, out var pkg))
            return null;
        return pkg.GetExports().OfType<UTexture>().FirstOrDefault();
    }

    private static UTexture? FindTextureInCdoProps(DefaultFileProvider provider, UObject obj)
    {
        foreach (var propName in new[] { "mPersistentBigIcon", "mSmallIcon", "mIcon", "mPreviewIcon", "mTexture" })
        {
            var idx = obj.GetOrDefault<FPackageIndex?>(propName);
            if (idx is { IsNull: false })
            {
                if (idx.TryLoad<UTexture>(out var directTex))
                    return directTex;
                var resolved = idx.ResolvedObject?.GetPathName();
                var fromPath = ResolveTextureFromObjPath(provider, resolved);
                if (fromPath is not null)
                    return fromPath;
            }
        }
        foreach (var prop in obj.Properties)
        {
            if (prop.Tag is ObjectProperty op && op.Value is { IsNull: false } opIdx)
            {
                if (opIdx.TryLoad<UTexture>(out var t))
                    return t;
            }
            else if (prop.Tag is StructProperty sp && sp.Value?.StructType is FStructFallback sf)
            {
                var resIdx = sf.GetOrDefault<FPackageIndex?>("ResourceObject");
                if (resIdx is { IsNull: false } && resIdx.TryLoad<UTexture>(out var brushTex))
                    return brushTex;
            }
        }
        return null;
    }

    private static void ExportIconsFromCatalog(DefaultFileProvider provider, string catalogPath, string outDir)
    {
        Directory.CreateDirectory(outDir);
        var catalog = JsonSerializer.Deserialize<IconCatalogRoot>(File.ReadAllText(catalogPath))
            ?? throw new InvalidOperationException($"Failed to parse {catalogPath}");

        var options = new ExportOptions();
        var exported = new List<object>();
        var missing = new List<string>();

        foreach (var item in catalog.Items)
        {
            if (string.Equals(item.Status, "New Addition", StringComparison.OrdinalIgnoreCase))
                continue;

            UTexture? tex = ResolveTextureFromObjPath(provider, item.VanillaIconPath);

            if (tex is null && !string.IsNullOrWhiteSpace(item.DescriptorPackagePath))
            {
                var descFile = ToGameFilePath(item.DescriptorPackagePath);
                if (provider.Files.TryGetValue(descFile, out var gf) && provider.TryLoadPackage(gf, out var pkg))
                {
                    var exports = pkg.GetExports().ToList();
                    var cdo = exports.FirstOrDefault(e => e.Name.StartsWith("Default__", StringComparison.OrdinalIgnoreCase));
                    if (cdo is not null)
                        tex = FindTextureInCdoProps(provider, cdo);
                    if (tex is null)
                    {
                        foreach (var bp in exports.OfType<UBlueprintGeneratedClass>())
                        {
                            if (bp.ClassDefaultObject is { IsNull: false } cdoPtr && cdoPtr.TryLoad(out var bpCdo))
                            {
                                tex = FindTextureInCdoProps(provider, bpCdo);
                                if (tex is not null) break;
                            }
                        }
                    }
                    if (tex is null)
                        tex = exports.OfType<UTexture>().FirstOrDefault();
                }
            }

            if (tex is null)
            {
                missing.Add(item.AssetId);
                continue;
            }

            try
            {
                var decoded = tex.Decode(options);
                if (decoded is null || decoded.Data.Length == 0 || decoded.Width <= 0 || decoded.Height <= 0)
                {
                    missing.Add(item.AssetId);
                    continue;
                }
                var rawName = $"{item.AssetId}.raw";
                File.WriteAllBytes(Path.Combine(outDir, rawName), decoded.Data);
                var bpp = decoded.Data.Length / Math.Max(1, decoded.Width * decoded.Height);
                exported.Add(new
                {
                    assetId = item.AssetId,
                    width = decoded.Width,
                    height = decoded.Height,
                    pixelFormat = decoded.PixelFormat.ToString(),
                    bpp,
                    rawFile = rawName,
                });
            }
            catch (Exception ex)
            {
                Console.WriteLine($"[WARN] {item.AssetId}: decode failed ({ex.Message})");
                missing.Add(item.AssetId);
            }
        }

        var manifestObj = new { count = exported.Count, missingCount = missing.Count, missing, icons = exported };
        File.WriteAllText(
            Path.Combine(outDir, "manifest.json"),
            JsonSerializer.Serialize(manifestObj, new JsonSerializerOptions { WriteIndented = true }));
        Console.WriteLine($"Exported {exported.Count} vanilla icon raw dump(s), {missing.Count} missing.");
        if (missing.Count > 0)
            Console.WriteLine("Missing sample: " + string.Join(", ", missing.Take(20)));
    }

    private sealed class NarrativeSenderInfo
    {
        public string AssetName { get; set; } = "";
        public string PackagePath { get; set; } = "";
        public string UeClassPath { get; set; } = "";
        public string SenderName { get; set; } = "";
        public string SenderNameNamespace { get; set; } = "";
        public string SenderNameKey { get; set; } = "";
        public string ImportTag { get; set; } = "";
        public string MessageJingle { get; set; } = "";
        public string PresentationMusic { get; set; } = "";
        public string LogoMaterial { get; set; } = "";
    }

    private sealed class NarrativeSubtitleSegment
    {
        public int Index { get; set; }
        public string Subtitle { get; set; } = "";
        public string Namespace { get; set; } = "";
        public string Key { get; set; } = "";
        public string SenderClass { get; set; } = "";
        public float TimeStamp { get; set; }
        public string PresentationSlide { get; set; } = "";
    }

    private sealed class NarrativeMediaEntry
    {
        public uint MediaId { get; set; }
        public string DebugName { get; set; } = "";
        public string MediaPathName { get; set; } = "";
        public bool Streaming { get; set; }
        public string PackagedFilePath { get; set; } = "";
    }

    private sealed class NarrativeSoundBankEntry
    {
        public uint SoundBankId { get; set; }
        public string DebugName { get; set; } = "";
        public string SoundBankPathName { get; set; } = "";
        public string PackagedFilePath { get; set; } = "";
    }

    private sealed class NarrativeAudioEventInfo
    {
        public string ObjectPath { get; set; } = "";
        public string PackagePath { get; set; } = "";
        public bool Loaded { get; set; }
        public uint? EventId { get; set; }
        public string DebugName { get; set; } = "";
        public float? MinimumDuration { get; set; }
        public float? MaximumDuration { get; set; }
        public bool? IsInfinite { get; set; }
        public float? MaxAttenuationRadius { get; set; }
        public Dictionary<string, List<NarrativeMediaEntry>> MediaByLanguage { get; set; } = new(StringComparer.OrdinalIgnoreCase);
        public Dictionary<string, List<NarrativeSoundBankEntry>> SoundBanksByLanguage { get; set; } = new(StringComparer.OrdinalIgnoreCase);
        public string? Error { get; set; }
    }

    private sealed class NarrativeMessageEntry
    {
        public string AssetName { get; set; } = "";
        public string ExportType { get; set; } = "";
        public string PackagePath { get; set; } = "";
        public string UeObjectPath { get; set; } = "";
        public string Category { get; set; } = "";
        public string SubCategory { get; set; } = "";
        public bool IsLegacy { get; set; }
        public string Title { get; set; } = "";
        public string TitleNamespace { get; set; } = "";
        public string TitleKey { get; set; } = "";
        public string Message { get; set; } = "";
        public string MessageNamespace { get; set; } = "";
        public string MessageKey { get; set; } = "";
        public string AudioEventPath { get; set; } = "";
        public NarrativeAudioEventInfo? AudioEventInfo { get; set; }
        public List<NarrativeSubtitleSegment> Subtitles { get; set; } = [];
        public string SpeakerClassification { get; set; } = "";
        public string TriggerClass { get; set; } = "";
        public Dictionary<string, object?> TriggerSummary { get; set; } = [];
        public List<Dictionary<string, object?>> Conditions { get; set; } = [];
        public string BarkMessageType { get; set; } = "";
        public float Priority { get; set; }
        public float TriggerDelay { get; set; }
        public bool CanBeQueued { get; set; }
        public bool CanBeRepeated { get; set; }
        public bool CanInterrupt { get; set; }
        public bool PlayInterruptMessage { get; set; }
        public bool BlockedByCooldown { get; set; }
        public string MessageSharing { get; set; } = "";
        public float MessageSharingDistanceOverride { get; set; }
        public string OnboardingStep { get; set; } = "";
        public string LegacySenderClass { get; set; } = "";
        public string OverrideText { get; set; } = "";
    }

    private sealed class ExtraTextSnippet
    {
        public string ExportName { get; set; } = "";
        public string ExportType { get; set; } = "";
        public string PropertyPath { get; set; } = "";
        public string Text { get; set; } = "";
        public string Namespace { get; set; } = "";
        public string Key { get; set; } = "";
    }

    private sealed class ExtraSubtitleAssetEntry
    {
        public string AssetName { get; set; } = "";
        public string PackagePath { get; set; } = "";
        public string UeObjectPath { get; set; } = "";
        public List<ExtraTextSnippet> Texts { get; set; } = [];
    }

    private sealed class ExtractedFText
    {
        public string Text { get; init; } = "";
        public string Namespace { get; init; } = "";
        public string Key { get; init; } = "";
    }

    private static Dictionary<string, Dictionary<string, string>> s_locFallback = new(StringComparer.OrdinalIgnoreCase);

    private static void DumpNarrativeCatalog(
        DefaultFileProvider provider,
        string jsonOut,
        int locEntriesLoaded,
        Dictionary<string, Dictionary<string, string>> locFallback,
        string errorsLogPath)
    {
        s_locFallback = locFallback;
        var candidateFiles = provider.Files.Values
            .Where(f => IsNarrativeCandidatePackage(f.Path))
            .OrderBy(f => f.Path, StringComparer.OrdinalIgnoreCase)
            .ToList();

        Console.WriteLine($"Scanning {candidateFiles.Count} narrative/message/cinematic candidate packages...");

        var senders = new List<NarrativeSenderInfo>();
        var messages = new List<NarrativeMessageEntry>();
        var extraAssets = new List<ExtraSubtitleAssetEntry>();
        var errors = new List<string>();
        var audioCache = new Dictionary<string, NarrativeAudioEventInfo>(StringComparer.OrdinalIgnoreCase);

        foreach (var gf in candidateFiles)
        {
            try
            {
                if (!provider.TryLoadPackage(gf, out var pkg))
                {
                    errors.Add($"[NARRATIVE_LOAD] {gf.Path}: TryLoadPackage returned false");
                    continue;
                }

                var pkgExports = pkg.GetExports().ToList();
                var handledAsMessageOrSender = false;

                if (gf.Path.StartsWith("FactoryGame/Content/FactoryGame/Interface/UI/Message/Sender/", StringComparison.OrdinalIgnoreCase))
                {
                    var bpClass = pkgExports.OfType<UBlueprintGeneratedClass>().FirstOrDefault();
                    if (bpClass != null)
                    {
                        var senderInfo = ExtractSenderInfo(bpClass, gf.Path);
                        if (senderInfo != null)
                        {
                            senders.Add(senderInfo);
                            handledAsMessageOrSender = true;
                        }
                    }
                }

                foreach (var exp in pkgExports)
                {
                    var expType = exp.ExportType ?? "";
                    var isFGMessage = expType.Equals("FGMessage", StringComparison.OrdinalIgnoreCase)
                        || HasProperty(exp, "mSubtitles")
                        || HasProperty(exp, "mDialogueData");

                    if (isFGMessage)
                    {
                        var entry = ExtractNarrativeMessage(provider, exp, gf.Path, audioCache);
                        messages.Add(entry);
                        handledAsMessageOrSender = true;
                    }
                }

                if (!handledAsMessageOrSender &&
                    (gf.Path.StartsWith("FactoryGame/Content/FactoryGame/Interface/UI/Message/", StringComparison.OrdinalIgnoreCase)
                     || gf.Path.StartsWith("FactoryGame/Content/FactoryGame/Cinematics/", StringComparison.OrdinalIgnoreCase)
                     || gf.Path.StartsWith("FactoryGame/Content/FactoryGame/Narrative/", StringComparison.OrdinalIgnoreCase)))
                {
                    var extra = ExtractExtraSubtitleAsset(provider, gf.Path, pkgExports);
                    if (extra != null && extra.Texts.Count > 0)
                    {
                        extraAssets.Add(extra);
                    }
                }
            }
            catch (Exception ex)
            {
                errors.Add($"[NARRATIVE] {gf.Path}: {ex.GetType().Name}: {ex.Message}");
            }
        }

        messages = messages
            .OrderBy(m => m.IsLegacy)
            .ThenBy(m => m.Category, StringComparer.OrdinalIgnoreCase)
            .ThenBy(m => m.SubCategory, StringComparer.OrdinalIgnoreCase)
            .ThenBy(m => m.AssetName, StringComparer.OrdinalIgnoreCase)
            .ToList();

        var activeMessages = messages.Where(m => !m.IsLegacy).ToList();
        var activeByCategory = activeMessages
            .GroupBy(m => m.Category)
            .OrderBy(g => g.Key, StringComparer.OrdinalIgnoreCase)
            .ToDictionary(g => g.Key, g => g.Count());
        var activeBySpeaker = activeMessages
            .GroupBy(m => m.SpeakerClassification)
            .OrderBy(g => g.Key, StringComparer.OrdinalIgnoreCase)
            .ToDictionary(g => g.Key, g => g.Count());

        var totalAdaSegments = activeMessages
            .SelectMany(m => m.Subtitles)
            .Count(s => IsAdaSender(s.SenderClass));
        var totalAlienSegments = activeMessages
            .SelectMany(m => m.Subtitles)
            .Count(s => IsAlienSender(s.SenderClass));
        var totalAdaWords = activeMessages
            .SelectMany(m => m.Subtitles)
            .Where(s => IsAdaSender(s.SenderClass))
            .Sum(s => CountWords(s.Subtitle));

        var catalog = new
        {
            generatedAtUtc = DateTime.UtcNow.ToString("O"),
            localizationEntriesLoaded = locEntriesLoaded,
            summary = new
            {
                totalMessages = messages.Count,
                activeMessages = activeMessages.Count,
                legacyMessages = messages.Count - activeMessages.Count,
                sendersCount = senders.Count,
                extraSubtitleAssetsCount = extraAssets.Count,
                uniqueAudioEventsLoaded = audioCache.Values.Count(a => a.Loaded),
                activeByCategory,
                activeBySpeakerClassification = activeBySpeaker,
                totalActiveAdaSegments = totalAdaSegments,
                totalActiveAlienSegments = totalAlienSegments,
                totalActiveAdaWords = totalAdaWords,
                errorsCount = errors.Count,
            },
            senders,
            messages,
            extraSubtitleAssets = extraAssets,
            errors,
        };

        var fullOutPath = Path.GetFullPath(jsonOut);
        Directory.CreateDirectory(Path.GetDirectoryName(fullOutPath)!);
        var json = JsonSerializer.Serialize(
            catalog,
            new JsonSerializerOptions
            {
                WriteIndented = true,
                PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
                DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
            });
        File.WriteAllText(fullOutPath, json);

        if (errors.Count > 0)
            File.AppendAllLines(errorsLogPath, errors);

        Console.WriteLine(
            $"Narrative dump complete: total={messages.Count} (active={activeMessages.Count}, legacy={messages.Count - activeMessages.Count}), " +
            $"senders={senders.Count}, extra={extraAssets.Count}, adaSegments={totalAdaSegments}, adaWords={totalAdaWords}, errors={errors.Count} -> {jsonOut}");
    }

    private static bool IsNarrativeCandidatePackage(string path)
    {
        if (!path.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase))
            return false;
        if (!path.StartsWith("FactoryGame/Content/FactoryGame/", StringComparison.OrdinalIgnoreCase))
            return false;

        if (path.StartsWith("FactoryGame/Content/FactoryGame/Narrative/", StringComparison.OrdinalIgnoreCase)
            || path.StartsWith("FactoryGame/Content/FactoryGame/Interface/UI/Message/", StringComparison.OrdinalIgnoreCase)
            || path.StartsWith("FactoryGame/Content/FactoryGame/Cinematics/", StringComparison.OrdinalIgnoreCase))
        {
            return true;
        }

        var fileName = Path.GetFileName(path);
        return fileName.StartsWith("MSG_", StringComparison.OrdinalIgnoreCase)
            || fileName.StartsWith("Message_", StringComparison.OrdinalIgnoreCase);
    }

    private static string PackagePathToUeObjectPath(string packagePath, string assetName)
    {
        var withoutExt = packagePath.EndsWith(".uasset", StringComparison.OrdinalIgnoreCase)
            ? packagePath[..^".uasset".Length]
            : packagePath;
        const string prefix = "FactoryGame/Content/";
        var uePkg = withoutExt.StartsWith(prefix, StringComparison.OrdinalIgnoreCase)
            ? "/Game/" + withoutExt[prefix.Length..]
            : "/" + withoutExt;
        return $"{uePkg}.{assetName}";
    }

    private static string? UeObjectPathToPackagePath(string ueObjectPath)
    {
        if (string.IsNullOrWhiteSpace(ueObjectPath))
            return null;

        var clean = ueObjectPath.Trim();
        var colonIdx = clean.IndexOf(':');
        if (colonIdx >= 0)
            clean = clean[..colonIdx];

        var lastSlash = clean.LastIndexOf('/');
        var dotIdx = clean.LastIndexOf('.');
        if (dotIdx > lastSlash && dotIdx >= 0)
            clean = clean[..dotIdx];

        if (!clean.StartsWith("/Game/", StringComparison.OrdinalIgnoreCase))
            return null;

        return "FactoryGame/Content/" + clean["/Game/".Length..] + ".uasset";
    }

    private static FPropertyTag? FindProperty(IPropertyHolder holder, string propName) =>
        holder.Properties?.FirstOrDefault(p => p.Name.Text != null && p.Name.Text.Equals(propName, StringComparison.OrdinalIgnoreCase));

    private static bool HasProperty(IPropertyHolder holder, string propName) => FindProperty(holder, propName) != null;

    private static ExtractedFText ReadExtractedFText(DefaultFileProvider provider, IPropertyHolder holder, string propName)
    {
        var prop = FindProperty(holder, propName);
        if (prop?.Tag is TextProperty tp)
            return ExtractFromFText(provider, tp.Value);
        if (prop?.Tag?.GenericValue is FText ft)
            return ExtractFromFText(provider, ft);
        return new ExtractedFText();
    }

    private static ExtractedFText ExtractFromFText(DefaultFileProvider provider, FText? ft)
    {
        if (ft is null)
            return new ExtractedFText();

        var ns = "";
        var key = "";
        var text = ft.Text ?? "";

        if (ft.TextHistory is FTextHistory.Base b)
        {
            ns = b.Namespace ?? "";
            key = b.Key ?? "";
            if (string.IsNullOrEmpty(text))
                text = provider.Internationalization.SafeGet(ns, key, b.SourceString);
            if (string.IsNullOrEmpty(text) && s_locFallback.TryGetValue(ns, out var nsDict) && nsDict.TryGetValue(key, out var locVal))
                text = locVal;
            if (string.IsNullOrEmpty(text))
                text = b.SourceString ?? "";
        }
        else if (ft.TextHistory is FTextHistory.StringTableEntry st)
        {
            ns = st.TableId.Text ?? "";
            key = st.Key ?? "";
            if (string.IsNullOrEmpty(text))
                text = !string.IsNullOrEmpty(st.LocalizedString) ? st.LocalizedString : (st.SourceString ?? "");
            if (string.IsNullOrEmpty(text) && s_locFallback.TryGetValue(ns, out var nsDict) && nsDict.TryGetValue(key, out var locVal))
                text = locVal;
        }

        return new ExtractedFText
        {
            Text = text,
            Namespace = ns,
            Key = key,
        };
    }

    private static string ReadSoftObjectPathString(IPropertyHolder holder, string propName)
    {
        var prop = FindProperty(holder, propName);
        if (prop?.Tag is SoftObjectProperty sop)
        {
            var assetPath = sop.Value.AssetPathName.Text ?? "";
            if (string.IsNullOrEmpty(assetPath) || assetPath.Equals("None", StringComparison.OrdinalIgnoreCase))
                return "";
            return string.IsNullOrEmpty(sop.Value.SubPathString) ? assetPath : $"{assetPath}:{sop.Value.SubPathString}";
        }
        if (prop?.Tag is ObjectProperty op && op.Value is { IsNull: false })
        {
            return op.Value.ResolvedObject?.GetPathName() ?? "";
        }
        return "";
    }

    private static string ReadObjectPathString(IPropertyHolder holder, string propName)
    {
        var prop = FindProperty(holder, propName);
        if (prop?.Tag is ObjectProperty op && op.Value is { IsNull: false })
            return op.Value.ResolvedObject?.GetPathName() ?? "";
        if (prop?.Tag is ClassProperty cp && cp.Value is { IsNull: false })
            return cp.Value.ResolvedObject?.GetPathName() ?? "";
        return "";
    }

    private static bool ReadBoolProp(IPropertyHolder holder, string propName, bool defaultVal = false)
    {
        var prop = FindProperty(holder, propName);
        if (prop?.Tag is BoolProperty bp)
            return bp.Value;
        return holder.GetOrDefault(propName, defaultVal, StringComparison.OrdinalIgnoreCase);
    }

    private static float ReadFloatProp(IPropertyHolder holder, string propName, float defaultVal = 0f)
    {
        var prop = FindProperty(holder, propName);
        if (prop?.Tag is FloatProperty fp)
            return fp.Value;
        if (prop?.Tag is DoubleProperty dp)
            return (float)dp.Value;
        return holder.GetOrDefault(propName, defaultVal, StringComparison.OrdinalIgnoreCase);
    }

    private static NarrativeSenderInfo? ExtractSenderInfo(UBlueprintGeneratedClass bpClass, string packagePath)
    {
        if (bpClass.ClassDefaultObject is not { IsNull: false } cdoPtr || !cdoPtr.TryLoad(out var cdo) || cdo is null)
            return null;

        var provider = (cdo.Owner?.Provider as DefaultFileProvider)!;
        var senderName = ReadExtractedFText(provider, cdo, "mSenderName");
        var importTag = cdo.GetOrDefault<FName>("mImportTag", comparisonType: StringComparison.OrdinalIgnoreCase);
        var assetName = Path.GetFileNameWithoutExtension(packagePath);

        return new NarrativeSenderInfo
        {
            AssetName = assetName,
            PackagePath = packagePath,
            UeClassPath = PackagePathToUeObjectPath(packagePath, bpClass.Name ?? (assetName + "_C")),
            SenderName = senderName.Text,
            SenderNameNamespace = senderName.Namespace,
            SenderNameKey = senderName.Key,
            ImportTag = importTag.IsNone ? "" : (importTag.Text ?? ""),
            MessageJingle = ReadObjectPathString(cdo, "mMessageJingle"),
            PresentationMusic = ReadObjectPathString(cdo, "mPresentationMusic"),
            LogoMaterial = ReadObjectPathString(cdo, "mLogoMaterial"),
        };
    }

    private static NarrativeMessageEntry ExtractNarrativeMessage(
        DefaultFileProvider provider,
        UObject exp,
        string packagePath,
        Dictionary<string, NarrativeAudioEventInfo> audioCache)
    {
        var assetName = exp.Name ?? Path.GetFileNameWithoutExtension(packagePath);
        var (category, subCategory) = ParseNarrativeCategory(packagePath);

        var title = ReadExtractedFText(provider, exp, "mTitle");
        var message = ReadExtractedFText(provider, exp, "mMessage");
        var overrideText = ReadExtractedFText(provider, exp, "mOverrideText");

        var isLegacyFlag = ReadBoolProp(exp, "mIsLegacyMessage", false);
        var isLegacy = isLegacyFlag
            || packagePath.Contains("/LegacyMessages/", StringComparison.OrdinalIgnoreCase)
            || !(exp.ExportType ?? "").Equals("FGMessage", StringComparison.OrdinalIgnoreCase);

        var audioEventPath = ReadSoftObjectPathString(exp, "mAudioEvent");
        NarrativeAudioEventInfo? audioInfo = null;
        if (!string.IsNullOrEmpty(audioEventPath))
        {
            audioInfo = InspectAkAudioEvent(provider, audioEventPath, audioCache);
        }

        var subtitles = new List<NarrativeSubtitleSegment>();
        var subProp = FindProperty(exp, "mSubtitles");
        if (subProp?.Tag is ArrayProperty ap && ap.Value?.Properties is { } subItems)
        {
            var idx = 0;
            foreach (var item in subItems)
            {
                if (item is StructProperty sp && sp.Value?.StructType is FStructFallback sf)
                {
                    var subText = ReadExtractedFText(provider, sf, "Subtitle");
                    var senderClass = ReadObjectPathString(sf, "SenderClass");
                    var timeStamp = ReadFloatProp(sf, "TimeStamp", 0f);
                    var slide = ReadObjectPathString(sf, "PresentationSlideWidget");

                    subtitles.Add(new NarrativeSubtitleSegment
                    {
                        Index = idx,
                        Subtitle = subText.Text,
                        Namespace = subText.Namespace,
                        Key = subText.Key,
                        SenderClass = senderClass,
                        TimeStamp = timeStamp,
                        PresentationSlide = slide,
                    });
                }
                idx++;
            }
        }

        // Also capture legacy mDialogueData subtitles if present and mSubtitles was empty
        if (subtitles.Count == 0)
        {
            var dlgProp = FindProperty(exp, "mDialogueData");
            if (dlgProp?.Tag is ArrayProperty dap && dap.Value?.Properties is { } dlgItems)
            {
                var idx = 0;
                foreach (var dlgItem in dlgItems)
                {
                    if (dlgItem is StructProperty dsp && dsp.Value?.StructType is FStructFallback dsf)
                    {
                        var dlgSubProp = FindProperty(dsf, "MessageSubtitles");
                        if (dlgSubProp?.Tag is ArrayProperty msAp && msAp.Value?.Properties is { } msgSubItems)
                        {
                            foreach (var subItem in msgSubItems)
                            {
                                if (subItem is StructProperty ssp && ssp.Value?.StructType is FStructFallback ssf)
                                {
                                    var subText = ReadExtractedFText(provider, ssf, "Subtitle");
                                    subtitles.Add(new NarrativeSubtitleSegment
                                    {
                                        Index = idx++,
                                        Subtitle = subText.Text,
                                        Namespace = subText.Namespace,
                                        Key = subText.Key,
                                        SenderClass = ReadObjectPathString(ssf, "SenderClass"),
                                        TimeStamp = ReadFloatProp(ssf, "TimeStamp", 0f),
                                        PresentationSlide = ReadObjectPathString(ssf, "PresentationSlideWidget"),
                                    });
                                }
                            }
                        }
                    }
                }
            }
        }

        var legacySender = ReadSoftObjectPathString(exp, "mSenderClass");
        if (string.IsNullOrEmpty(legacySender))
            legacySender = ReadObjectPathString(exp, "mSenderClass");

        var (triggerClass, triggerSummary) = ExtractDependencySummary(provider, FindProperty(exp, "mTrigger")?.Tag);

        var conditions = new List<Dictionary<string, object?>>();
        var condProp = FindProperty(exp, "mConditions");
        if (condProp?.Tag is ArrayProperty cap && cap.Value?.Properties is { } condItems)
        {
            foreach (var cItem in condItems)
            {
                var (cClass, cSummary) = ExtractDependencySummary(provider, cItem);
                if (!string.IsNullOrEmpty(cClass) || cSummary.Count > 0)
                {
                    cSummary["dependencyClass"] = cClass;
                    conditions.Add(cSummary);
                }
            }
        }

        return new NarrativeMessageEntry
        {
            AssetName = assetName,
            ExportType = exp.ExportType ?? "",
            PackagePath = packagePath,
            UeObjectPath = PackagePathToUeObjectPath(packagePath, assetName),
            Category = category,
            SubCategory = subCategory,
            IsLegacy = isLegacy,
            Title = title.Text,
            TitleNamespace = title.Namespace,
            TitleKey = title.Key,
            Message = message.Text,
            MessageNamespace = message.Namespace,
            MessageKey = message.Key,
            AudioEventPath = audioEventPath,
            AudioEventInfo = audioInfo,
            Subtitles = subtitles,
            SpeakerClassification = ClassifySpeakers(subtitles, legacySender, packagePath),
            TriggerClass = triggerClass,
            TriggerSummary = triggerSummary,
            Conditions = conditions,
            BarkMessageType = ReadObjectPathString(exp, "mBarkMessageType"),
            Priority = ReadFloatProp(exp, "mPriority", 0f),
            TriggerDelay = ReadFloatProp(exp, "mTriggerDelay", 0f),
            CanBeQueued = ReadBoolProp(exp, "mCanBeQueued", false),
            CanBeRepeated = ReadBoolProp(exp, "mCanBeRepeated", false),
            CanInterrupt = ReadBoolProp(exp, "mCanInterrupt", false),
            PlayInterruptMessage = ReadBoolProp(exp, "mPlayInterruptMessage", true),
            BlockedByCooldown = ReadBoolProp(exp, "mBlockedByCooldown", false),
            MessageSharing = ReadPropertyString(exp, "mMessageSharing"),
            MessageSharingDistanceOverride = ReadFloatProp(exp, "mMessageSharingDistanceOverride", 0f),
            OnboardingStep = ReadObjectPathString(exp, "mOnboardingStep"),
            LegacySenderClass = legacySender,
            OverrideText = overrideText.Text,
        };
    }

    private static (string Category, string SubCategory) ParseNarrativeCategory(string packagePath)
    {
        const string narrPrefix = "FactoryGame/Content/FactoryGame/Narrative/";
        if (packagePath.StartsWith(narrPrefix, StringComparison.OrdinalIgnoreCase))
        {
            var rel = packagePath[narrPrefix.Length..];
            var parts = rel.Split('/');
            var cat = parts.Length >= 2 ? parts[0] : "Root";
            var sub = parts.Length >= 3 ? string.Join("/", parts[1..^1]) : "";
            return (cat, sub);
        }

        const string fgPrefix = "FactoryGame/Content/FactoryGame/";
        if (packagePath.StartsWith(fgPrefix, StringComparison.OrdinalIgnoreCase))
        {
            var rel = packagePath[fgPrefix.Length..];
            var parts = rel.Split('/');
            return (parts.Length >= 2 ? parts[0] : "Other", parts.Length >= 3 ? string.Join("/", parts[1..^1]) : "");
        }

        return ("Other", "");
    }

    private static bool IsAdaSender(string? senderClass)
    {
        if (string.IsNullOrEmpty(senderClass))
            return true;
        return senderClass.Contains("Sender_ADA", StringComparison.OrdinalIgnoreCase);
    }

    private static bool IsAlienSender(string? senderClass) =>
        !string.IsNullOrEmpty(senderClass) && senderClass.Contains("Sender_Aliens", StringComparison.OrdinalIgnoreCase);

    private static string ClassifySpeakers(List<NarrativeSubtitleSegment> subtitles, string legacySender, string packagePath)
    {
        if (subtitles.Count == 0)
            return "no_subtitles";

        bool hasAda = false;
        bool hasAlien = false;
        bool hasOther = false;

        foreach (var seg in subtitles)
        {
            var sc = string.IsNullOrEmpty(seg.SenderClass) ? legacySender : seg.SenderClass;
            if (IsAlienSender(sc))
                hasAlien = true;
            else if (string.IsNullOrEmpty(sc))
            {
                if (packagePath.Contains("/Alien/", StringComparison.OrdinalIgnoreCase))
                    hasAlien = true;
                else
                    hasAda = true;
            }
            else if (sc.Contains("Sender_ADA", StringComparison.OrdinalIgnoreCase))
                hasAda = true;
            else
                hasOther = true;
        }

        if (hasAda && hasAlien) return "mixed_ada_alien";
        if (hasAda && !hasOther) return "ada_only";
        if (hasAlien && !hasAda && !hasOther) return "alien_only";
        if (hasAda) return "mixed_ada_other";
        return "other";
    }

    private static NarrativeAudioEventInfo InspectAkAudioEvent(
        DefaultFileProvider provider,
        string audioEventPath,
        Dictionary<string, NarrativeAudioEventInfo> cache)
    {
        if (cache.TryGetValue(audioEventPath, out var existing))
            return existing;

        var pkgPath = UeObjectPathToPackagePath(audioEventPath) ?? "";
        var info = new NarrativeAudioEventInfo
        {
            ObjectPath = audioEventPath,
            PackagePath = pkgPath,
        };

        try
        {
            if (string.IsNullOrEmpty(pkgPath) || !provider.TryGetGameFile(pkgPath, out var gf) || !provider.TryLoadPackage(gf, out var pkg))
            {
                info.Error = "AudioEvent package not found or failed to load";
                cache[audioEventPath] = info;
                return info;
            }

            var exports = pkg.GetExports().ToList();
            var akEvent = exports.OfType<CUE4Parse.UE4.Assets.Exports.Wwise.UAkAudioEvent>().FirstOrDefault();
            if (akEvent != null)
            {
                info.Loaded = true;
                info.MinimumDuration = akEvent.MinimumDuration;
                info.MaximumDuration = akEvent.MaximumDuration;
                info.IsInfinite = akEvent.IsInfinite;
                info.MaxAttenuationRadius = akEvent.MaxAttenuationRadius;

                if (akEvent.EventCookedData is { } cooked)
                {
                    info.EventId = cooked.EventId;
                    info.DebugName = cooked.DebugName.IsNone ? "" : (cooked.DebugName.Text ?? "");

                    foreach (var (lang, evData) in cooked.EventLanguageMap)
                    {
                        if (evData is null) continue;
                        var langKey = lang.LanguageName.IsNone ? $"Lang_{lang.LanguageId}" : (lang.LanguageName.Text ?? $"Lang_{lang.LanguageId}");
                        var data = evData.Value;

                        if (data.Media.Length > 0)
                        {
                            var mediaList = new List<NarrativeMediaEntry>();
                            foreach (var m in data.Media)
                            {
                                mediaList.Add(new NarrativeMediaEntry
                                {
                                    MediaId = m.MediaId,
                                    DebugName = m.DebugName.IsNone ? "" : (m.DebugName.Text ?? ""),
                                    MediaPathName = m.MediaPathName.IsNone ? "" : (m.MediaPathName.Text ?? ""),
                                    Streaming = m.bStreaming,
                                    PackagedFilePath = m.PackagedFile is { PathName.IsNone: false } ? (m.PackagedFile.PathName.Text ?? "") : "",
                                });
                            }
                            info.MediaByLanguage[langKey] = mediaList;
                        }

                        if (data.SoundBanks.Length > 0)
                        {
                            var sbList = new List<NarrativeSoundBankEntry>();
                            foreach (var sb in data.SoundBanks)
                            {
                                sbList.Add(new NarrativeSoundBankEntry
                                {
                                    SoundBankId = sb.SoundBankId,
                                    DebugName = sb.DebugName.IsNone ? "" : (sb.DebugName.Text ?? ""),
                                    SoundBankPathName = sb.SoundBankPathName.IsNone ? "" : (sb.SoundBankPathName.Text ?? ""),
                                    PackagedFilePath = sb.PackagedFile is { PathName.IsNone: false } ? (sb.PackagedFile.PathName.Text ?? "") : "",
                                });
                            }
                            info.SoundBanksByLanguage[langKey] = sbList;
                        }
                    }
                }
            }
            else
            {
                var first = exports.FirstOrDefault();
                info.Error = first != null ? $"Unexpected export type {first.ExportType}" : "No exports";
            }
        }
        catch (Exception ex)
        {
            info.Error = $"{ex.GetType().Name}: {ex.Message}";
        }

        cache[audioEventPath] = info;
        return info;
    }

    private static (string ClassName, Dictionary<string, object?> Summary) ExtractDependencySummary(
        DefaultFileProvider provider,
        FPropertyTagType? tag)
    {
        var summary = new Dictionary<string, object?>();
        if (tag is not ObjectProperty op || op.Value is not { IsNull: false } pkgIdx)
            return ("", summary);

        var className = pkgIdx.ResolvedObject?.Name.Text ?? "";
        if (!pkgIdx.TryLoad(out var depObj) || depObj is null)
            return (className, summary);

        className = depObj.ExportType ?? className;
        foreach (var p in depObj.Properties)
        {
            var pName = p.Name.Text ?? "";
            if (string.IsNullOrEmpty(pName) || p.Tag is null) continue;
            summary[pName] = SimplifyPropertyTag(provider, p.Tag, depth: 0);
        }

        return (className, summary);
    }

    private static object? SimplifyPropertyTag(DefaultFileProvider provider, FPropertyTagType tag, int depth)
    {
        if (depth > 3) return "...";

        return tag switch
        {
            BoolProperty bp => bp.Value,
            IntProperty ip => ip.Value,
            Int64Property i64 => i64.Value,
            UInt32Property u32 => u32.Value,
            FloatProperty fp => fp.Value,
            DoubleProperty dp => dp.Value,
            StrProperty sp => sp.Value,
            NameProperty np => np.Value.IsNone ? "" : (np.Value.Text ?? ""),
            ByteProperty bp => bp.Value.ToString(),
            EnumProperty ep => ep.Value.Text ?? "",
            TextProperty tp => ExtractFromFText(provider, tp.Value).Text,
            SoftObjectProperty sop => sop.Value.AssetPathName.Text ?? "",
            ObjectProperty op => op.Value is { IsNull: false } ? (op.Value.ResolvedObject?.GetPathName() ?? op.Value.Name) : null,
            ArrayProperty ap => ap.Value?.Properties.Select(e => SimplifyPropertyTag(provider, e, depth + 1)).ToList(),
            StructProperty stp when stp.Value?.StructType is FStructFallback sf => sf.Properties
                .Where(p => p.Tag != null && p.Name.Text != null)
                .ToDictionary(p => p.Name.Text!, p => SimplifyPropertyTag(provider, p.Tag!, depth + 1)),
            _ => tag.GenericValue?.ToString()
        };
    }

    private static ExtraSubtitleAssetEntry? ExtractExtraSubtitleAsset(
        DefaultFileProvider provider,
        string packagePath,
        List<UObject> exports)
    {
        var snippets = new List<ExtraTextSnippet>();
        foreach (var exp in exports)
        {
            var expName = exp.Name ?? "";
            var expType = exp.ExportType ?? "";
            if (exp is UDataTable dt && dt.RowMap != null)
            {
                foreach (var (rowKey, rowVal) in dt.RowMap)
                {
                    CollectFTextRecursive(provider, expName, expType, $"Row[{rowKey.Text}]", rowVal.Properties, snippets, 0);
                }
            }
            if (exp.Properties != null)
            {
                CollectFTextRecursive(provider, expName, expType, "", exp.Properties, snippets, 0);
            }
        }

        if (snippets.Count == 0)
            return null;

        var assetName = Path.GetFileNameWithoutExtension(packagePath);
        return new ExtraSubtitleAssetEntry
        {
            AssetName = assetName,
            PackagePath = packagePath,
            UeObjectPath = PackagePathToUeObjectPath(packagePath, assetName),
            Texts = snippets,
        };
    }

    private static void CollectFTextRecursive(
        DefaultFileProvider provider,
        string exportName,
        string exportType,
        string prefix,
        List<FPropertyTag> props,
        List<ExtraTextSnippet> outList,
        int depth)
    {
        if (depth > 5) return;
        foreach (var p in props)
        {
            if (p.Tag is null) continue;
            var propName = p.Name.Text ?? "Prop";
            var path = string.IsNullOrEmpty(prefix) ? propName : $"{prefix}.{propName}";
            CollectFTextFromTag(provider, exportName, exportType, path, p.Tag, outList, depth + 1);
        }
    }

    private static void CollectFTextFromTag(
        DefaultFileProvider provider,
        string exportName,
        string exportType,
        string path,
        FPropertyTagType tag,
        List<ExtraTextSnippet> outList,
        int depth)
    {
        if (depth > 6) return;

        if (tag is TextProperty tp)
        {
            var ex = ExtractFromFText(provider, tp.Value);
            if (!string.IsNullOrWhiteSpace(ex.Text))
            {
                outList.Add(new ExtraTextSnippet
                {
                    ExportName = exportName,
                    ExportType = exportType,
                    PropertyPath = path,
                    Text = ex.Text,
                    Namespace = ex.Namespace,
                    Key = ex.Key,
                });
            }
            return;
        }

        if (tag is ArrayProperty ap && ap.Value?.Properties is { } arrItems)
        {
            for (var i = 0; i < arrItems.Count; i++)
                CollectFTextFromTag(provider, exportName, exportType, $"{path}[{i}]", arrItems[i], outList, depth + 1);
            return;
        }

        if (tag is StructProperty sp && sp.Value?.StructType is FStructFallback sf)
        {
            CollectFTextRecursive(provider, exportName, exportType, path, sf.Properties, outList, depth + 1);
            return;
        }

        if (tag is MapProperty mp && mp.Value?.Properties is { } mapEntries)
        {
            foreach (var (k, v) in mapEntries)
            {
                CollectFTextFromTag(provider, exportName, exportType, $"{path}.Key", k, outList, depth + 1);
                if (v != null)
                    CollectFTextFromTag(provider, exportName, exportType, $"{path}[{k.GenericValue}]", v, outList, depth + 1);
            }
        }
    }

    private static int CountWords(string? text)
    {
        if (string.IsNullOrWhiteSpace(text)) return 0;
        return text.Split((char[]?)null, StringSplitOptions.RemoveEmptyEntries).Length;
    }
}
