// LiveConfig: the ONE live-ops call a game makes (docs/studio/live-ops.md).
//   GET <base>/player/v1/<game>/config?build=&env=&uid=     header X-Game-Key: <publishable game key>
// The answer holds flags and config resolved for THIS build, environment and player, plus maintenance, the kill switch, the
// version verdict and announcements. The server sends an ETag; this client sends it back as If-None-Match, so an unchanged
// answer is an empty 304 and polling costs almost nothing.
//
//   LiveConfig.Configure("https://studio.example.com", "dune-runner", "thp_EXAMPLE_publishable_game_key");
//   StartCoroutine(LiveConfig.Poll(Application.version, "production", installId, changed => {
//       if (LiveConfig.KillSwitch || LiveConfig.Maintenance) ShowClosedScreen(LiveConfig.Message);
//       else if (LiveConfig.VersionStatus == "update_required") ShowUpdateScreen(LiveConfig.UpdateUrl);
//       shop.SetActive(LiveConfig.Flag("shop.enabled", false));
//   }));
//
// The game key is publishable: it ships inside the build and opens only the player doors. Never put a studio key in a build.
// If the call fails, the last good answer stays in force and every getter keeps returning it (or your fallback before the
// first answer), so a studio that is down never breaks a running game.
using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Networking;

namespace Thyrsa.Gaming
{
    public static class LiveConfig
    {
        static string _base, _game, _key, _etag;
        static Dictionary<string, object> _answer;

        public static bool Configured => !string.IsNullOrEmpty(_base) && !string.IsNullOrEmpty(_game) && !string.IsNullOrEmpty(_key);
        public static bool HasAnswer => _answer != null;
        /// <summary>Seconds the server asks clients to wait between calls (60 until the first answer).</summary>
        public static float PollSeconds { get; private set; } = 60f;

        public static void Configure(string baseUrl, string game, string gameKey)
        {
            _base = (baseUrl ?? "").TrimEnd('/'); _game = game; _key = gameKey; _etag = null; _answer = null;
        }

        internal static string Api => _base + "/player/v1/" + UnityWebRequest.EscapeURL(_game ?? "");
        internal static string GameKey => _key;

        internal static bool SafeUrl(string api)
        {
            if (!Uri.TryCreate(api, UriKind.Absolute, out var u)) return false;
            if (u.Scheme == Uri.UriSchemeHttps) return true;
            return u.Scheme == Uri.UriSchemeHttp && u.IsLoopback;
        }

        // ---- reading the answer -----------------------------------------------------------------------------------
        public static bool Flag(string key, bool fallback = false) => StudioJson.Get(_answer, "flags", key) is bool b ? b : fallback;
        public static float Number(string key, float fallback = 0f) => StudioJson.Get(_answer, "config", key) is double d ? (float)d : fallback;
        public static string Text(string key, string fallback = "") => StudioJson.Get(_answer, "config", key) as string ?? fallback;
        /// <summary>A json-typed key: Dictionary&lt;string, object&gt;, List&lt;object&gt; or null.</summary>
        public static object Json(string key) => StudioJson.Get(_answer, "config", key);

        public static bool Maintenance => StudioJson.Get(_answer, "maintenance", "active") is bool b && b;
        public static bool KillSwitch => StudioJson.Get(_answer, "kill_switch", "active") is bool b && b;
        /// <summary>The kill-switch message when it is on, else the maintenance message, else "".</summary>
        public static string Message => (KillSwitch ? StudioJson.Get(_answer, "kill_switch", "message") : StudioJson.Get(_answer, "maintenance", "message")) as string ?? "";
        /// <summary>ok | update_recommended | update_required | unknown ("unknown" before the first answer).</summary>
        public static string VersionStatus => StudioJson.Get(_answer, "version", "status") as string ?? "unknown";
        public static string UpdateUrl => StudioJson.Get(_answer, "version", "update_url") as string ?? "";
        /// <summary>Live announcements for this build, most severe first: each has title, body, severity.</summary>
        public static List<object> Announcements => StudioJson.Get(_answer, "announcements") as List<object> ?? new List<object>();

        // ---- the call ---------------------------------------------------------------------------------------------
        /// <summary>One call. onDone(changed): true when a new answer arrived, false on 304 or on failure.
        /// session: a signed-in player's session (PlayerClient.Session), so rollouts and the allow-list follow the player.</summary>
        public static IEnumerator Fetch(string build, string env, string installId, Action<bool> onDone = null, string session = null)
        {
            if (!Configured || !SafeUrl(_base)) { Debug.LogWarning("[LiveConfig] not configured, or a plain http address that is not local"); onDone?.Invoke(false); yield break; }
            string url = Api + "/config?build=" + UnityWebRequest.EscapeURL(build ?? "") + "&env=" + UnityWebRequest.EscapeURL(env ?? "") + "&uid=" + UnityWebRequest.EscapeURL(installId ?? "");
            using (var req = UnityWebRequest.Get(url))
            {
                req.SetRequestHeader("X-Game-Key", _key);
                if (!string.IsNullOrEmpty(_etag)) req.SetRequestHeader("If-None-Match", _etag);
                if (!string.IsNullOrEmpty(session)) req.SetRequestHeader("Authorization", "Bearer " + session);
                req.timeout = 10;
                yield return req.SendWebRequest();
                if (req.responseCode == 304) { onDone?.Invoke(false); yield break; }            // unchanged: keep what we have
                var parsed = req.responseCode == 200 ? StudioJson.Parse(req.downloadHandler.text) as Dictionary<string, object> : null;
                if (parsed == null) { Debug.LogWarning($"[LiveConfig] config call failed: {req.responseCode} {req.error}"); onDone?.Invoke(false); yield break; }
                _answer = parsed; _etag = req.GetResponseHeader("ETag");
                if (parsed.TryGetValue("poll_seconds", out var p) && p is double d && d >= 5) PollSeconds = (float)d;
                onDone?.Invoke(true);
            }
        }

        /// <summary>Fetch now, then again every PollSeconds for as long as the coroutine runs. onChanged fires only on a new answer.</summary>
        public static IEnumerator Poll(string build, string env, string installId, Action<bool> onChanged = null, Func<string> session = null)
        {
            while (true)
            {
                yield return Fetch(build, env, installId, changed => { if (changed) onChanged?.Invoke(true); }, session?.Invoke());
                yield return new WaitForSecondsRealtime(PollSeconds);
            }
        }
    }
}
