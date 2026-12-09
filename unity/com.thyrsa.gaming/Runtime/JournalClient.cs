// JournalClient: posts a row to the Thyrsa journal HTTP API (api/server.py) from the game or the editor.
//
// The URL and token come from environment variables at run time and are never stored in the project:
//   THYRSA_API    e.g. http://localhost:8787
//   THYRSA_TOKEN  the same bearer token the API was started with
// If either is missing, Post does nothing (and logs once), so a player build on someone else's machine is unaffected.
//
//   StartCoroutine(JournalClient.Post("evidence", new Dictionary<string, string> {
//       { "build", "0.4.2" }, { "kind", "checkshot" }, { "path", "shot_01_dunes_dusk.png" },
//       { "shows", "dusk, no grey band" }, { "verdict", "reported" } }));
using System;
using System.Collections;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

namespace Thyrsa.Gaming
{
    public static class JournalClient
    {
        static bool _warned;

        public static bool Configured =>
            !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("THYRSA_API")) &&
            !string.IsNullOrEmpty(Environment.GetEnvironmentVariable("THYRSA_TOKEN"));

        /// <summary>Add a row to a journal table. onDone(ok, responseText) is optional.</summary>
        public static IEnumerator Post(string table, Dictionary<string, string> fields, Action<bool, string> onDone = null)
        {
            string api = Environment.GetEnvironmentVariable("THYRSA_API");
            string token = Environment.GetEnvironmentVariable("THYRSA_TOKEN");
            if (string.IsNullOrEmpty(api) || string.IsNullOrEmpty(token))
            {
                if (!_warned) { Debug.Log("[Journal] THYRSA_API / THYRSA_TOKEN not set; journal posts are off"); _warned = true; }
                onDone?.Invoke(false, "not configured");
                yield break;
            }
            if (!SafeUrl(api))
            {
                Debug.LogWarning("[Journal] refusing to send the token over plain http to a non-local host; use https or localhost");
                onDone?.Invoke(false, "unsafe url");
                yield break;
            }

            string url = api.TrimEnd('/') + "/v1/" + UnityWebRequest.EscapeURL(table);
            byte[] body = Encoding.UTF8.GetBytes(ToJson(fields));
            using (var req = new UnityWebRequest(url, "POST"))
            {
                req.uploadHandler = new UploadHandlerRaw(body);
                req.downloadHandler = new DownloadHandlerBuffer();
                req.SetRequestHeader("Content-Type", "application/json");
                req.SetRequestHeader("Authorization", "Bearer " + token);
                req.timeout = 10;
                yield return req.SendWebRequest();
                bool ok = req.result == UnityWebRequest.Result.Success;
                if (!ok) Debug.LogWarning($"[Journal] post to {table} failed: {req.responseCode} {req.error}");
                onDone?.Invoke(ok, req.downloadHandler.text);
            }
        }

        static bool SafeUrl(string api)
        {
            if (!Uri.TryCreate(api, UriKind.Absolute, out var u)) return false;
            if (u.Scheme == Uri.UriSchemeHttps) return true;
            return u.Scheme == Uri.UriSchemeHttp && u.IsLoopback;
        }

        static string ToJson(Dictionary<string, string> fields)
        {
            var sb = new StringBuilder("{");
            bool first = true;
            foreach (var kv in fields)
            {
                if (!first) sb.Append(',');
                first = false;
                sb.Append(Quote(kv.Key)).Append(':').Append(kv.Value == null ? "null" : Quote(kv.Value));
            }
            return sb.Append('}').ToString();
        }

        static string Quote(string s)
        {
            var sb = new StringBuilder("\"");
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    default:
                        if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4"));
                        else sb.Append(c);
                        break;
                }
            }
            return sb.Append('"').ToString();
        }
    }
}
