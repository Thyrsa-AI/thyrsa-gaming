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
