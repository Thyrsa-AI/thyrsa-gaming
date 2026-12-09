// Tune: a registry of named, grouped float sliders. Every new behaviour gets one, so it can be switched back without a code change.
//
//   static readonly TuneVar DuskBlend = Tune.T("sky", "duskBlend", "0 = old switch, 1 = smooth blend", 1f, 0f, 1f);
//   ...
//   float w = DuskBlend.v;
//
// Values can be overridden from <Application.persistentDataPath>/tune.json:
//   { "values": [ { "id": "sky/duskBlend", "v": 0 } ] }
// Tune.Load() runs automatically before the first scene loads. Tune.Save() writes every value that differs from its default.
using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace Thyrsa.Gaming
{
    public sealed class TuneVar
    {
        public readonly string group, key, desc;
        public readonly float def, min, max;
        float _v;

        internal TuneVar(string group, string key, string desc, float def, float min, float max)
        {
            this.group = group; this.key = key; this.desc = desc;
            this.min = Mathf.Min(min, max); this.max = Mathf.Max(min, max);
            this.def = Mathf.Clamp(def, this.min, this.max);
            _v = this.def;
        }

        public string Id => group + "/" + key;

        /// <summary>The current value, always clamped to [min, max].</summary>
        public float v { get => _v; set => _v = Mathf.Clamp(value, min, max); }

        public bool IsDefault => Mathf.Approximately(_v, def);
        public void Reset() => _v = def;
        public override string ToString() => $"{Id} = {_v} (default {def}, {min}..{max}) {desc}";
    }

    public static class Tune
    {
        [Serializable] class Entry { public string id; public float v; }
        [Serializable] class FileData { public List<Entry> values = new List<Entry>(); }

        static readonly Dictionary<string, TuneVar> all = new Dictionary<string, TuneVar>();
        static readonly Dictionary<string, float> overrides = new Dictionary<string, float>();

        /// <summary>Register (or get) a slider. Safe to call from static field initialisers.</summary>
        public static TuneVar T(string group, string key, string desc, float def, float min, float max)
        {
            string id = group + "/" + key;
            if (all.TryGetValue(id, out var existing)) return existing;
            var t = new TuneVar(group, key, desc, def, min, max);
            if (overrides.TryGetValue(id, out float o)) t.v = o;
            all[id] = t;
            return t;
        }

        public static IEnumerable<TuneVar> All => all.Values;

        public static TuneVar Find(string id) => all.TryGetValue(id, out var t) ? t : null;

        public static bool Set(string id, float value)
        {
            overrides[id] = value;
            if (!all.TryGetValue(id, out var t)) return false;
            t.v = value;
            return true;
        }

        public static void ResetAll()
        {
            overrides.Clear();
            foreach (var t in all.Values) t.Reset();
        }

        public static string FilePath => Path.Combine(Application.persistentDataPath, "tune.json");

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        public static void Load()
        {
            try
            {
                if (!File.Exists(FilePath)) return;
                var data = JsonUtility.FromJson<FileData>(File.ReadAllText(FilePath));
                if (data?.values == null) return;
                foreach (var e in data.values)
                    if (!string.IsNullOrEmpty(e.id)) Set(e.id, e.v);
                Debug.Log($"[Tune] loaded {data.values.Count} override(s) from {FilePath}");
            }
            catch (Exception ex)
            {
                Debug.LogWarning($"[Tune] could not read {FilePath}: {ex.Message}. Using defaults.");
            }
        }

        /// <summary>Write every value that differs from its default (plus overrides for sliders not registered yet).</summary>
        public static void Save()
        {
            var data = new FileData();
            foreach (var kv in overrides)
                if (!all.ContainsKey(kv.Key)) data.values.Add(new Entry { id = kv.Key, v = kv.Value });
            foreach (var t in all.Values)
                if (!t.IsDefault) data.values.Add(new Entry { id = t.Id, v = t.v });
            File.WriteAllText(FilePath, JsonUtility.ToJson(data, true));
        }
    }
}
