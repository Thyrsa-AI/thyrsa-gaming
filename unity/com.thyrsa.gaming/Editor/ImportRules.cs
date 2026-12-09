// ImportRules: import settings set by code for everything under Assets/**/Resources/<Game>/bld/.
// Change a rule here and bump Version; Unity reimports the affected assets.
//   Meshes:   readable, no animation, no rig, no cameras or lights, normals from the file, Mikk tangents,
//             no embedded materials (the game assigns one shared material per kind).
//   Textures: repeat wrap, mipmaps, aniso 8, max 2048. Files ending in _n import as normal maps.
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEngine;

namespace Thyrsa.Gaming.Editor
{
    public class ImportRules : AssetPostprocessor
    {
        const uint Version = 1;
        static readonly Regex BldFolder = new Regex(@"(^|/)Resources/[^/]+/bld/", RegexOptions.Compiled);

        public override uint GetVersion() => Version;

        static bool Applies(string path) => path.StartsWith("Assets/") && BldFolder.IsMatch(path.Replace('\\', '/'));

        void OnPreprocessModel()
        {
            if (!Applies(assetPath)) return;
            var mi = (ModelImporter)assetImporter;
            mi.isReadable = true;
            mi.importAnimation = false;
            mi.animationType = ModelImporterAnimationType.None;
            mi.importCameras = false;
            mi.importLights = false;
            mi.importBlendShapes = false;
            mi.importNormals = ModelImporterNormals.Import;
            mi.importTangents = ModelImporterTangents.CalculateMikk;
            mi.materialImportMode = ModelImporterMaterialImportMode.None;
        }

        void OnPreprocessTexture()
        {
            if (!Applies(assetPath)) return;
            var ti = (TextureImporter)assetImporter;
            string file = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            if (file.EndsWith("_n")) ti.textureType = TextureImporterType.NormalMap;
            ti.wrapMode = TextureWrapMode.Repeat;
            ti.mipmapEnabled = true;
            ti.anisoLevel = 8;
            ti.maxTextureSize = 2048;
        }
    }
}
