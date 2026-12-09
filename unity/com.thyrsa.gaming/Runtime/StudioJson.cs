// StudioJson: a small JSON reader and writer for the studio clients (LiveConfig, PlayerClient).
// Unity's JsonUtility cannot read an object whose keys are not known in advance ("flags": { "shop.enabled": true }), so this
// parses any JSON text into plain C# values: Dictionary<string, object>, List<object>, string, double, bool, null.
// Bad input returns null from Parse; it never throws at the caller.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace Thyrsa.Gaming
{
    public static class StudioJson
    {
        public static object Parse(string json)
        {
            if (string.IsNullOrEmpty(json)) return null;
            try { int i = 0; object v = Value(json, ref i); Skip(json, ref i); return i == json.Length ? v : null; }
            catch (Exception) { return null; }
        }

        /// <summary>Walk into nested objects: Get(root, "version", "status"). Null when any step is missing.</summary>
        public static object Get(object root, params string[] path)
        {
            foreach (string key in path)
            {
                if (!(root is Dictionary<string, object> d) || !d.TryGetValue(key, out root)) return null;
            }
            return root;
        }

        public static string Write(object v)
        {
            var sb = new StringBuilder(); Write(v, sb); return sb.ToString();
        }

        static void Write(object v, StringBuilder sb)
        {
            if (v == null) sb.Append("null");
            else if (v is bool b) sb.Append(b ? "true" : "false");
            else if (v is string s) Quote(s, sb);
            else if (v is Dictionary<string, object> d)
            {
                sb.Append('{'); bool first = true;
                foreach (var kv in d) { if (!first) sb.Append(','); first = false; Quote(kv.Key, sb); sb.Append(':'); Write(kv.Value, sb); }
                sb.Append('}');
            }
            else if (v is List<object> l)
            {
                sb.Append('['); for (int i = 0; i < l.Count; i++) { if (i > 0) sb.Append(','); Write(l[i], sb); }
                sb.Append(']');
            }
            else sb.Append(Convert.ToDouble(v, CultureInfo.InvariantCulture).ToString("R", CultureInfo.InvariantCulture));
        }

        public static string Quote(string s)
        {
            var sb = new StringBuilder(); Quote(s, sb); return sb.ToString();
        }

        static void Quote(string s, StringBuilder sb)
        {
            sb.Append('"');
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
            sb.Append('"');
        }

        static void Skip(string s, ref int i) { while (i < s.Length && char.IsWhiteSpace(s[i])) i++; }

        static object Value(string s, ref int i)
        {
            Skip(s, ref i);
            char c = s[i];
            if (c == '{')
            {
                var d = new Dictionary<string, object>(); i++; Skip(s, ref i);
                if (s[i] == '}') { i++; return d; }
                while (true)
                {
                    Skip(s, ref i); string key = Str(s, ref i); Skip(s, ref i);
                    if (s[i++] != ':') throw new FormatException();
                    d[key] = Value(s, ref i); Skip(s, ref i);
                    char n = s[i++];
                    if (n == '}') return d;
                    if (n != ',') throw new FormatException();
                }
            }
            if (c == '[')
            {
                var l = new List<object>(); i++; Skip(s, ref i);
                if (s[i] == ']') { i++; return l; }
                while (true)
                {
                    l.Add(Value(s, ref i)); Skip(s, ref i);
                    char n = s[i++];
                    if (n == ']') return l;
                    if (n != ',') throw new FormatException();
                }
            }
            if (c == '"') return Str(s, ref i);
            if (string.CompareOrdinal(s, i, "true", 0, 4) == 0) { i += 4; return true; }
            if (string.CompareOrdinal(s, i, "false", 0, 5) == 0) { i += 5; return false; }
            if (string.CompareOrdinal(s, i, "null", 0, 4) == 0) { i += 4; return null; }
            int start = i;
            while (i < s.Length && "+-0123456789.eE".IndexOf(s[i]) >= 0) i++;
            return double.Parse(s.Substring(start, i - start), NumberStyles.Float, CultureInfo.InvariantCulture);
        }

        static string Str(string s, ref int i)
        {
            if (s[i++] != '"') throw new FormatException();
            var sb = new StringBuilder();
            while (true)
            {
                char c = s[i++];
                if (c == '"') return sb.ToString();
                if (c != '\\') { sb.Append(c); continue; }
                char e = s[i++];
                switch (e)
                {
                    case 'n': sb.Append('\n'); break;
                    case 'r': sb.Append('\r'); break;
                    case 't': sb.Append('\t'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'u': sb.Append((char)int.Parse(s.Substring(i, 4), NumberStyles.HexNumber, CultureInfo.InvariantCulture)); i += 4; break;
                    default: sb.Append(e); break;   // \" \\ \/
                }
            }
        }
    }
}
