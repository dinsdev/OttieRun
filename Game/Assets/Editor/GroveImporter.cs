using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor.AssetImporters;
using UnityEngine;
using UnityEngine.Rendering;

namespace OttieRun
{
    /// <summary>Reads the files that pack_grove_game.py and export_boulder_game.py in Art/Tools write.</summary>
    [ScriptedImporter(5, "grove")]
    public sealed class GroveImporter : ScriptedImporter
    {
        [Serializable] class Header
        {
            public string name;
            public float[] low, size, under;
            public float sheet;
            public int wide, @long;
            public string[] tiles, joins;
            public Entry[] meshes;
        }

        [Serializable] class Entry
        {
            public string name;
            public int points, stride, pointsAt, indices, indicesAt;
            public bool wide;
            public int[] ends;
            public float[] low, high;
        }

        // Room for the breeze and for the leaves that grow with distance.
        const float Room = 0.6f;

        public override void OnImportAsset(AssetImportContext context)
        {
            var bytes = File.ReadAllBytes(context.assetPath);
            if (Encoding.ASCII.GetString(bytes, 0, 4) != "GROV") throw new FormatException($"{context.assetPath} is not a grove file");
            var length = BitConverter.ToInt32(bytes, 4);
            var header = JsonUtility.FromJson<Header>(Encoding.UTF8.GetString(bytes, 8, length));
            if (header.tiles is { Length: > 0 }) Map(context, header, bytes, 8 + length);
            else Piece(context, header, bytes, 8 + length);
        }

        static void Map(AssetImportContext context, Header header, byte[] bytes, int from)
        {
            var map = ScriptableObject.CreateInstance<GroveMap>();
            map.name = header.name;
            (map.tiles, map.joins) = (header.tiles, header.joins);
            map.light = new Texture2DArray(header.wide, header.@long, header.tiles.Length, TextureFormat.RGBA32, true, true)
            { name = "Light", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Trilinear, anisoLevel = 4 };
            var layer = header.wide * header.@long * 4;
            for (var i = 0; i < header.tiles.Length; i++) map.light.SetPixelData(bytes, 0, i, from + i * layer);
            map.light.Apply(true, true);
            context.AddObjectToAsset("Map", map);
            context.AddObjectToAsset("Light", map.light);
            context.SetMainObject(map);
        }

        static Vector3 Three(float[] v) => new Vector3(v[0], v[1], v[2]);

        static void Piece(AssetImportContext context, Header header, byte[] bytes, int from)
        {
            var piece = ScriptableObject.CreateInstance<GrovePiece>();
            piece.name = header.name;
            (piece.low, piece.size) = (Three(header.low), Three(header.size));
            var made = new Dictionary<string, Mesh>();
            foreach (var entry in header.meshes)
            {
                var mesh = Make(entry, bytes, from, piece);
                made.Add(entry.name, mesh);
                context.AddObjectToAsset(entry.name, mesh);
            }
            Mesh One(string name) => made.TryGetValue(name, out var mesh) ? mesh : null;
            Mesh[] Several(string name, int count) => Enumerable.Range(0, count).Select(i => One($"{name} {i}")).ToArray();
            piece.leaves = Several("Leaves", 4);
            piece.backLeaves = Several("Back leaves", 4);
            piece.solids = Several("Solid", 3);
            piece.backSolid = One("Back solid");
            piece.banks = Several("Bank", 3);
            (piece.trail, piece.beams) = (One("Trail"), One("Beams"));
            piece.levels = Several("Level", 3);
            if (header.under is { Length: > 0 })
            {
                var wide = (int)Mathf.Sqrt(header.under.Length);
                piece.under = new Texture2D(wide, wide, TextureFormat.R8, true, true) { name = "Under", wrapMode = TextureWrapMode.Clamp };
                piece.under.SetPixelData(header.under.Select(v => (byte)Mathf.RoundToInt(v * 255)).ToArray(), 0);
                piece.under.Apply(true, true);
                piece.underSize = header.sheet;
                context.AddObjectToAsset("Under", piece.under);
            }
            context.AddObjectToAsset("Piece", piece);
            context.SetMainObject(piece);
        }

        static Mesh Make(Entry entry, byte[] bytes, int from, GrovePiece piece)
        {
            var mesh = new Mesh { name = entry.name };
            var obstacle = entry.name.StartsWith("Level");
            var leaf = entry.name.Contains("eaves");
            var packed = new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.UNorm16, 4);
            var color = new VertexAttributeDescriptor(VertexAttribute.Color, VertexAttributeFormat.UNorm8, 4);
            if (obstacle)
                mesh.SetVertexBufferParams(entry.points,
                    new VertexAttributeDescriptor(VertexAttribute.Position, VertexAttributeFormat.Float32, 3), color,
                    new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.UNorm8, 4),
                    new VertexAttributeDescriptor(VertexAttribute.TexCoord1, VertexAttributeFormat.UNorm16, 2),
                    new VertexAttributeDescriptor(VertexAttribute.TexCoord2, VertexAttributeFormat.UNorm8, 4));
            else
                mesh.SetVertexBufferParams(entry.points, packed, color, leaf
                    ? new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.SNorm8, 4)
                    : new VertexAttributeDescriptor(VertexAttribute.TexCoord0, VertexAttributeFormat.UNorm16, 2));
            if (mesh.GetVertexBufferStride(0) != entry.stride) throw new FormatException($"{entry.name} has points of {entry.stride} bytes");
            const MeshUpdateFlags quiet = MeshUpdateFlags.DontRecalculateBounds;
            mesh.SetVertexBufferData(bytes, from + entry.pointsAt, 0, entry.points * entry.stride, 0, quiet);
            mesh.SetIndexBufferParams(entry.indices, entry.wide ? IndexFormat.UInt32 : IndexFormat.UInt16);
            mesh.SetIndexBufferData(bytes, from + entry.indicesAt, 0, entry.indices * (entry.wide ? 4 : 2), quiet);
            Vector3 low = Three(entry.low), high = Three(entry.high);
            var bounds = new Bounds();
            if (obstacle) bounds.SetMinMax(low, high);
            else
            {
                Vector3 Unit(Vector3 v) => new Vector3((v.x - piece.low.x) / piece.size.x,
                    (v.y - piece.low.y) / piece.size.y, (v.z - piece.low.z) / piece.size.z);
                var room = leaf ? Vector3.one * Room : Vector3.zero;
                bounds.SetMinMax(Unit(low - room), Unit(high + room));
            }
            mesh.subMeshCount = entry.ends.Length - 1;
            for (var i = 0; i < mesh.subMeshCount; i++)
                mesh.SetSubMesh(i, new SubMeshDescriptor(entry.ends[i], entry.ends[i + 1] - entry.ends[i]) { bounds = bounds, vertexCount = entry.points }, quiet);
            mesh.bounds = bounds;
            // The checks read the obstacles' points. Nothing reads the scenery's.
            if (!obstacle) mesh.UploadMeshData(true);
            return mesh;
        }
    }
}
