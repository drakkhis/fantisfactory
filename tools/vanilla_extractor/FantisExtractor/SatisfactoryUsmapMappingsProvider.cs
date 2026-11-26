using System.Text;
using CUE4Parse.Compression;
using CUE4Parse.MappingsProvider;
using CUE4Parse.MappingsProvider.Usmap;
using CUE4Parse.UE4.Exceptions;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Objects.Core.Serialization;
using CUE4Parse.UE4.Readers;
using CUE4Parse.UE4.Versions;
using CompMethod = CUE4Parse.Compression.CompressionMethod;

namespace FantisExtractor;

/// <summary>
/// Parses Satisfactory CommunityResources/FactoryGame.usmap (EUsmapVersion.PackageVersioning / v1),
/// where OptionalProperty (0x1C) was emitted without an inner type tag.
/// </summary>
public sealed class SatisfactoryUsmapMappingsProvider : AbstractTypeMappingsProvider
{
    private const ushort FileMagic = 0x30C4;
    private readonly string _path;
    private readonly StringComparer? _comparer;

    public override TypeMappings? MappingsForGame { get; protected set; } = new();

    public SatisfactoryUsmapMappingsProvider(string path, StringComparer? comparer = null)
    {
        _path = path;
        _comparer = comparer;
        Load(path, comparer);
    }

    public override void Reload() => Load(_path, _comparer);

    public override void Load(string path, StringComparer? comparer = null)
        => Load(File.ReadAllBytes(path), comparer);

    public override void Load(byte[] bytes, StringComparer? comparer = null)
    {
        using var archive = new FByteArchive(_path, bytes);
        var magic = archive.Read<ushort>();
        if (magic != FileMagic)
            throw new ParserException("Usmap has invalid magic");

        var version = archive.Read<EUsmapVersion>();
        if (version > EUsmapVersion.Latest)
            throw new ParserException($"Usmap has invalid version ({(byte)version})");

        var headerAr = new FUsmapReader(archive, version);
        var hasVersioning = headerAr.Version >= EUsmapVersion.PackageVersioning && headerAr.ReadBoolean();
        if (hasVersioning)
        {
            if (headerAr.Version >= EUsmapVersion.EngineVersioning)
                _ = new FEngineVersion(headerAr);
            _ = new FPackageFileVersion(headerAr.Read<int>(), headerAr.Read<int>());
            _ = new FCustomVersionContainer(headerAr);
            _ = headerAr.Read<uint>(); // NetCL
        }

        var compressionMethod = headerAr.Read<EUsmapCompressionMethod>();
        var compSize = headerAr.Read<uint>();
        var decompSize = headerAr.Read<uint>();

        var data = new byte[decompSize];
        if (compressionMethod == EUsmapCompressionMethod.None)
        {
            headerAr.ReadExactly(data, 0, (int)compSize);
        }
        else
        {
            var method = compressionMethod switch
            {
                EUsmapCompressionMethod.Oodle => CompMethod.Oodle,
                EUsmapCompressionMethod.Brotli => CompMethod.Brotli,
                EUsmapCompressionMethod.ZStandard => CompMethod.Zstd,
                _ => CompMethod.Unknown,
            };
            var compressed = headerAr.ReadBytes((int)compSize);
            Compression.Decompress(compressed, data, method, headerAr);
        }

        var ar = new FUsmapReader(new FByteArchive(headerAr.Name, data), version);

        var nameCount = ar.Read<uint>();
        var nameLut = new List<string>((int)nameCount);
        for (var i = 0; i < nameCount; i++)
        {
            var len = ar.Version >= EUsmapVersion.LongFName ? ar.Read<ushort>() : ar.Read<byte>();
            nameLut.Add(Encoding.UTF8.GetString(ar.ReadBytes(len)));
        }

        var enumCount = ar.Read<uint>();
        var enums = new Dictionary<string, Dictionary<long, string>>((int)enumCount);
        for (var i = 0; i < enumCount; i++)
        {
            var enumName = ar.ReadName(nameLut)!;
            var enumNamesSize = ar.Version >= EUsmapVersion.LargeEnums ? ar.Read<ushort>() : ar.Read<byte>();
            var enumNames = new Dictionary<long, string>(enumNamesSize);

            if (ar.Version >= EUsmapVersion.ExplicitEnumValues)
            {
                for (var j = 0; j < enumNamesSize; j++)
                {
                    var val = ar.Read<ulong>();
                    var name = ar.ReadName(nameLut)!;
                    enumNames[(long)val] = name;
                }
            }
            else
            {
                for (var j = 0; j < enumNamesSize; j++)
                {
                    enumNames[j] = ar.ReadName(nameLut)!;
                }
            }

            enums.TryAdd(enumName, enumNames);
        }

        var structCount = ar.Read<uint>();
        var structs = new Dictionary<string, Struct>(comparer ?? StringComparer.OrdinalIgnoreCase);
        var mappings = new TypeMappings(structs, enums);

        for (var i = 0; i < structCount; i++)
        {
            var s = ParseStruct(mappings, ar, nameLut, version);
            structs[s.Name] = s;
        }

        MappingsForGame = mappings;
    }

    private static Struct ParseStruct(TypeMappings context, FUsmapReader ar, IReadOnlyList<string> nameLut, EUsmapVersion version)
    {
        var name = ar.ReadName(nameLut)!;
        var superType = ar.ReadName(nameLut);
        var propertyCount = ar.Read<ushort>();
        var serializableCount = ar.Read<ushort>();

        var props = new Dictionary<int, PropertyInfo>();
        for (var i = 0; i < serializableCount; i++)
        {
            var index = ar.Read<ushort>();
            var arrayDim = ar.Read<byte>();
            var propName = ar.ReadName(nameLut)!;
            var propType = ParsePropertyType(ar, nameLut, version);
            var info = new PropertyInfo(index, propName, propType, arrayDim);

            for (var j = 0; j < arrayDim; j++)
            {
                var clone = (PropertyInfo)info.Clone();
                clone.Index = j;
                props[index + j] = clone;
            }
        }

        return new Struct(context, name, superType, props, propertyCount);
    }

    private static PropertyType ParsePropertyType(FUsmapReader ar, IReadOnlyList<string> nameLut, EUsmapVersion version)
    {
        var typeEnum = ar.Read<EPropertyType>();
        var type = Enum.GetName(typeEnum) ?? string.Empty;
        string? structType = null;
        PropertyType? innerType = null;
        PropertyType? valueType = null;
        string? enumName = null;

        switch (typeEnum)
        {
            case EPropertyType.EnumProperty:
                innerType = ParsePropertyType(ar, nameLut, version);
                enumName = ar.ReadName(nameLut);
                break;
            case EPropertyType.StructProperty:
                structType = ar.ReadName(nameLut);
                break;
            case EPropertyType.SetProperty:
            case EPropertyType.ArrayProperty:
                innerType = ParsePropertyType(ar, nameLut, version);
                break;
            case EPropertyType.OptionalProperty:
                // Satisfactory's v1 usmap writes OptionalProperty without innerType metadata.
                if (version > EUsmapVersion.PackageVersioning)
                    innerType = ParsePropertyType(ar, nameLut, version);
                break;
            case EPropertyType.MapProperty:
                innerType = ParsePropertyType(ar, nameLut, version);
                valueType = ParsePropertyType(ar, nameLut, version);
                break;
        }

        return new PropertyType(type, structType, innerType, valueType, enumName, null);
    }
}
