using System;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// Copies the finished clips from Art/Sound, sets how the iPhone stores them, and lists them in the
    /// SoundBook by name. The scene keeps the book, so running this alone is enough after a clip changes.
    /// </summary>
    public static class SoundBuilder
    {
        const string From = "../Art/Sound", To = "Assets/Sound", Book = To + "/Sound book.asset";
        static readonly string[] Folders = { "Tune", "Stings", "Effects" };

        [MenuItem("Ottie Run/Rebuild Sound Book")]
        public static SoundBook Build()
        {
            Directory.CreateDirectory(To);
            var files = Folders.SelectMany(folder => Directory.GetFiles($"{From}/{folder}", "*.wav")).ToArray();
            foreach (var file in files) File.WriteAllBytes($"{To}/{Path.GetFileName(file)}", TwoSided(file));
            var names = files.Select(Path.GetFileName).ToHashSet();
            foreach (var old in Directory.GetFiles(To, "*.wav"))
                if (!names.Contains(Path.GetFileName(old))) AssetDatabase.DeleteAsset($"{To}/{Path.GetFileName(old)}");
            AssetDatabase.Refresh();
            Link();
            foreach (var name in names) Store($"{To}/{name}");

            var book = AssetDatabase.LoadAssetAtPath<SoundBook>(Book);
            if (book == null)
            {
                book = ScriptableObject.CreateInstance<SoundBook>();
                AssetDatabase.CreateAsset(book, Book);
            }
            (book.calm, book.chase, book.pace, book.forest, book.boulder, book.fireflies, book.water) =
                (One("calm"), One("chase"), One("pace"), One("forest"), One("boulder"), One("fireflies"), One("water"));
            book.pages = Enum.GetNames(typeof(Noise)).Select(noise => new SoundBook.Page { noise = noise, clips = Named(noise) }).ToArray();
            EditorUtility.SetDirty(book);
            AssetDatabase.SaveAssets();
            return book;
        }

        /// <summary>
        /// Unity plays a clip with one channel 3 dB softer than one with two. The tunes have two, so the small
        /// sounds get a second one here, and everything is as loud against the rest as it was in the preview.
        /// </summary>
        static byte[] TwoSided(string path)
        {
            var bytes = File.ReadAllBytes(path);
            int At(string name)
            {
                for (var i = 12; i + 8 <= bytes.Length; i += 8 + (BitConverter.ToInt32(bytes, i + 4) + 1) / 2 * 2)
                    if (System.Text.Encoding.ASCII.GetString(bytes, i, 4) == name) return i + 8;
                throw new InvalidDataException($"{path} has no {name}");
            }
            int format = At("fmt "), data = At("data"), size = BitConverter.ToInt32(bytes, data - 4);
            var rate = BitConverter.ToInt32(bytes, format + 4);
            if (BitConverter.ToInt16(bytes, format + 14) != 16) throw new InvalidDataException($"{path} is not 16 bits");
            if (BitConverter.ToInt16(bytes, format + 2) == 2) return bytes;
            using var stream = new MemoryStream();
            using var wave = new BinaryWriter(stream);
            wave.Write("RIFF".ToCharArray());
            wave.Write(36 + 2 * size);
            wave.Write("WAVEfmt ".ToCharArray());
            wave.Write(16);
            wave.Write((short)1);
            wave.Write((short)2);
            wave.Write(rate);
            wave.Write(rate * 4);
            wave.Write((short)4);
            wave.Write((short)16);
            wave.Write("data".ToCharArray());
            wave.Write(2 * size);
            for (var i = data; i < data + size; i += 2)
                for (var side = 0; side < 2; side++) wave.Write(bytes, i, 2);
            return stream.ToArray();
        }

        /// <summary>Xcode only links Apple's vibration framework when the plugin asks for it.</summary>
        static void Link()
        {
            var plugin = (PluginImporter)AssetImporter.GetAtPath("Assets/Plugins/iOS/Buzz.mm");
            if (plugin.GetPlatformData(BuildTarget.iOS, "FrameworkDependencies") == "CoreHaptics;") return;
            plugin.SetCompatibleWithAnyPlatform(false);
            plugin.SetCompatibleWithPlatform(BuildTarget.iOS, true);
            plugin.SetPlatformData(BuildTarget.iOS, "FrameworkDependencies", "CoreHaptics;");
            plugin.SaveAndReimport();
        }

        /// <summary>HitWood is hit-wood.wav, or hit-wood-1.wav, hit-wood-2.wav and so on.</summary>
        static AudioClip[] Named(string noise)
        {
            var file = Regex.Replace(noise, "(?<!^)([A-Z])", "-$1").ToLowerInvariant();
            var clips = Directory.GetFiles(To, "*.wav").Select(Path.GetFileNameWithoutExtension)
                .Where(name => Regex.IsMatch(name, $"^{file}(-[0-9]+)?$")).OrderBy(name => name, StringComparer.Ordinal)
                .Select(One).ToArray();
            return clips.Length > 0 ? clips : throw new FileNotFoundException($"No {file}.wav or {file}-1.wav in Art/Sound");
        }

        static AudioClip One(string name)
        {
            var clip = AssetDatabase.LoadAssetAtPath<AudioClip>($"{To}/{name}.wav");
            return clip != null ? clip : throw new FileNotFoundException($"{To}/{name}.wav is missing");
        }

        /// <summary>
        /// Everything loads in the background behind the loading picture and waits unpacked in memory, so a sound
        /// costs a run nothing. The long loops are packed on disk. The short sounds are plain, to start at once.
        /// </summary>
        static void Store(string path)
        {
            var importer = (AudioImporter)AssetImporter.GetAtPath(path);
            var longer = new FileInfo(path).Length > 1 << 20;
            var wanted = new AudioImporterSampleSettings
            {
                loadType = AudioClipLoadType.DecompressOnLoad,
                compressionFormat = longer ? AudioCompressionFormat.Vorbis : AudioCompressionFormat.PCM,
                quality = 0.7f,
                sampleRateSetting = AudioSampleRateSetting.PreserveSampleRate,
                preloadAudioData = true,
            };
            if (importer.loadInBackground && !importer.ambisonic && importer.defaultSampleSettings.Equals(wanted)) return;
            importer.loadInBackground = true;
            importer.defaultSampleSettings = wanted;
            importer.SaveAndReimport();
        }
    }
}
