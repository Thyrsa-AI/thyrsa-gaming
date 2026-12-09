// CheckShots: scripted screenshots after every build, and a day-cycle time-lapse.
//
// Put this on a GameObject in your first scene and list the poses in the inspector. It does nothing unless the player
// is started with the flag:
//   ./MyGame -checkshots <folder>                 one PNG per pose: shot_00_<name>.png, shot_01_<name>.png, ...
//   ./MyGame -checkshots <folder> -timelapse 144  also frame_000.png .. frame_143.png over a full day from the first pose
// Then it writes <folder>/done.txt and quits. All files are flat in one folder (no subfolders), so a top-level-only copy
// brings everything back. Run the player with a window: -batchmode / -nographics render nothing.
//
// Time of day: your game sets CheckShots.SetHour = hour => mySky.SetHour(hour); (hour 0..24).
//
// Shot plan (optional, recommended once you have more than a handful of poses): assign a JSON TextAsset to `plan`.
//   core   ~20 fixed views sorted by area, every build   -> c<NN>-<area>-<id>.png, each with its frame time in ms
//   focus  the views of the piece you are working on now -> f-<set>-<id>.png   ("focus": "<set>[,<set>]")
//   retired sets stay in the file but do not run. "timelapse": true runs the day time-lapse (timelapseFrames frames).
// Writes shot_plan.json (set, area, file, ms per shot) for tools/shot_sheets.py. Edit the plan with tools/shot_plan.py.
// Why: one pose list per piece of work grows forever and keeps photographing finished work. See docs/lessons/check-shots-core-focus.md.
using System;
using System.Collections;
using System.IO;
using System.Text;
using UnityEngine;

namespace Thyrsa.Gaming
{
    public class CheckShots : MonoBehaviour
    {
        [Serializable]
        public struct Pose
        {
            public string name;
            public Vector3 position;
            public Vector3 euler;
            [Tooltip("Hour of day 0..24, or -1 to leave the time alone.")]
            public float hour;
        }

        /// <summary>Set by the game: called with an hour 0..24 before a shot. Leave null if the game has no day cycle.</summary>
        public static Action<float> SetHour;

        [Tooltip("Camera to move. Empty = Camera.main.")]
        public Camera cam;
        public Pose[] poses = new Pose[0];
        [Tooltip("Optional shot plan (JSON, see Samples~/check_shots.example.json). When set, it replaces the poses list.")]
        public TextAsset plan;
        [Tooltip("Frames to wait after moving the camera or changing the hour (lighting, streaming, temporal effects).")]
        public int settleFrames = 10;
        [Tooltip("Extra wait in seconds before the first shot (scene loading).")]
        public float startDelay = 2f;

        string _folder;
        int _timelapse;

        void Awake()
        {
            string[] args = Environment.GetCommandLineArgs();
            for (int i = 0; i < args.Length - 1; i++)
            {
                if (args[i] == "-checkshots") _folder = args[i + 1];
                if (args[i] == "-timelapse") int.TryParse(args[i + 1], out _timelapse);
            }
            if (string.IsNullOrEmpty(_folder)) { enabled = false; return; }
            DontDestroyOnLoad(gameObject);
        }

        void Start()
        {
            if (!string.IsNullOrEmpty(_folder)) StartCoroutine(Run());
        }

        IEnumerator Run()
        {
            var log = new StringBuilder();
            int saved = 0;
            Directory.CreateDirectory(_folder);
            yield return new WaitForSecondsRealtime(startDelay);
            if (cam == null) cam = Camera.main;
            if (cam == null)
            {
                Finish("ERROR no camera (set CheckShots.cam or tag one MainCamera)\n", 0);
                yield break;
            }

            if (plan != null)
            {
                yield return StartCoroutine(RunPlan(log, n => saved += n));
                Finish(log.ToString(), saved);
                yield break;
            }

            for (int i = 0; i < poses.Length; i++)
            {
                var p = poses[i];
                Place(p);
                if (p.hour >= 0f) SetHour?.Invoke(p.hour);
                string file = $"shot_{i:00}_{Flat(p.name)}.png";
                yield return StartCoroutine(Capture(file, log));
                saved++;
            }

            if (_timelapse > 0)
            {
                if (SetHour == null) log.AppendLine("WARN -timelapse given but CheckShots.SetHour is not set; frames will all show the same time");
                if (poses.Length > 0) Place(poses[0]);
                for (int f = 0; f < _timelapse; f++)
                {
                    SetHour?.Invoke(24f * f / _timelapse);
                    yield return StartCoroutine(Capture($"frame_{f:000}.png", log));
                    saved++;
                }
            }

            Finish(log.ToString(), saved);
        }

        [Serializable] class PlanShot { public string id = "", area = ""; public float[] cam, look; public float hour = -1f; }
        [Serializable] class PlanSet { public string name = "", run = ""; public PlanShot[] shots; }
        [Serializable] class Plan { public string focus = ""; public bool timelapse; public int timelapseFrames = 72; public PlanSet[] sets; }

