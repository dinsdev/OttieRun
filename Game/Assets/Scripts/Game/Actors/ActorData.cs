using System;
using System.Linq;
using UnityEngine;

namespace OttieRun
{
    /// <summary>
    /// One finished character, straight from Blender. The files hold the meshes, hairs and baked
    /// motion in Blender's own space and in meters, so nothing is resampled or rescaled on import.
    /// </summary>
    [CreateAssetMenu(menuName = "Ottie Run/Actor")]
    public sealed class ActorData : ScriptableObject
    {
        public TextAsset about, motion, near, far, tone;
        public Texture2D iris, nearCoat, farCoat;

        ActorInfo info;
        public ActorInfo Info => info ??= ActorInfo.Read(about.text);
    }

    [Serializable]
    public sealed class Clip
    {
        public string name;
        public int start, frames;
        public bool loop;
    }

    /// <summary>What Blender wrote about the character. Lists of points are three numbers each.</summary>
    [Serializable]
    public sealed class ActorInfo
    {
        public string name;
        public int influences, linear, velvet;
        public string[] bones, shapes;
        public int[] parents, mirrorBones, mirrorShapes;
        public float[] heads, turns;
        public Clip[] clips;
        public float[] low, high;
        public int head, hips;
        public float[] hipsAt, feetAt;
        public int[] feet, gaze, blink;
        // The eyes, in the resting head.
        public float[] ball, radii, iris;
        public float irisRadius;

        public static ActorInfo Read(string text)
        {
            var info = JsonUtility.FromJson<ActorInfo>(text);
            for (var i = 0; i < info.bones.Length; i++)
                if (info.parents[i] >= i) throw new FormatException($"{info.bones[i]} comes before its parent");
            return info;
        }

        public Clip Clip(string name) =>
            clips.FirstOrDefault(c => c.name == name) ?? throw new ArgumentException($"{this.name} has no {name}");
        public int Bone(string name) => Array.IndexOf(bones, name) is var i and >= 0
            ? i : throw new ArgumentException($"{this.name} has no {name}");
        public static Vector3 Point(float[] list, int i = 0) => new Vector3(list[i * 3], list[i * 3 + 1], list[i * 3 + 2]);
    }
}
