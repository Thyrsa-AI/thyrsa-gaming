// InstancingKeeper: URP player builds strip the INSTANCING_ON shader variant ("Strip Unused") unless a material ASSET with
// GPU instancing enabled is in the build. Enabling instancing on a runtime material does not count.
// This menu item writes a tiny keeper material under Assets/Resources/Thyrsa/ (everything in Resources ships with the build).
//
// Select the runtime material (best: its keywords are copied, so the kept variant matches) or a shader, then
// Thyrsa > Create Instancing Keeper Material. With nothing selected it uses URP Lit.
// See docs/lessons/urp-instancing-stripped.md.
using System.IO;
using UnityEditor;
using UnityEngine;

namespace Thyrsa.Gaming.Editor
{
    public static class InstancingKeeper
    {
        const string Folder = "Assets/Resources/Thyrsa";

        [MenuItem("Thyrsa/Create Instancing Keeper Material")]
        public static void Create()
        {
            Material keeper;
            string label;
            if (Selection.activeObject is Material src)
            {
                keeper = new Material(src);
                label = src.name;
            }
            else
            {
                var shader = Selection.activeObject as Shader
                             ?? Shader.Find("Universal Render Pipeline/Lit")
                             ?? Shader.Find("Standard");
                if (shader == null)
                {
                    EditorUtility.DisplayDialog("Instancing keeper", "Select a material or a shader first.", "OK");
                    return;
                }
                keeper = new Material(shader);
                label = shader.name;
            }
            keeper.enableInstancing = true;

            if (!AssetDatabase.IsValidFolder("Assets/Resources")) AssetDatabase.CreateFolder("Assets", "Resources");
            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets/Resources", "Thyrsa");

            string safe = string.Join("_", label.Split(Path.GetInvalidFileNameChars())).Replace('/', '_').Replace(' ', '_');
            string path = AssetDatabase.GenerateUniqueAssetPath($"{Folder}/InstancingKeeper_{safe}.mat");
            AssetDatabase.CreateAsset(keeper, path);
            AssetDatabase.SaveAssets();
            EditorGUIUtility.PingObject(keeper);
            Debug.Log($"[Thyrsa] instancing keeper written: {path} (shader {keeper.shader.name}, instancing on)");
        }
    }
}
