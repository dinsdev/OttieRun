using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UIElements;

namespace OttieRun
{
    /// <summary>
    /// Builds Run.unity with the finished characters and a stand-in forest at the Blender sizes. Run it
    /// again after changing a visible size in RunSettings. Tuned settings are kept.
    /// </summary>
    public static class RunSceneBuilder
    {
        const string Scene = "Assets/Scenes/Run.unity";
        const string Settings = "Assets/Settings/RunSettings.asset";
        const string Prefabs = "Assets/Prefabs";
        const string Materials = "Assets/Materials";
        const string Interface = "Assets/UI";
        const int Sections = 11;
        static readonly Color Haze = Rgb(0xBFE0D2);

        static Material bark, wood, moss, leaf, fringe, soil, rut, patch, cap, stalk;

        [MenuItem("Ottie Run/Rebuild Run Scene")]
        public static void Build()
        {
            foreach (var folder in new[] { "Assets/Scenes", Prefabs, Materials }) Directory.CreateDirectory(folder);
            var settings = AssetDatabase.LoadAssetAtPath<RunSettings>(Settings);
            if (settings == null)
            {
                settings = ScriptableObject.CreateInstance<RunSettings>();
                AssetDatabase.CreateAsset(settings, Settings);
            }
            // Opening a new scene unloads assets nothing uses yet, so it comes first.
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            settings = AssetDatabase.LoadAssetAtPath<RunSettings>(Settings);
            MakeMaterials();
            var trunk = Trunk(settings.Move.Trunk);
            var log = Log(settings.Move.Log);
            var branch = Branch(settings.Move.Branch);
            var glade = Section(Scenery.Glade);
            var roots = Section(Scenery.Roots);
            var ottie = Actor<OttieView>("Ottie", "Ottie Eye", 2);
            // She is longer than he is tall, with her tail behind her.
            var luna = Actor<LunaView>("Luna", "Luna Eye", 2.8f);
            Light();
            var camera = new GameObject("Chase camera", typeof(Camera), typeof(ChaseCamera), typeof(AudioListener))
            {
                tag = "MainCamera",
            };
            var lens = camera.GetComponent<Camera>();
            lens.clearFlags = CameraClearFlags.SolidColor;
            lens.backgroundColor = Haze;
            lens.nearClipPlane = 0.1f;
            lens.farClipPlane = 160;
            lens.fieldOfView = settings.CameraFieldOfView;
            camera.transform.SetPositionAndRotation(
                new Vector3(0, settings.CameraHeight, -settings.CameraBack),
                Quaternion.Euler(settings.CameraPitch, 0, 0));

            var trail = new GameObject("Trail").AddComponent<TrailView>();
            for (var i = 0; i < Sections; i++)
            {
                var piece = (GameObject)PrefabUtility.InstantiatePrefab(glade.gameObject, trail.transform);
                piece.transform.localPosition = new Vector3(0, 0, (i - 1) * (float)TrailView.Section);
            }
            Set(trail, ("glade", glade), ("roots", roots));
            var hazards = new GameObject("Hazards").AddComponent<HazardField>();
            Set(hazards, ("trunk", trunk), ("log", log), ("branch", branch));
            var actor = (GameObject)PrefabUtility.InstantiatePrefab(ottie);

            var chaser = (GameObject)PrefabUtility.InstantiatePrefab(luna);

            var game = new GameObject("Run").AddComponent<RunGame>();
            Set(game, ("settings", settings), ("ottie", actor.GetComponent<OttieView>()),
                ("luna", chaser.GetComponent<LunaView>()), ("screen", Words()),
                ("chase", camera.GetComponent<ChaseCamera>()), ("hazards", hazards), ("trail", trail),
                ("practice", AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Traces/Practice.csv")));
            EditorSceneManager.SaveScene(scene, Scene);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(Scene, true) };
            AssetDatabase.SaveAssets();
        }

        /// <summary>The words and buttons, sized for a 390 point wide iPhone.</summary>
        static GameScreen Words()
        {
            const string path = Interface + "/RunPanel.asset";
            var panel = AssetDatabase.LoadAssetAtPath<PanelSettings>(path);
            if (panel == null)
            {
                panel = ScriptableObject.CreateInstance<PanelSettings>();
                AssetDatabase.CreateAsset(panel, path);
            }
            panel.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>(Interface + "/Run.tss");
            panel.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            panel.screenMatchMode = PanelScreenMatchMode.MatchWidthOrHeight;
            panel.referenceResolution = new Vector2Int(390, 844);
            panel.match = 0;
            EditorUtility.SetDirty(panel);
            var document = new GameObject("Screen").AddComponent<UIDocument>();
            document.panelSettings = panel;
            document.visualTreeAsset = AssetDatabase.LoadAssetAtPath<VisualTreeAsset>(Interface + "/Run.uxml");
            return document.gameObject.AddComponent<GameScreen>();
        }

        static void Light()
        {
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = Rgb(0xFFF0CC);
            sun.intensity = 1.05f;
            sun.shadows = LightShadows.Hard;
            sun.shadowStrength = 0.55f;
            sun.transform.rotation = Quaternion.Euler(52, 38, 0);
            RenderSettings.sun = sun;
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = Rgb(0xBFD9E6);
            RenderSettings.ambientEquatorColor = Rgb(0x9DB08A);
            RenderSettings.ambientGroundColor = Rgb(0x7A6A4A);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = Haze;
            RenderSettings.fogStartDistance = 45;
            RenderSettings.fogEndDistance = HazardField.Ahead;
        }

        static void MakeMaterials()
        {
            bark = Paint("Bark", 0x5A3A22);
            wood = Paint("Cut wood", 0xF2CE86);
            moss = Paint("Moss", 0x4E9A33);
            leaf = Paint("Leaf", 0x7CC93A);
            fringe = Paint("Leaf fringe", 0xC9E04A);
            soil = Paint("Honey soil", 0xDDA24E);
            rut = Paint("Rut", 0xA36A30);
            patch = Paint("Soil patch", 0xCD9142);
            cap = Paint("Red cap", 0xC9302A);
            stalk = Paint("Stalk", 0xF1E2BE);
        }

        static HazardView Trunk(HazardSize s)
        {
            float w = (float)s.Width, d = (float)s.Depth, h = (float)s.Height;
            var root = new GameObject("Trunk");
            Shape(root, PrimitiveType.Cylinder, bark, new Vector3(0, h * 0.41f, 0), new Vector3(w * 0.76f, h * 0.41f, d * 0.8f));
            Shape(root, PrimitiveType.Cylinder, wood, new Vector3(0, h * 0.5f, 0), new Vector3(w * 0.6f, h * 0.5f, d * 0.62f));
            Shape(root, PrimitiveType.Cylinder, moss, new Vector3(0, 0.12f, 0), new Vector3(w, 0.12f, d));
            Shape(root, PrimitiveType.Cylinder, wood, new Vector3(w * 0.1f, h * 0.5f, -d * 0.38f),
                new Vector3(0.24f, 0.06f, 0.24f), Quaternion.Euler(90, 0, 0));
            return Save(root);
        }

        static HazardView Log(HazardSize s)
        {
            float w = (float)s.Width, d = (float)s.Depth, h = (float)s.Height;
            var root = new GameObject("Log");
            var along = Quaternion.Euler(0, 0, 90);
            var middle = new Vector3(0, h / 2, 0);
            Shape(root, PrimitiveType.Cylinder, bark, middle, new Vector3(h * 0.94f, w / 2 - 0.05f, d * 0.94f), along);
            foreach (var side in new[] { -1, 1 })
                Shape(root, PrimitiveType.Cylinder, wood, middle + new Vector3(side * (w / 2 - 0.12f), 0, 0),
                    new Vector3(h, 0.12f, d), along);
            return Save(root);
        }

        static HazardView Branch(HazardSize s)
        {
            float w = (float)s.Width, d = (float)s.Depth, h = (float)s.Height, open = (float)s.SolidBottom;
            const float stem = 0.15f, opening = 1.59f;
            var root = new GameObject("Branch");
            foreach (var side in new[] { -1, 1 })
                Shape(root, PrimitiveType.Cylinder, bark, new Vector3(side * (opening + stem) / 2, (open + 0.3f) / 2, 0),
                    new Vector3(stem, (open + 0.3f) / 2, stem));
            Shape(root, PrimitiveType.Sphere, leaf, new Vector3(0, (open + h) / 2 + 0.06f, 0),
                new Vector3(w, h - open - 0.12f, d));
            Shape(root, PrimitiveType.Cube, fringe, new Vector3(0, open + 0.1f, -d * 0.2f), new Vector3(w * 0.86f, 0.2f, d * 0.5f));
            Shape(root, PrimitiveType.Cylinder, bark, new Vector3(0, open + 0.3f, -d * 0.42f),
                new Vector3(0.15f, w * 0.46f, 0.15f), Quaternion.Euler(0, 0, 90));
            return Save(root);
        }

        static TrailSection Section(Scenery kind)
        {
            const float length = (float)TrailView.Section;
            var root = new GameObject($"{kind} section");
            Shape(root, PrimitiveType.Cube, soil, new Vector3(0, -0.1f, length / 2), new Vector3(6, 0.2f, length));
            foreach (var side in new[] { -1, 1 })
            {
                Shape(root, PrimitiveType.Cube, rut, new Vector3(side, 0.002f, length / 2), new Vector3(0.12f, 0.01f, length));
                Shape(root, PrimitiveType.Cube, moss, new Vector3(side * 5.7f, 0.02f, length / 2),
                    new Vector3(5.4f, 0.9f, length), Quaternion.Euler(0, 0, side * 9));
                Shape(root, PrimitiveType.Cube, moss, new Vector3(side * 14, 0.4f, length / 2), new Vector3(12, 2, length));
                if (kind == Scenery.Roots) continue;
                // Offset sides so the trail does not pass in matching pairs.
                var tree = side < 0 ? 3f : 10.5f;
                Shape(root, PrimitiveType.Cylinder, bark, new Vector3(side * 7.6f, 2.4f, tree), new Vector3(0.8f, 2.6f, 0.8f));
                Shape(root, PrimitiveType.Sphere, leaf, new Vector3(side * 7.8f, 6, tree), new Vector3(5, 4.4f, 5));
                var mushroom = side < 0 ? 11f : 4f;
                Shape(root, PrimitiveType.Cylinder, stalk, new Vector3(side * 5.2f, 1.3f, mushroom), new Vector3(0.45f, 1, 0.45f));
                Shape(root, PrimitiveType.Sphere, cap, new Vector3(side * 5.2f, 2.4f, mushroom), new Vector3(2, 1.1f, 2));
            }
            if (kind == Scenery.Roots)
                foreach (var at in new[] { 4f, 12f }) Arch(root, at);
            for (var i = 0; i < 4; i++)
                Shape(root, PrimitiveType.Cylinder, patch, new Vector3(i % 2 == 0 ? -1.9f : 1.7f, 0.001f, i * 4 + 1.5f),
                    new Vector3(1.3f, 0.004f, 0.6f));
            Set(root.AddComponent<TrailSection>(), ("kind", kind));
            return SavePrefab(root).GetComponent<TrailSection>();
        }

        /// <summary>
        /// A root over the trail. The Blender grove keeps everything 3.05 m from the center and
        /// arches 4.17 m up, so hazards and Ottie stay in view.
        /// </summary>
        static void Arch(GameObject root, float at)
        {
            const float wide = 4.3f, tall = 5.2f, thick = 0.8f;
            const int pieces = 9;
            Vector3 Point(int i)
            {
                var turn = Mathf.PI * i / pieces;
                return new Vector3(Mathf.Cos(turn) * wide, Mathf.Sin(turn) * tall, at);
            }
            for (var i = 0; i < pieces; i++)
            {
                Vector3 from = Point(i), to = Point(i + 1);
                Shape(root, PrimitiveType.Capsule, bark, (from + to) / 2,
                    new Vector3(thick, (to - from).magnitude / 2 + 0.3f, thick), Quaternion.FromToRotation(Vector3.up, to - from));
            }
        }

        /// <summary>A finished character. Its files come from Art/Tools and are never edited here.</summary>
        static GameObject Actor<T>(string name, string eye, float shadowBox) where T : MonoBehaviour
        {
            const string characters = "Assets/Characters";
            TextAsset File(string part) =>
                AssetDatabase.LoadAssetAtPath<TextAsset>($"{characters}/{part}");
            var path = $"{characters}/{name}/{name}.asset";
            var data = AssetDatabase.LoadAssetAtPath<ActorData>(path);
            if (data == null)
            {
                data = ScriptableObject.CreateInstance<ActorData>();
                AssetDatabase.CreateAsset(data, path);
            }
            data.about = File($"{name}/{name}.json");
            data.motion = File($"{name}/{name}-motion.bytes");
            data.near = File($"{name}/{name}-near.bytes");
            data.far = File($"{name}/{name}-far.bytes");
            data.tone = File($"{name}/{name}-tone.bytes");
            data.strands = File("Shared/Strands.bytes");
            var eyes = (TextureImporter)AssetImporter.GetAtPath($"{characters}/{name}/{name}-iris.png");
            if (eyes.wrapMode != TextureWrapMode.Clamp)
            {
                (eyes.wrapMode, eyes.anisoLevel, eyes.maxTextureSize) = (TextureWrapMode.Clamp, 4, 1024);
                eyes.SaveAndReimport();
            }
            data.iris = AssetDatabase.LoadAssetAtPath<Texture2D>($"{characters}/{name}/{name}-iris.png");
            EditorUtility.SetDirty(data);

            Material Look(string part, string shader)
            {
                var place = $"{Materials}/{part}.mat";
                var material = AssetDatabase.LoadAssetAtPath<Material>(place);
                if (material != null) return material;
                material = new Material(Shader.Find($"Ottie Run/{shader}"));
                AssetDatabase.CreateAsset(material, place);
                return material;
            }
            var shells = new Material[4];
            for (var i = 0; i < shells.Length; i++)
            {
                shells[i] = Look($"Fur {i}", "Actor Fur");
                shells[i].SetFloat("_Layer", i);
                // One layer is enough for the shadow on the trail.
                shells[i].SetShaderPassEnabled("ShadowCaster", i == 0);
            }
            var root = new GameObject(name);
            var body = Joint("Body", root.transform, Vector3.zero).gameObject.AddComponent<ActorBody>();
            Set(body, ("data", data), ("solid", Look("Painted", "Actor Solid")), ("eyes", Look(eye, eye)),
                ("hairs", Look("Hairs", "Actor Hair")), ("fur", shells), ("shadowBox", shadowBox),
                ("poser", AssetDatabase.LoadAssetAtPath<ComputeShader>("Assets/Shaders/ActorPose.compute")));
            Set(root.AddComponent<T>(), ("body", body));
            return SavePrefab(root);
        }

        static Transform Joint(string name, Transform parent, Vector3 at)
        {
            var joint = new GameObject(name).transform;
            joint.SetParent(parent, false);
            joint.localPosition = at;
            return joint;
        }

        static Renderer Shape(GameObject root, PrimitiveType type, Material material, Vector3 at, Vector3 size,
            Quaternion? turn = null)
        {
            var part = GameObject.CreatePrimitive(type);
            part.name = material.name;
            Object.DestroyImmediate(part.GetComponent<Collider>());
            part.transform.SetParent(root.transform, false);
            part.transform.SetLocalPositionAndRotation(at, turn ?? Quaternion.identity);
            part.transform.localScale = size;
            var look = part.GetComponent<Renderer>();
            look.sharedMaterial = material;
            return look;
        }

        static HazardView Save(GameObject root)
        {
            var view = root.AddComponent<HazardView>();
            var parts = root.GetComponentsInChildren<Renderer>();
            var solid = System.Array.ConvertAll(parts, p => (Object)p.sharedMaterial);
            var faded = System.Array.ConvertAll(parts, p => (Object)Faded(p.sharedMaterial));
            Set(view, ("parts", parts), ("solid", solid), ("faded", faded));
            return SavePrefab(root).GetComponent<HazardView>();
        }

        static GameObject SavePrefab(GameObject root)
        {
            var saved = PrefabUtility.SaveAsPrefabAsset(root, $"{Prefabs}/{root.name}.prefab");
            Object.DestroyImmediate(root);
            return saved;
        }

        static Material Paint(string name, int rgb)
        {
            var material = Asset(name);
            material.color = Rgb(rgb);
            material.SetFloat("_Smoothness", 0.05f);
            material.enableInstancing = true;
            return material;
        }

        static Material Faded(Material from)
        {
            var material = Asset($"{from.name} faded");
            material.color = from.color;
            material.SetFloat("_Smoothness", 0.05f);
            material.SetFloat("_Surface", 1);
            // Plain alpha. Otherwise URP switches the blend when it next opens the material.
            material.SetFloat("_BlendModePreserveSpecular", 0);
            material.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            material.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            material.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
            material.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
            material.SetFloat("_ZWrite", 0);
            material.DisableKeyword("_ALPHAPREMULTIPLY_ON");
            material.SetOverrideTag("RenderType", "Transparent");
            material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            material.SetShaderPassEnabled("DepthOnly", false);
            material.SetShaderPassEnabled("ShadowCaster", false);
            material.renderQueue = (int)RenderQueue.Transparent;
            return material;
        }

        static Material Asset(string name)
        {
            var path = $"{Materials}/{name}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material != null) return material;
            material = new Material(Shader.Find("Universal Render Pipeline/Simple Lit"));
            AssetDatabase.CreateAsset(material, path);
            return material;
        }

        static void Set(Object target, params (string name, object value)[] fields)
        {
            var data = new SerializedObject(target);
            foreach (var (name, value) in fields)
            {
                var field = data.FindProperty(name);
                if (value is Object[] list)
                {
                    field.arraySize = list.Length;
                    for (var i = 0; i < list.Length; i++) field.GetArrayElementAtIndex(i).objectReferenceValue = list[i];
                }
                else if (value is float number) field.floatValue = number;
                else if (value is Scenery kind) field.enumValueIndex = (int)kind;
                else field.objectReferenceValue = (Object)value;
            }
            data.ApplyModifiedPropertiesWithoutUndo();
        }

        static Color Rgb(int hex) => new Color32((byte)(hex >> 16), (byte)(hex >> 8), (byte)hex, 255);
    }
}
