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
        string? inspectTex = null;
        string? outDir = Path.Combine(repoRoot, "assets", "reference_models", "raw_glbs");

        for (var i = 0; i < args.Length; i++)
        {
            if (args[i].Equals("--filter", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                filter = args[++i];
            else if (args[i].Equals("--dump-specs", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                dumpSpecsOut = args[++i];
            else if (args[i].Equals("--inspect-tex", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                inspectTex = args[++i];
            else if (args[i].Equals("--out", StringComparison.OrdinalIgnoreCase) && i + 1 < args.Length)
                outDir = args[++i];
        }

        if (!smokeTest && !extractAll && filter is null && dumpSpecsOut is null && inspectTex is null)
        {
            Console.WriteLine("Usage: FantisExtractor [--smoke-test] [--extract-all] [--filter <sub>] [--with-materials] [--out <dir>] [--dump-specs <json_out>] [--inspect-tex <sub>]");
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

        if (inspectTex is not null)
        {
            InspectTextureChannels(provider, inspectTex);
        }

        return 0;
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
}
