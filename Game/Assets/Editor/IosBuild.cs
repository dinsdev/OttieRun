using System;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace OttieRun
{
    /// <summary>Project settings and Xcode exports. Signing is passed to xcodebuild, never saved here.</summary>
    public static class IosBuild
    {
        /// <summary>One-time setup, kept so the choices can be read and repeated.</summary>
        public static void Configure()
        {
            PlayerSettings.companyName = "Dinesh Dawonauth";
            PlayerSettings.productName = "Ottie Run";
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.iOS, "com.dind.ottierun");
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Standalone, "com.dind.ottierun");
            PlayerSettings.defaultInterfaceOrientation = UIOrientation.Portrait;
            PlayerSettings.allowedAutorotateToPortraitUpsideDown = false;
            PlayerSettings.allowedAutorotateToLandscapeLeft = false;
            PlayerSettings.allowedAutorotateToLandscapeRight = false;
            PlayerSettings.iOS.targetDevice = iOSTargetDevice.iPhoneOnly;
            PlayerSettings.iOS.appleEnableAutomaticSigning = true;
            // One swipe down or up should reach the game before Control Center or Home.
            PlayerSettings.iOS.deferSystemGesturesMode =
                UnityEngine.iOS.SystemGestureDeferMode.All;
            PlayerSettings.SplashScreen.show = false;
            var phone = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>("Assets/Settings/Mobile_RPAsset.asset");
            phone.renderScale = 1;
            phone.msaaSampleCount = 4;
            phone.shadowDistance = 40;
            // Half of the map covers the ten meters around the characters.
            phone.shadowCascadeCount = 2;
            phone.cascade2Split = 0.25f;
            var saved = new SerializedObject(phone);
            saved.FindProperty("m_MainLightShadowmapResolution").intValue = 2048;
            // The edge of a hand or a wire rim needs softening, or it shows the squares of the map.
            saved.FindProperty("m_SoftShadowsSupported").boolValue = true;
            saved.FindProperty("m_SoftShadowQuality").intValue = (int)SoftShadowQuality.Low;
            saved.ApplyModifiedPropertiesWithoutUndo();
            EditorUtility.SetDirty(phone);
            RunSceneBuilder.Build();
            AssetDatabase.SaveAssets();
        }

        public static void Device() => Export(iOSSdkVersion.DeviceSDK, "Builds/Device");
        public static void Simulator() => Export(iOSSdkVersion.SimulatorSDK, "Builds/Simulator");

        /// <summary>
        /// A Mac app for comparing the graphics cost of two versions while no phone is at hand.
        /// Its times are not phone times.
        /// </summary>
        public static void Mac()
        {
            // The iPhone's quality level is normally left out of Mac apps.
            var mobile = Array.IndexOf(QualitySettings.names, "Mobile");
            QualitySettings.TryIncludePlatformAt("Standalone", mobile, out _);
            try
            {
                var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
                {
                    scenes = new[] { "Assets/Scenes/Run.unity" },
                    locationPathName = "Builds/Mac/OttieRun.app",
                    target = BuildTarget.StandaloneOSX,
                });
                if (report.summary.result != BuildResult.Succeeded)
                    throw new Exception($"Build {report.summary.result}, {report.summary.totalErrors} errors");
            }
            finally
            {
                QualitySettings.TryExcludePlatformAt("Standalone", mobile, out _);
                AssetDatabase.SaveAssets();
            }
        }

        static void Export(iOSSdkVersion sdk, string folder)
        {
            var before = PlayerSettings.iOS.sdkVersion;
            PlayerSettings.iOS.sdkVersion = sdk;
            try
            {
                var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
                {
                    scenes = new[] { "Assets/Scenes/Run.unity" },
                    locationPathName = folder,
                    target = BuildTarget.iOS,
                });
                if (report.summary.result != BuildResult.Succeeded)
                    throw new Exception($"Build {report.summary.result}, {report.summary.totalErrors} errors");
            }
            finally
            {
                PlayerSettings.iOS.sdkVersion = before;
            }
        }
    }
}
