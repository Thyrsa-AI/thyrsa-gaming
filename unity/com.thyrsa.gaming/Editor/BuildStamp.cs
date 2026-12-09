// BuildStamp: before every player build, write the version and the UTC time into a Resources text asset, so a screenshot,
// a log or a bug report can say exactly which build it came from.
//   Assets/Resources/Thyrsa/build_stamp.txt   e.g. "0.4.2 2026-12-09T14:02:11Z"
// The version is $THYRSA_BUILD_VERSION (set by tools/unity_build.sh) or PlayerSettings.bundleVersion.
// Read it at run time:  Resources.Load<TextAsset>("Thyrsa/build_stamp")?.text
using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Thyrsa.Gaming.Editor
{
    public class BuildStamp : IPreprocessBuildWithReport
    {
        const string Folder = "Assets/Resources/Thyrsa";
        const string FilePath = Folder + "/build_stamp.txt";

        public int callbackOrder => 0;

        public void OnPreprocessBuild(BuildReport report)
        {
            string version = Environment.GetEnvironmentVariable("THYRSA_BUILD_VERSION");
            if (string.IsNullOrEmpty(version)) version = PlayerSettings.bundleVersion;
            string stamp = $"{version} {DateTime.UtcNow:yyyy-MM-ddTHH:mm:ssZ}";
            Directory.CreateDirectory(Folder);
            File.WriteAllText(FilePath, stamp + "\n");
            AssetDatabase.ImportAsset(FilePath, ImportAssetOptions.ForceUpdate);
            Debug.Log($"[Thyrsa] build stamp: {stamp}");
        }
    }
}
