using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UIElements;

namespace OttieRun
{
    /// <summary>
    /// Builds Run.unity from the finished characters and the Blender grove. Run it again after
    /// Art/Tools/pack_grove_game.py has made new files. Tuned settings are kept.
    /// </summary>
    public static class RunSceneBuilder
    {
        const string Scene = "Assets/Scenes/Run.unity";
        const string Settings = "Assets/Settings/RunSettings.asset";
        const string Prefabs = "Assets/Prefabs";
        const string Materials = "Assets/Materials";
        const string Interface = "Assets/UI";
        // As many tiles as can be in view at once, so none is ever made during a run.
        const int Sections = 13;
        const string Grove = "Assets/Grove";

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
            // Writes down the first values of numbers a new phase added, so they can be tuned.
            EditorUtility.SetDirty(settings);
            Paints();
            var (trunk, log, branch, boulder) = (Obstacle("Trunk"), Obstacle("Log"), Obstacle("Branch"), Obstacle("Boulder"));
            var section = Section();
            var ottie = Actor<OttieView>("Ottie", "Ottie Eye", 2);
            // She is longer than he is tall, with her tail behind her.
            var luna = Actor<LunaView>("Luna", "Luna Eye", 2.8f);
            Light();
            var camera = new GameObject("Chase camera", typeof(Camera), typeof(ChaseCamera), typeof(AudioListener))
            {
                tag = "MainCamera",
            };
            var lens = camera.GetComponent<Camera>();
            lens.clearFlags = CameraClearFlags.Skybox;
            lens.nearClipPlane = 0.1f;
            lens.farClipPlane = 180;
            lens.fieldOfView = settings.CameraFieldOfView;
            camera.transform.SetPositionAndRotation(
                new Vector3(0, settings.CameraHeight, -settings.CameraBack),
                Quaternion.Euler(settings.CameraPitch, 0, 0));

            var trail = new GameObject("Trail").AddComponent<TrailView>();
            for (var i = 0; i < Sections; i++)
            {
                var piece = (GameObject)PrefabUtility.InstantiatePrefab(section.gameObject, trail.transform);
                piece.SetActive(false);
            }
            var tiles = System.Array.ConvertAll((Scenery[])System.Enum.GetValues(typeof(Scenery)),
                kind => (Object)Piece($"Tiles/{System.Text.RegularExpressions.Regex.Replace(kind.ToString(), "(\\d)", " $1")}"));
            Set(trail, ("pieces", tiles), ("map", AssetDatabase.LoadAssetAtPath<GroveMap>(Grove + "/Trail light.grove")),
                ("front", Painting("Horizon front")), ("wide", Painting("Horizon wide")), ("section", section));
            var hazards = new GameObject("Hazards").AddComponent<HazardField>();
            Set(hazards, ("trunk", trunk), ("log", log), ("branch", branch), ("boulder", boulder), ("bigLog", BigLog()));
            var pickups = new GameObject("Pickups").AddComponent<PickupField>();
            Set(pickups, ("berry", new Object[] { Plain("berry"), Plain("berry"), Plain("berry") }), ("jar", new Object[] { Plain("jar"), Plain("jar") }),
                ("solid", Surface("Grove pickup", "Grove Pickup")), ("glint", Surface("Grove glint", "Grove Glint")));
            var actor = (GameObject)PrefabUtility.InstantiatePrefab(ottie);

            var chaser = (GameObject)PrefabUtility.InstantiatePrefab(luna);

            var sign = (OpeningSign)PrefabUtility.InstantiatePrefab(OpeningSignBuilder.Build());

            var sound = new GameObject("Sound").AddComponent<RunSound>();
            Set(sound, ("book", SoundBuilder.Build()));