        IEnumerator RunPlan(StringBuilder log, Action<int> count)
        {
            Plan p;
            try { p = JsonUtility.FromJson<Plan>(plan.text); }
            catch (Exception ex) { log.AppendLine("ERROR plan does not parse: " + ex.Message); yield break; }
            var focus = new System.Collections.Generic.HashSet<string>();
            foreach (var f in (p.focus ?? "").Split(',')) if (f.Trim().Length > 0) focus.Add(f.Trim());
            var man = new StringBuilder("{\"focus\":\"" + (p.focus ?? "") + "\",\"shots\":[");
            bool first = true; int nCore = 0, nFocus = 0; float sum = 0f;
            foreach (var set in p.sets ?? new PlanSet[0])
            {
                bool core = set.run == "core", isFocus = set.run == "focus" && focus.Contains(set.name);
                if ((!core && !isFocus) || set.shots == null) continue;
                foreach (var q in set.shots)
                {
                    if (q.cam == null || q.look == null || q.cam.Length < 3 || q.look.Length < 3) continue;
                    var a = new Vector3(q.cam[0], q.cam[1], q.cam[2]); var b = new Vector3(q.look[0], q.look[1], q.look[2]);
                    cam.transform.SetPositionAndRotation(a, Quaternion.LookRotation(b - a));
                    if (q.hour >= 0f) SetHour?.Invoke(q.hour);
                    string file = core ? $"c{nCore + 1:00}-{Flat(q.area)}-{Flat(q.id)}.png" : $"f-{Flat(set.name)}-{Flat(q.id)}.png";
                    yield return StartCoroutine(Capture(file, log));
                    float ms = -1f;
                    if (core)
                    {   // frame time at this view: vsync off, 30 frames after 8 to settle
                        int vs = QualitySettings.vSyncCount, tfr = Application.targetFrameRate; QualitySettings.vSyncCount = 0; Application.targetFrameRate = -1;
                        float acc = 0f; for (int f = 0; f < 38; f++) { yield return null; if (f >= 8) acc += Time.unscaledDeltaTime; }
                        QualitySettings.vSyncCount = vs; Application.targetFrameRate = tfr; ms = acc / 30f * 1000f; sum += ms; nCore++;
                    }
                    else nFocus++;
                    man.Append((first ? "" : ",") + "{\"set\":\"" + set.name + "\",\"area\":\"" + (core ? q.area : "focus-" + set.name) + "\",\"file\":\"" + file + "\",\"ms\":" + ms.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture) + "}");
                    first = false;
                }
            }
            if (p.timelapse && _timelapse <= 0) _timelapse = Mathf.Clamp(p.timelapseFrames, 24, 288);
            if (_timelapse > 0 && p.sets != null)
                for (int f = 0; f < _timelapse; f++) { SetHour?.Invoke(24f * f / _timelapse); yield return StartCoroutine(Capture($"frame_{f:000}.png", log)); count(1); }
            File.WriteAllText(Path.Combine(_folder, "shot_plan.json"), man.Append("]}").ToString());
            log.AppendLine($"plan: {nCore} core + {nFocus} focus ({(focus.Count > 0 ? p.focus : "no focus")}), core frame time average {(nCore > 0 ? sum / nCore : 0f):0.0} ms");
            count(nCore + nFocus);
        }

        void Place(Pose p)
        {
            cam.transform.SetPositionAndRotation(p.position, Quaternion.Euler(p.euler));
        }

        IEnumerator Capture(string file, StringBuilder log)
        {
            for (int k = 0; k < settleFrames; k++) yield return null;
            yield return new WaitForEndOfFrame();
            Texture2D tex = ScreenCapture.CaptureScreenshotAsTexture();
            try
            {
                File.WriteAllBytes(Path.Combine(_folder, file), tex.EncodeToPNG());
                log.AppendLine(file);
            }
            catch (Exception ex)
            {
                log.AppendLine($"ERROR {file}: {ex.Message}");
            }
            finally
            {
                Destroy(tex);
            }
        }

        void Finish(string log, int saved)
        {
            File.WriteAllText(Path.Combine(_folder, "done.txt"),
                $"checkshots done {DateTime.UtcNow:yyyy-MM-ddTHH:mm:ssZ}\nsaved: {saved}\n{log}");
            Debug.Log($"[CheckShots] {saved} image(s) in {_folder}");
            Application.Quit();
        }

        /// <summary>A file-name-safe version of a pose name: letters, digits, '-' and '_' only.</summary>
        static string Flat(string s)
        {
            if (string.IsNullOrEmpty(s)) return "pose";
            var sb = new StringBuilder(s.Length);
            foreach (char c in s) sb.Append(char.IsLetterOrDigit(c) || c == '-' || c == '_' ? char.ToLowerInvariant(c) : '_');
            return sb.ToString();
        }
    }
}
