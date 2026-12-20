# Pop-test example

Two ready-made value files for [`tools/pop_test.py`](../../tools/pop_test.py). Each file has 144 luminance values, one per line: a full day cycle with one frame every 10 game minutes, starting at midnight. No images or Pillow needed.

- `smooth.txt`: a smooth day cycle, from 0.1000 at midnight to 0.9000 at noon and back. It passes.
- `pop.txt`: the same curve with a palette switch after frame 89. Every later value is 0.08 brighter, so the step from frame 89 to frame 90 jumps. It fails.

Run both from the repository root:

```bash
python3 tools/pop_test.py --values examples/pop-test/smooth.txt
```

```text
pop_test: 144 frames, luminance range 0.8000, pop threshold 0.0200 and 3x neighbours
pop_test: CLEAN
```

Exit code: **0**

```bash
python3 tools/pop_test.py --values examples/pop-test/pop.txt
```

```text
pop_test: 144 frames, luminance range 0.8000, pop threshold 0.0200 and 3x neighbours
  POP 89 -> 90: step 0.0679 (0.7949 -> 0.8628)
pop_test: 1 pop(s)
```

Exit code: **1**

The step from frame 89 to 90 is 0.0679. That is more than the pop threshold (0.0200, which is 2.5% of the day's range of 0.8000) and more than 3 times the neighbouring steps, so it is flagged. The smooth curve has big steps around sunrise and sunset too, but they grow and shrink gradually, so none of them stands out.

Because these curves use luminance only, a hue shift that keeps the same brightness (for example orange turning to blue at equal luminance) would not be flagged. Watch the time-lapse as well. See [the day/night pops lesson](../../docs/lessons/day-night-pops.md).

`tests/test_tools.py` runs both files, so the outputs above stay true.