            var game = new GameObject("Run").AddComponent<RunGame>();
            Set(game, ("settings", settings), ("sign", sign), ("ottie", actor.GetComponent<OttieView>()),
                ("luna", chaser.GetComponent<LunaView>()), ("screen", Words()), ("sound", sound),
                ("chase", camera.GetComponent<ChaseCamera>()), ("hazards", hazards), ("pickups", pickups), ("trail", trail),
                ("practice", AssetDatabase.LoadAssetAtPath<TextAsset>("Assets/Traces/Practice.csv")),
                ("states", AssetDatabase.LoadAssetAtPath<UnityEngine.Rendering.GraphicsStateCollection>("Assets/Settings/iPhone.graphicsstate")));
            EditorSceneManager.SaveScene(scene, Scene);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(Scene, true) };
            AssetDatabase.SaveAssets();
        }

        /// <summary>The words and buttons, sized for a 402 point wide iPhone.</summary>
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
            panel.referenceResolution = new Vector2Int(402, 874);
            panel.match = 0;
            EditorUtility.SetDirty(panel);
            var document = new GameObject("Screen").AddComponent<UIDocument>();
            document.panelSettings = panel;
            document.visualTreeAsset = AssetDatabase.LoadAssetAtPath<VisualTreeAsset>(Interface + "/Run.uxml");
            var words = document.gameObject.AddComponent<GameScreen>();
            Set(words, ("letters", Engraving()));
            return words;
        }

        /// <summary>The letters that build_ui_letters.py cut, with where each one sits in the picture.</summary>
        public static Letters Engraving()
        {
            const string path = Interface + "/Letters.asset";
            Drawings();
            var letters = AssetDatabase.LoadAssetAtPath<Letters>(path);
            if (letters == null)
            {
                letters = ScriptableObject.CreateInstance<Letters>();
                AssetDatabase.CreateAsset(letters, path);
            }
            JsonUtility.FromJsonOverwrite(File.ReadAllText(Interface + "/Art/letters.json"), letters);
            letters.picture = AssetDatabase.LoadAssetAtPath<Texture2D>(Interface + "/Art/letters.png");
            EditorUtility.SetDirty(letters);
            return letters;
        }

        /// <summary>Import settings for the signs. They are drawn close to their own size, so no smaller copies.</summary>
        static void Drawings()
        {
            foreach (var path in Directory.GetFiles(Interface + "/Art"))
            {
                if (AssetImporter.GetAtPath(path) is not TextureImporter importer) continue;
                importer.sRGBTexture = true;
                importer.alphaIsTransparency = false;
                importer.npotScale = TextureImporterNPOTScale.None;
                importer.mipmapEnabled = false;
                importer.wrapMode = TextureWrapMode.Clamp;
                importer.filterMode = FilterMode.Bilinear;
                importer.maxTextureSize = 4096;
                importer.textureCompression = TextureImporterCompression.CompressedHQ;
                importer.SetPlatformTextureSettings(new TextureImporterPlatformSettings
                {
                    name = "iPhone", overridden = true, maxTextureSize = 4096,
                    format = TextureImporterFormat.ASTC_4x4, compressionQuality = 100,
                });
                importer.SaveAndReimport();
            }
        }

        static void Light()
        {
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = Color.white;
            // Only its shadows are used. The film's light is baked into the grove, and the shaders
            // of the characters hold its color.
            sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.LookRotation(-FilmSun);
            RenderSettings.sun = sun;
            RenderSettings.ambientMode = AmbientMode.Flat;
            RenderSettings.ambientLight = Color.gray;
            RenderSettings.fog = false;
            RenderSettings.skybox = Surface("Grove sky", "Grove Sky");
        }

        /// <summary>Toward the sun in the Blender grove. GROVE_SUN in GroveLight.hlsl is the same.</summary>
        static readonly Vector3 FilmSun = new Vector3(-0.35374f, 0.80902f, 0.46942f);

        static GrovePiece Piece(string name)
        {
            var piece = AssetDatabase.LoadAssetAtPath<GrovePiece>($"{Grove}/{name}.grove");
            return piece != null ? piece : throw new FileNotFoundException($"{Grove}/{name}.grove is missing. Run Art/Tools/pack_grove_game.py, or export_boulder_game.py for the boulder");
        }

        static Texture2D Painting(string name) => AssetDatabase.LoadAssetAtPath<Texture2D>($"{Grove}/Paint/{name}.png");

        /// <summary>Import settings for the paint. Only the soil's color and the horizon are pictures.</summary>
        static void Paints()
        {
            foreach (var name in new[] { "Earth", "Lean", "Soil", "Moss", "Bark", "Felt", "Horizon front", "Horizon wide" })
            {
                var importer = (TextureImporter)AssetImporter.GetAtPath($"{Grove}/Paint/{name}.png");
                var picture = name is "Earth" || name.StartsWith("Horizon");
                var sky = name.StartsWith("Horizon");
                importer.sRGBTexture = picture;
                importer.alphaIsTransparency = false;
                importer.maxTextureSize = 4096;
                importer.npotScale = TextureImporterNPOTScale.None;
                importer.mipmapEnabled = !sky;
                importer.wrapMode = sky ? TextureWrapMode.Clamp : TextureWrapMode.Repeat;
                importer.filterMode = sky ? FilterMode.Bilinear : FilterMode.Trilinear;
                importer.anisoLevel = sky ? 0 : name is "Earth" or "Lean" or "Soil" ? 8 : 4;
                importer.SetPlatformTextureSettings(new TextureImporterPlatformSettings
                {
                    name = "iPhone", overridden = true, maxTextureSize = 4096,
                    // Fine grain and slow gradients both show the blocks of a coarse format.
                    format = sky || name == "Lean" ? TextureImporterFormat.ASTC_4x4 : TextureImporterFormat.ASTC_5x5,
                    compressionQuality = 100,
                });
                importer.textureCompression = TextureImporterCompression.CompressedHQ;
                importer.SaveAndReimport();
            }
        }

        static Material Surface(string name, string shader, params (string slot, string paint)[] paints)
        {
            var path = $"{Materials}/{name}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(Shader.Find($"Ottie Run/{shader}"));
                AssetDatabase.CreateAsset(material, path);
            }
            foreach (var (slot, paint) in paints) material.SetTexture(slot, Painting(paint));
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>Leaf, plain, bark, cap, bank and trail, for near tiles or for those that fade away.</summary>
        static Material[] Surfaces(bool far)
        {
            var end = far ? " far" : "";
            var moss = ("_Moss", "Moss");
            var set = new[]
            {
                Surface("Grove leaf" + end, "Grove Leaf"),
                Surface("Grove plain" + end, "Grove Solid"),
                Surface("Grove bark" + end, "Grove Solid", ("_Paint", "Bark"), moss),
                Surface("Grove cap" + end, "Grove Solid", ("_Paint", "Felt")),
                Surface("Grove bank" + end, "Grove Bank", moss),
                Surface("Grove trail" + end, "Grove Trail", ("_Earth", "Earth"), ("_Lean", "Lean"), ("_Soil", "Soil"), moss),
            };
            set[2].EnableKeyword("_BARK");
            set[3].EnableKeyword("_FELT");
            if (far) foreach (var material in set) material.EnableKeyword("_GROVE_FAR");
            return set;
        }

        static MeshFilter Layer(string name, Transform parent, params Material[] materials)
        {
            var layer = new GameObject(name, typeof(MeshFilter), typeof(MeshRenderer));
            layer.transform.SetParent(parent, false);
            var look = layer.GetComponent<MeshRenderer>();
            look.sharedMaterials = materials;
            look.shadowCastingMode = ShadowCastingMode.Off;
            look.receiveShadows = false;
            look.lightProbeUsage = LightProbeUsage.Off;
            look.reflectionProbeUsage = ReflectionProbeUsage.Off;
            return layer.GetComponent<MeshFilter>();
        }

        static TrailSection Section()
        {
            var root = new GameObject("Grove section");
            var box = Joint("Box", root.transform, Vector3.zero);
            Material[] near = Surfaces(false), far = Surfaces(true);
            MeshFilter[] Leaves(string name) => System.Array.ConvertAll(new[] { 0, 1, 2, 3 }, i => Layer($"{name} {i}", box, near[0]));
            MeshFilter Solid(string name) => Layer(name, box, near[1], near[2], near[3]);
            var trail = Layer("Trail", box, near[5]);
            trail.GetComponent<Renderer>().receiveShadows = true;
            Set(root.AddComponent<TrailSection>(), ("box", box), ("leaves", Leaves("Leaves")), ("backLeaves", Leaves("Back leaves")),
                ("solid", Solid("Solid")), ("backSolid", Solid("Back solid")), ("bank", Layer("Bank", box, near[4])),
                ("trail", trail), ("beams", Layer("Beams", box, Surface("Grove beam", "Grove Beam"))), ("near", near), ("far", far));
            return SavePrefab(root).GetComponent<TrailSection>();
        }

        static HazardView Obstacle(string name)
        {
            var piece = Piece($"Hazards/{name}");
            var root = new GameObject($"Grove {name.ToLowerInvariant()}");
            // A boulder turns, so it works out its own light. The others all share one surface.
            var rolls = name == "Boulder";
            var look = rolls ? "boulder" : "hazard";
            var shader = rolls ? "Grove Boulder" : "Grove Hazard";
            (string, string)[] paints = { ("_Paint", rolls ? "Felt" : "Bark"), ("_Moss", "Moss") };
            var solid = Surface($"Grove {look}", shader, paints);
            var shape = Layer("Shape", root.transform, solid);
            shape.sharedMesh = piece.levels[0];
            shape.GetComponent<Renderer>().shadowCastingMode = ShadowCastingMode.On;
            var dark = Surface($"Grove under {name.ToLowerInvariant()}", "Grove Under");
            dark.SetTexture("_Under", piece.under);
            // A ball touches the ground at one point, so its patch is faint and it would seem to float.
            dark.SetFloat("_Depth", name == "Boulder" ? 2.5f : 1);
            var under = Layer("Under", root.transform, dark);
            under.sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            under.transform.SetLocalPositionAndRotation(new Vector3(0, 0.004f, 0), Quaternion.Euler(90, 0, 0));
            under.transform.localScale = Vector3.one * piece.underSize;
            Set(root.AddComponent<HazardView>(), ("shape", shape), ("look", shape.GetComponent<Renderer>()),
                ("under", under.GetComponent<Renderer>()), ("solid", solid),
                ("faded", Surface($"Grove {look} faded", $"{shader} Faded", paints)), ("levels", piece.levels),
                ("dust", rolls ? Dust(root.transform) : null));
            return SavePrefab(root).GetComponent<HazardView>();
        }

        /// <summary>One log in pieces. A ramp or a blunt end comes first and the middle repeats.</summary>
        static BigLogView BigLog()
        {
            // Longer than any log at the usual numbers.
            const int pieces = 7;
            GrovePiece ramp = Piece("Hazards/Big log ramp"), blunt = Piece("Hazards/Big log blunt"), middle = Piece("Hazards/Big log middle");
            var root = new GameObject("Grove big log");
            var wood = Surface("Grove big log", "Grove Big Log", ("_Paint", "Bark"), ("_Moss", "Moss"));
            var shapes = new MeshFilter[pieces];
            for (var i = 0; i < pieces; i++)
            {
                shapes[i] = Layer($"Piece {i}", root.transform, wood);
                shapes[i].sharedMesh = (i == 0 ? ramp : middle).levels[0];
                var look = shapes[i].GetComponent<Renderer>();
                (look.shadowCastingMode, look.receiveShadows) = (ShadowCastingMode.On, true);
            }
            Material Dark(string name, GrovePiece piece)
            {
                var dark = Surface($"Grove under {name}", "Grove Under");
                dark.SetTexture("_Under", piece.under);
                return dark;
            }
            Material underRamp = Dark("ramp", ramp), underBlunt = Dark("blunt", blunt);
            var strip = Strip(ramp.underSize, pieces * BigLogView.Piece / 2);
            Renderer Under(string name)
            {
                var patch = Layer(name, root.transform, underBlunt);
                patch.sharedMesh = strip;
                return patch.GetComponent<Renderer>();
            }
            Set(root.AddComponent<BigLogView>(), ("pieces", shapes), ("ramp", ramp.levels), ("blunt", blunt.levels),
                ("middle", middle.levels), ("underNear", Under("Under near")), ("underFar", Under("Under far")),
                ("underRamp", underRamp), ("underBlunt", underBlunt));
            return SavePrefab(root).GetComponent<BigLogView>();
        }

        /// <summary>A strip on the ground along half a big log. The picture on it runs out and its last line goes on.</summary>
        static Mesh Strip(float wide, float length)
        {
            const string path = Grove + "/Log strip.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh == null)
            {
                mesh = new Mesh { name = "Log strip" };
                AssetDatabase.CreateAsset(mesh, path);
            }
            // The picture starts a quarter of its width before the end of the log. export_big_log_game.py has the same.
            var from = -wide / 4;
            var rows = Mathf.CeilToInt(length - from) + 1;
            var (corners, charts, faces) = (new Vector3[rows * 2], new Vector2[rows * 2], new int[(rows - 1) * 6]);
            for (var i = 0; i < rows; i++)
                for (var k = 0; k < 2; k++)
                {
                    corners[2 * i + k] = new Vector3((k - 0.5f) * wide, 0, from + i);
                    charts[2 * i + k] = new Vector2(k, i / wide);
                }
            for (var i = 0; i < rows - 1; i++)
                for (var k = 0; k < 6; k++) faces[6 * i + k] = 2 * i + new[] { 0, 2, 1, 1, 2, 3 }[k];
            mesh.Clear();
            (mesh.vertices, mesh.uv, mesh.triangles) = (corners, charts, faces);
            EditorUtility.SetDirty(mesh);
            return mesh;
        }

        /// <summary>A stand-in for a pickup. Two balls, one on top of the other, with the points of a finished one.</summary>
        static Mesh Plain(string name)
        {
            var path = $"{Grove}/Plain {name}.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh == null) AssetDatabase.CreateAsset(mesh = new Mesh { name = $"Plain {name}" }, path);
            var fruit = name == "berry";
            var (points, faces) = (new System.Collections.Generic.List<(Vector3 at, Vector3 way, Color32 dye, Color32 glow)>(), new System.Collections.Generic.List<int>());
            Ball(Vector3.zero, fruit ? new Vector3(0.17f, 0.20f, 0.17f) : new Vector3(0.28f, 0.27f, 0.28f), fruit ? new Color32(232, 72, 92, 150) : new Color32(240, 170, 60, 150), fruit ? Color.clear : new Color(0.42f, 0.28f, 0.05f));
            Ball(Vector3.up * (fruit ? 0.17f : 0.25f), fruit ? new Vector3(0.14f, 0.05f, 0.14f) : new Vector3(0.25f, 0.12f, 0.25f), fruit ? new Color32(150, 200, 40, 40) : new Color32(150, 90, 50, 20), Color.clear);

            void Ball(Vector3 middle, Vector3 size, Color32 dye, Color glow)
            {
                const int rows = 8, sides = 12;
                var from = points.Count;
                for (var i = 0; i <= rows; i++)
                    for (var k = 0; k < sides; k++)
                    {
                        float up = Mathf.PI * i / rows, around = 2 * Mathf.PI * k / sides;
                        var way = new Vector3(Mathf.Sin(up) * Mathf.Cos(around), Mathf.Cos(up), Mathf.Sin(up) * Mathf.Sin(around));
                        glow.a = 1;
                        points.Add((middle + Vector3.Scale(way, size), way, dye, glow));
                        if (i < rows)
                            foreach (var (row, side) in new[] { (0, 0), (1, 0), (0, 1), (0, 1), (1, 0), (1, 1) }) faces.Add(from + (i + row) * sides + (k + side) % sides);
                    }
            }

            mesh.Clear();
            mesh.vertices = points.ConvertAll(p => p.at).ToArray();
            mesh.colors32 = points.ConvertAll(p => p.dye).ToArray();
            mesh.SetUVs(0, points.ConvertAll(p => new Vector4(p.way.x, p.way.y, p.way.z, 1) * 0.5f + new Vector4(0.5f, 0.5f, 0.5f, 0.5f)));
            mesh.SetUVs(2, points.ConvertAll(p => (Vector4)(Color)p.glow));
            mesh.triangles = faces.ToArray();
            EditorUtility.SetDirty(mesh);
            return mesh;
        }

        /// <summary>One square for each puff. The shader makes them face the camera and moves them.</summary>
        static Renderer Dust(Transform parent)
        {
            const int puffs = 14;
            const string path = Grove + "/Dust.asset";
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (mesh == null)
            {
                mesh = new Mesh { name = "Dust" };
                AssetDatabase.CreateAsset(mesh, path);
            }
            var corners = new Vector3[puffs * 4];
            var faces = new int[puffs * 6];
            for (var i = 0; i < puffs; i++)
            {
                for (var k = 0; k < 4; k++) corners[4 * i + k] = new Vector3(k % 2 * 2 - 1, k / 2 * 2 - 1, i);
                for (var k = 0; k < 6; k++) faces[6 * i + k] = 4 * i + new[] { 0, 2, 1, 1, 2, 3 }[k];
            }
            mesh.Clear();
            (mesh.vertices, mesh.triangles) = (corners, faces);
            // The corners are not places, so it is told where the dust is.
            mesh.bounds = new Bounds(new Vector3(0, 0.5f, 1.2f), new Vector3(3, 1.4f, 3.4f));
            EditorUtility.SetDirty(mesh);
            var dust = Layer("Dust", parent, Surface("Grove dust", "Grove Dust"));
            dust.sharedMesh = mesh;
            return dust.GetComponent<Renderer>();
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
            Texture2D Picture(string part, int size, int stretch)
            {
                var picture = $"{characters}/{name}/{name}-{part}.png";
                var import = (TextureImporter)AssetImporter.GetAtPath(picture);
                // Small blocks keep the dark coats free of colored squares.
                var sharp = import.GetPlatformTextureSettings("iPhone");
                var blocky = part != "iris" && (sharp.format, sharp.maxTextureSize) != (TextureImporterFormat.ASTC_4x4, size);
                if (import.wrapMode != TextureWrapMode.Clamp || import.anisoLevel != stretch || blocky)
                {
                    if (blocky)
                        foreach (var (device, format) in new[]
                        {
                            ("iPhone", TextureImporterFormat.ASTC_4x4), ("Standalone", TextureImporterFormat.BC7),
                        })
                            import.SetPlatformTextureSettings(new TextureImporterPlatformSettings
                                { name = device, overridden = true, maxTextureSize = size, format = format });
                    (import.wrapMode, import.anisoLevel, import.maxTextureSize) = (TextureWrapMode.Clamp, stretch, size);
                    // The coat blends between its smaller sizes, so no line shows where one takes over.
                    if (part != "iris") import.filterMode = FilterMode.Trilinear;
                    import.SaveAndReimport();
                }
                return AssetDatabase.LoadAssetAtPath<Texture2D>(picture);
            }
            data.iris = Picture("iris", 1024, 4);
            data.nearCoat = Picture("near-coat", 2048, 2);
            data.farCoat = Picture("far-coat", 1024, 2);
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

        static GameObject SavePrefab(GameObject root)
        {
            var saved = PrefabUtility.SaveAsPrefabAsset(root, $"{Prefabs}/{root.name}.prefab");
            Object.DestroyImmediate(root);
            return saved;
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
                else field.objectReferenceValue = (Object)value;
            }
            data.ApplyModifiedPropertiesWithoutUndo();
        }
    }
}
