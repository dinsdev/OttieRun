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
            // Our own splash. IosLaunch adds its picture. Only the path has no public setting.
            PlayerSettings.iOS.SetiPhoneLaunchScreenType(iOSLaunchScreenType.CustomStoryboard);
            var player = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
            player.FindProperty("iOSLaunchScreenCustomStoryboardPath").stringValue = "iOS/Launch.storyboard";
            player.ApplyModifiedPropertiesWithoutUndo();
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
        /// <summary>Unity records shader states only in a development build. See OTTIE_STATES in DeviceCheck.</summary>
        public static void Recorder() => Export(iOSSdkVersion.DeviceSDK, "Builds/Recorder", BuildOptions.Development);

        /// <summary>
        /// Lets the screen run at 120 frames a second. At 60 the phone slows its graphics chip until
        /// the work just fits, which hides what a change costs. Only for OTTIE_FPS in DeviceCheck.
        /// </summary>
        public static void Timing()
        {
            void Fast(bool on)
            {
                var player = new SerializedObject(Unsupported.GetSerializedAssetInterfaceSingleton("PlayerSettings"));
                player.FindProperty("appleEnableProMotion").boolValue = on;
                player.ApplyModifiedPropertiesWithoutUndo();
            }
            Fast(true);
            try { Export(iOSSdkVersion.DeviceSDK, "Builds/Timing"); }
            finally { Fast(false); }
        }

        static void Export(iOSSdkVersion sdk, string folder, BuildOptions options = BuildOptions.None)
        {
            // A letters picture that changed since the last scene build would scramble every word.
            RunSceneBuilder.Engraving();
            AssetDatabase.SaveAssets();
            var before = PlayerSettings.iOS.sdkVersion;
            PlayerSettings.iOS.sdkVersion = sdk;
            try
            {
                var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
                {
                    scenes = new[] { "Assets/Scenes/Run.unity" },
                    locationPathName = folder,
                    target = BuildTarget.iOS,
                    options = options,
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
