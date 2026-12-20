import math, os, subprocess, sys, tempfile, unittest
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
import pop_test, handoff_check


class PopTest(unittest.TestCase):
    def day(self, n=144):
        return [0.5 + 0.4 * math.sin(2 * math.pi * i / n) for i in range(n)]

    def test_smooth_day_is_clean(self):
        self.assertEqual(pop_test.find_pops(self.day(), cyclic=True), [])

    def test_one_frame_jump_is_found(self):
        v = self.day()
        for i in range(72, 144):
            v[i] += 0.08          # a palette switch: everything after frame 72 jumps
        self.assertEqual([i for i, _ in pop_test.find_pops(v)], [71])
        # as a loop, the wrap from frame 143 back to frame 0 jumps back down: a second pop
        self.assertEqual([i for i, _ in pop_test.find_pops(v, cyclic=True)], [71, 143])

    def test_flat_or_short_input(self):
        self.assertEqual(pop_test.find_pops([0.3] * 10), [])
        self.assertEqual(pop_test.find_pops([0.1, 0.9]), [])


class PopTestExample(unittest.TestCase):
    """The fixtures in examples/pop-test/ and the output shown in its README."""
    EXAMPLE = os.path.join(ROOT, "examples", "pop-test")

    def run_fixture(self, name):
        return subprocess.run(
            [sys.executable, os.path.join(ROOT, "tools", "pop_test.py"),
             "--values", os.path.join(self.EXAMPLE, name)],
            capture_output=True, text=True)

    def test_smooth_fixture_passes(self):
        r = self.run_fixture("smooth.txt")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("pop_test: CLEAN", r.stdout)
        self.assertNotIn("POP", r.stdout)

    def test_pop_fixture_fails_at_frame_89(self):
        r = self.run_fixture("pop.txt")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("POP 89 -> 90", r.stdout)
        self.assertIn("pop_test: 1 pop(s)", r.stdout)

    def test_pop_fixture_is_the_smooth_curve_plus_one_switch(self):
        def load(name):
            with open(os.path.join(self.EXAMPLE, name)) as f:
                return [float(x) for x in f.read().split()]
        smooth, pop = load("smooth.txt"), load("pop.txt")
        self.assertEqual(len(smooth), 144)
        self.assertEqual(len(pop), 144)
        offsets = [round(p - s, 4) for s, p in zip(smooth, pop)]
        self.assertEqual(offsets[:90], [0.0] * 90)
        self.assertEqual(offsets[90:], [0.08] * 54)


class HandoffCheck(unittest.TestCase):
    def test_repo_example_passes(self):
        self.assertEqual(handoff_check.main(["--root", ROOT]), 0)

    def entry(self, body):
        d = tempfile.mkdtemp()
        f = os.path.join(d, "IN-FLIGHT.md")
        with open(f, "w") as fh:
            fh.write("# In flight\n\n```\n## template\n**Goal:** <x>\n```\n\n## 2026-12-09 - Dune Runner: test\n" + body)
        with open(os.path.join(d, "STATE.md"), "w") as fh:
            fh.write("x")
        return d, f

    def test_missing_proof_fails(self):
        d, f = self.entry("**Goal:** g\n**State:** s\n**Next:** n\n**Paths:** `STATE.md`\n**Lanes:** l\n**Open items:** o\n")
        self.assertTrue(any("Proof" in p for p in handoff_check.check(f, d)))

    def test_bad_paths_fail(self):
        d, f = self.entry("**Goal:** g\n**State:** s\n**Next:** n\n**Paths:** `nope.md`, `/abs/STATE.md`\n"
                          "**Proof:** SEEN: x. REPORTED: none.\n**Lanes:** l\n**Open items:** o\n")
        p = handoff_check.check(f, d)
        self.assertTrue(any("does not exist" in x for x in p))
        self.assertTrue(any("relative" in x for x in p))

    def test_complete_entry_passes(self):
        d, f = self.entry("**Goal:** g\n**State:** s\n**Next:** n\n**Paths:** `STATE.md`\n"
                          "**Proof:** SEEN: shots. REPORTED: build log.\n**Lanes:** l\n**Open items:** o\n")
        self.assertEqual(handoff_check.check(f, d), [])


if __name__ == "__main__":
    unittest.main()
