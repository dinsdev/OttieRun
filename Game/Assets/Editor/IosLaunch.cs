using System.IO;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEditor.iOS.Xcode;

namespace OttieRun
{
    /// <summary>
    /// Adds the app icon and the splash picture to every Xcode export. Unity 6000.7 only makes flat icons,
    /// so the Icon Composer file with the dark, clear and tinted styles goes in afterward.
    /// </summary>
    sealed class IosLaunch : IPostprocessBuildWithReport
    {
        const string Icon = "Ottie.icon";
        const string IconSource = "../Art/Concept/Icon/" + Icon;
        const string Picture = "chase.jpg";
        const string PictureSource = "Assets/UI/Art/" + Picture;

        public int callbackOrder => 0;

        public void OnPostprocessBuild(BuildReport report)
        {
            if (report.summary.platform != BuildTarget.iOS) return;
            var export = report.summary.outputPath;
            var plistPath = Path.Combine(export, "Info.plist");
            var plist = new PlistDocument();
            plist.ReadFromFile(plistPath);
            plist.root.SetBoolean("ITSAppUsesNonExemptEncryption", false);
            plist.WriteToFile(plistPath);

            var path = PBXProject.GetPBXProjectPath(export);
            var project = new PBXProject();
            project.ReadFromFile(path);
            var app = project.GetUnityMainTargetGuid();

            Copy(IconSource, Path.Combine(export, Icon));
            Copy(PictureSource, Path.Combine(export, Picture));
            AddToApp(project, app, Icon);
            AddToApp(project, app, Picture);

            // Unity's own icon set would be the second one, so it goes.
            project.SetBuildProperty(app, "ASSETCATALOG_COMPILER_APPICON_NAME", Path.GetFileNameWithoutExtension(Icon));
            FileUtil.DeleteFileOrDirectory(Path.Combine(export, "Unity-iPhone/Images.xcassets/AppIcon.appiconset"));

            // Unity's Xcode tool does not know this file type. Xcode ignores the icon without it.
            var text = project.WriteToString();
            var guid = project.FindFileGuidByProjectPath(Icon);
            File.WriteAllText(path, Regex.Replace(text,
                $@"(?m)^(\s*{guid} .*?lastKnownFileType = )[^;]+;", "$1folder.iconcomposer.icon;"));
        }

        /// <summary>Also right when Unity adds to an export that already has the file.</summary>
        static void AddToApp(PBXProject project, string app, string file)
        {
            if (project.ContainsFileByProjectPath(file)) return;
            project.AddFileToBuildSection(app, project.GetResourcesBuildPhaseByTarget(app), project.AddFile(file, file));
        }

        static void Copy(string from, string to)
        {
            if (!File.Exists(from) && !Directory.Exists(from)) throw new BuildFailedException($"{from} is missing");
            FileUtil.DeleteFileOrDirectory(to);
            FileUtil.CopyFileOrDirectory(from, to);
        }
    }
}
