using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace OttieRun
{
    /// <summary>Builds the opening's trail sign and leaf shade, for RunSceneBuilder to put in the scene.</summary>
    public static class OpeningSignBuilder
    {
        const string Art = "Assets/UI/Art", Materials = "Assets/Materials", Prefab = "Assets/Prefabs/Opening sign.prefab";

        [MenuItem("Ottie Run/Rebuild Opening Sign")]
        public static OpeningSign Build()
        {
            var root = new GameObject("Opening sign");
            var words = AssetDatabase.LoadAssetAtPath<Letters>("Assets/UI/Letters.asset");
            if (words == null) words = RunSceneBuilder.Engraving();
            var shade = Part("Shade", root, Surface("Opening shade", "Grove Shade", "_Shade", Picture("shade-ground")), 0);
            shade.sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            // The whole width of the trail, from just ahead of his feet to the first real shade.
            shade.transform.SetLocalPositionAndRotation(new Vector3(0, 0.004f, 2), Quaternion.Euler(90, 0, 0));
            shade.transform.localScale = new Vector3(6, 4, 1);

            var data = new SerializedObject(root.AddComponent<OpeningSign>());
            void Set(string name, Object value) => data.FindProperty(name).objectReferenceValue = value;
            Set("settings", AssetDatabase.LoadAssetAtPath<RunSettings>("Assets/Settings/RunSettings.asset"));
            Set("letters", words);
            // Nothing here writes depth, so the order says what lies on what.
            Set("sign", Part("Sign", root, Surface("Opening sign", "Grove Sign", "_Picture", Picture("sign-opening")), 1));
            var plank = Surface("Opening arrow", "Grove Sign", "_Picture", Picture("arrow-opening"));
            Set("shadow", Part("Shadow", root, plank, 2));
            Set("arrow", Part("Arrow", root, plank, 3));
            Set("words", Part("Words", root, Surface("Opening words", "Grove Sign", "_Picture", words.picture), 4));
            // The grass at the feet is drawn like the rest of the grove.
            Set("plants", Part("Plants", root, AssetDatabase.LoadAssetAtPath<Material>($"{Materials}/Grove leaf.mat"), 0));
            data.ApplyModifiedPropertiesWithoutUndo();
            var saved = PrefabUtility.SaveAsPrefabAsset(root, Prefab);
            Object.DestroyImmediate(root);
            return saved.GetComponent<OpeningSign>();
        }

        static Texture2D Picture(string name)
        {
            var picture = AssetDatabase.LoadAssetAtPath<Texture2D>($"{Art}/{name}.png");
            return picture != null ? picture : throw new FileNotFoundException($"{Art}/{name}.png is missing");
        }

        static Material Surface(string name, string shader, string slot, Texture picture)
        {
            var path = $"{Materials}/{name}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(Shader.Find($"Ottie Run/{shader}"));
                AssetDatabase.CreateAsset(material, path);
            }
            material.SetTexture(slot, picture);
            EditorUtility.SetDirty(material);
            return material;
        }

        static MeshFilter Part(string name, GameObject root, Material material, int order)
        {
            var part = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            part.transform.SetParent(root.transform, false);
            var look = part.GetComponent<MeshRenderer>();
            look.sharedMaterial = material;
            look.sortingOrder = order;
            look.shadowCastingMode = ShadowCastingMode.Off;
            look.receiveShadows = false;
            look.lightProbeUsage = LightProbeUsage.Off;
            look.reflectionProbeUsage = ReflectionProbeUsage.Off;
            return part.GetComponent<MeshFilter>();
        }
    }
}
