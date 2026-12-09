// PlayerClient: player sign-in by device id and cloud saves with a revision check (docs/studio/players.md).
// Uses the address and the publishable game key given to LiveConfig.Configure.
//
//   yield return PlayerClient.SignInDevice(SystemInfo.deviceUniqueIdentifier, "Sand Fox", ok => { });
//   yield return PlayerClient.Load("main", (result, json) => { if (result == SaveResult.Ok) state = JsonUtility.FromJson<State>(json); });
//   yield return PlayerClient.Save("main", JsonUtility.ToJson(state), (result, theirs) => {
//       if (result == SaveResult.Conflict) { /* another device saved first: `theirs` is its data. Merge, then Save again. */ }
//   });
//
// The revision check: every Save sends the revision this client last read for that slot (0 for a new slot). The server stores
// it only when that is still the stored revision. Otherwise it answers 409 and this client re-reads the slot, remembers the
// new revision and hands you the other device's data. There is no force write, so two devices cannot silently overwrite
// each other. A device id is a bearer secret: whoever holds it is that player.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

namespace Thyrsa.Gaming
{
    public enum SaveResult { Ok, Empty, Conflict, NotSignedIn, Refused, Failed }

    public static class PlayerClient
    {
        static readonly Dictionary<string, int> _revisions = new Dictionary<string, int>();

        public static string Session { get; private set; }
        public static string Refresh { get; private set; }
        public static string PlayerId { get; private set; }
        public static bool SignedIn => !string.IsNullOrEmpty(Session);
        /// <summary>The server's error code from the last refused call (kill_switch, banned, too_big, ...), or "".</summary>
        public static string LastCode { get; private set; } = "";

        /// <summary>Register or sign in by device id. The same device id is always the same player. onDone(ok).</summary>
        public static IEnumerator SignInDevice(string deviceId, string displayName, Action<bool> onDone = null)
        {
            var body = new Dictionary<string, object> { { "device_id", deviceId }, { "display_name", displayName ?? "" } };
            Dictionary<string, object> answer = null; long code = 0;
            yield return Send("POST", "auth/device", StudioJson.Write(body), false, (c, a) => { code = c; answer = a; });
            if (code == 200 && answer != null)
            {
                Session = answer["session"] as string; Refresh = answer["refresh"] as string;
                PlayerId = StudioJson.Get(answer, "player", "id") as string;
                _revisions.Clear();
            }
            onDone?.Invoke(code == 200 && SignedIn);
        }

        /// <summary>Read one slot. onDone(Ok, dataJson) or onDone(Empty | NotSignedIn | Refused | Failed, null).</summary>
        public static IEnumerator Load(string slot, Action<SaveResult, string> onDone)
        {
            if (!SignedIn) { onDone?.Invoke(SaveResult.NotSignedIn, null); yield break; }
            Dictionary<string, object> answer = null; long code = 0;
            yield return Send("GET", "saves/" + slot, null, true, (c, a) => { code = c; answer = a; });
            if (code == 200 && StudioJson.Get(answer, "save") is Dictionary<string, object> save)
            {
                _revisions[slot] = save["revision"] is double r ? (int)r : 0;
                onDone?.Invoke(SaveResult.Ok, StudioJson.Write(save["data"]));
            }
            else if (code == 404 && LastCode == "no_save") { _revisions[slot] = 0; onDone?.Invoke(SaveResult.Empty, null); }
            else onDone?.Invoke(code == 0 ? SaveResult.Failed : SaveResult.Refused, null);
        }

        /// <summary>Write one slot. dataJson must be a JSON object (e.g. JsonUtility.ToJson(state)).
        /// onDone(Ok, null); or onDone(Conflict, theirDataJson) after this client re-read the slot, so the next Save can succeed.</summary>
        public static IEnumerator Save(string slot, string dataJson, Action<SaveResult, string> onDone = null)
        {
            if (!SignedIn) { onDone?.Invoke(SaveResult.NotSignedIn, null); yield break; }
            _revisions.TryGetValue(slot, out int revision);
            string body = "{\"revision\":" + revision + ",\"data\":" + dataJson + "}";
            Dictionary<string, object> answer = null; long code = 0;
            yield return Send("PUT", "saves/" + slot, body, true, (c, a) => { code = c; answer = a; });
            if (code == 200 && StudioJson.Get(answer, "save", "revision") is double next)
            {
                _revisions[slot] = (int)next; onDone?.Invoke(SaveResult.Ok, null);
            }
            else if (code == 409)
            {
                SaveResult read = SaveResult.Failed; string theirs = null;
                yield return Load(slot, (r, json) => { read = r; theirs = json; });              // Load also stores the new revision
                onDone?.Invoke(read == SaveResult.Ok ? SaveResult.Conflict : SaveResult.Failed, theirs);
            }
            else onDone?.Invoke(code == 0 ? SaveResult.Failed : SaveResult.Refused, null);
        }

        static IEnumerator Send(string method, string path, string json, bool withSession, Action<long, Dictionary<string, object>> onDone)
        {
            LastCode = "";
            if (!LiveConfig.Configured || !LiveConfig.SafeUrl(LiveConfig.Api))
            {
                Debug.LogWarning("[Player] call LiveConfig.Configure first (https, or http on this machine only)"); onDone(0, null); yield break;
            }
            using (var req = new UnityWebRequest(LiveConfig.Api + "/" + path, method))
            {
                if (json != null) req.uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(json));
                req.downloadHandler = new DownloadHandlerBuffer();
                req.SetRequestHeader("Content-Type", "application/json");
                req.SetRequestHeader("X-Game-Key", LiveConfig.GameKey);
                if (withSession) req.SetRequestHeader("Authorization", "Bearer " + Session);
                req.timeout = 15;
                yield return req.SendWebRequest();
                var answer = StudioJson.Parse(req.downloadHandler.text) as Dictionary<string, object>;
                if (req.responseCode >= 400) LastCode = StudioJson.Get(answer, "code") as string ?? "";
                if (req.responseCode == 0) Debug.LogWarning($"[Player] {method} {path} did not reach the server: {req.error}");
                onDone(req.responseCode, answer);
            }
        }
    }
}
