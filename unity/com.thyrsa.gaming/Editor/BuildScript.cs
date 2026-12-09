// BuildScript: the build method tools/unity_build.sh calls in batch mode.
//   Unity -batchmode -quit -projectPath <project> -buildTarget StandaloneLinux64 \
//         -executeMethod Thyrsa.Gaming.Editor.BuildScript.Build
// Builds every scene ticked in File > Build Profiles (Build Settings) for the active build target into
// $THYRSA_BUILD_OUT (default Builds/dev). Logs "Build Finished, Result: <result>" and exits 1 on failure,
// so the shell script sees a failed build in both the exit code and the log.
using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace Thyrsa.Gaming.Editor
{
    public static class BuildScript
    {
        public static void Build()
        {
            string outDir = Environment.GetEnvironmentVariable("THYRSA_BUILD_OUT");
            if (string.IsNullOrEmpty(outDir)) outDir = "Builds/dev";

            string[] scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray();
            if (scenes.Length == 0)
            {
                Debug.LogError("[Thyrsa] no scenes ticked in the build settings; nothing to build");
                EditorApplication.Exit(1);
                return;
            }

            BuildTarget target = EditorUserBuildSettings.activeBuildTarget;
            Directory.CreateDirectory(outDir);
            var options = new BuildPlayerOptions
            {
                scenes = scenes,
                locationPathName = Path.Combine(outDir, PlayerSettings.productName + Extension(target)),
                target = target,
                options = BuildOptions.None
            };

            BuildReport report = BuildPipeline.BuildPlayer(options);
            BuildSummary s = report.summary;
            Debug.Log($"[Thyrsa] Build Finished, Result: {s.result} - {s.totalErrors} error(s), {s.totalSize / (1024 * 1024)} MB, " +
                      $"{s.totalTime.TotalSeconds:0}s -> {options.locationPathName}");
            if (s.result != BuildResult.Succeeded) EditorApplication.Exit(1);
        }

        static string Extension(BuildTarget t)
        {
            switch (t)
            {
                case BuildTarget.StandaloneWindows:
                case BuildTarget.StandaloneWindows64: return ".exe";
                case BuildTarget.StandaloneOSX: return ".app";
                case BuildTarget.StandaloneLinux64: return ".x86_64";
                default: return "";
            }
        }
    }
}
