# Thyrsa Gaming for Unity

`com.thyrsa.gaming` is a small Unity package (Unity 6, URP friendly, namespace `Thyrsa.Gaming`) that supports the build loop in `docs/03-unity-build-loop.md`.

## Install

1. In Unity: **Window > Package Manager**.
2. Click **+** and choose **Add package from disk...**
3. Pick `unity/com.thyrsa.gaming/package.json` in your copy of this repo.

Or add it to `Packages/manifest.json` with a relative path:

```json
"com.thyrsa.gaming": "file:../../thyrsa-gaming/unity/com.thyrsa.gaming"
```

## What is in it

| File | What it does |
|---|---|
| `Runtime/Tune.cs` | Named, grouped float sliders: `Tune.T("sky", "duskBlend", "0 = old, 1 = new", 1, 0, 1).v`. Overrides from `tune.json` in `Application.persistentDataPath`. Every new behaviour gets one, so it can be reverted. |
| `Runtime/CheckShots.cs` | With `-checkshots <folder>`: renders listed camera poses to flat-named PNGs, optional `-timelapse 144` over a full day, writes `done.txt`, quits. Set `CheckShots.SetHour` from your day-cycle code. With a **shot plan** assigned (`Samples~/check_shots.example.json`): core views every build with their frame time, focus views of the current piece, and `shot_plan.json` for `tools/shot_sheets.py`. |
| `Runtime/LiveConfig.cs` | The one live-ops call: flags, config, maintenance, kill switch, version verdict and announcements for this build and player. Sends the ETag back, so an unchanged answer is an empty 304. The last good answer stays in force when the call fails. [Guide](../docs/studio/live-ops.md). |
| `Runtime/PlayerClient.cs` | Sign-in by device id and cloud saves with a revision check: a stale write comes back as `SaveResult.Conflict` with the other device's data, so nothing is overwritten silently. [Guide](../docs/studio/players.md). |
| `Runtime/StudioJson.cs` | A small JSON reader and writer for the two clients above (objects with keys not known in advance, which `JsonUtility` cannot read). |
| `Runtime/JournalClient.cs` | Posts a row to the journal HTTP API. URL and token from `THYRSA_API` / `THYRSA_TOKEN` at run time; nothing stored in the project. Refuses plain http to non-local hosts. |
| `Editor/ImportRules.cs` | Import rules for `Assets/**/Resources/<Game>/bld/`: readable meshes, no animation/rig/cameras/lights, file normals, Mikk tangents; textures repeat, mipmaps, aniso 8, max 2048, `_n` = normal map. |
| `Editor/InstancingKeeper.cs` | Menu **Thyrsa > Create Instancing Keeper Material**: a material asset with GPU instancing on, under `Assets/Resources/Thyrsa/`, so URP does not strip the instancing variant. |
| `Editor/BuildScript.cs` | `Thyrsa.Gaming.Editor.BuildScript.Build`: the batch-mode build method `tools/unity_build.sh` calls. Builds the ticked scenes for the active target into `$THYRSA_BUILD_OUT`; exits 1 on failure. |
| `Editor/BuildStamp.cs` | Before each build, writes version + UTC time to `Assets/Resources/Thyrsa/build_stamp.txt`. |

## Quick use

```csharp
using Thyrsa.Gaming;

public class Sky : UnityEngine.MonoBehaviour
{
    static readonly TuneVar DuskBlend = Tune.T("sky", "duskBlend", "0 = old switch, 1 = smooth blend", 1f, 0f, 1f);

    void Awake() => CheckShots.SetHour = SetHour;

    public void SetHour(float hour) { /* move the sun, blend palettes using DuskBlend.v */ }
}
```

Check shots after a build:

```bash
./DuneRunner -checkshots checks/0.4.2 -timelapse 144
python3 tools/pop_test.py checks/0.4.2 --cyclic
```

Live config and saves (the address and the game key are yours; the key is the publishable one, never a studio key):

```csharp
LiveConfig.Configure("https://studio.example.com", "dune-runner", "thp_EXAMPLE_publishable_game_key");
StartCoroutine(LiveConfig.Poll(Application.version, "production", installId, changed => {
    shop.SetActive(LiveConfig.Flag("shop.enabled", false));
}));

yield return PlayerClient.SignInDevice(SystemInfo.deviceUniqueIdentifier, "Sand Fox");
yield return PlayerClient.Save("main", JsonUtility.ToJson(state), (result, theirs) => {
    if (result == SaveResult.Conflict) { /* merge with `theirs`, then Save again */ }
});
```

To try them without a backend of your own, run `api/studio_server.py` from this repo on your machine and configure `http://localhost:8788`.

Add `Assets/Resources/Thyrsa/build_stamp.txt` to your game's `.gitignore` if you do not want a new commit after every build.
