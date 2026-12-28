# About

This project is my Undergraduate Thesis from the Aeronautics Institute of Technology (ITA). It utilizes an algorithm based on heuristics to pack irregular polygons within the minimal amount of pages. The datasets used for this project are in the ./dataset folder.

# Setup

The requirements.txt contains all packages that you need to install to run this project. Specifically for Windows, it's a little bit tricky to install the cairosvg package (required if you want to add a new dataset). If you're running on Windows, you should:

1. Install Cairo for Windows (https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer)
2. Add folder with libcairo-2.dll (probably C:\Program Files\GTK3-Runtime Win64\bin) to PATH

# Add new datasets

1. Add your svg file with the pieces in the rawDataset folder
2. In the preprocessDataset.py script, add your dataset name in the supportedDatasets variable
3. Run the preprocessDataset.py script

# Run the algorithm

Create a ./results folder to store the results. Then run the src/main.py code. You can also use the make command for it.

You can customize the solution parameters by modifying the SolveParams object in main.py.

# Changelog

## 2026-12-18

- `packer.py`: `_getBestTranslation` no longer finds the vertical fit by moving the upper piece down one unit at a time and testing `polygon.intersects`. A new `computeContactDy` function computes the exact contact offset directly from the two joints (both are piecewise-linear `y(x)` functions, so the touching point is the maximum of their difference at a breakpoint), which is both exact and faster than the step-by-step search.
- `packer.py`: removed the `linear_interp` metric and `linearInterpolationDistance`. Comparing joints via interpolation is a way to *find* the vertical translation (now `computeContactDy`), not a way to *score* an already-fixed pose, so it had no place alongside `centroid`/`density`/`dtw`/`modifdtw` in `computeMetric`.
- `solver.py`: `_readDataset` now only picks up `.png` files instead of every file in the dataset folder, so a stray `.DS_Store` or `._*` file (created by macOS/Samba) doesn't get loaded as a piece and crash `cv2.imread`.
- `.gitignore`: ignore `.DS_Store` and `._*`.

### Validation

Full-pack sanity check on `dataset/smallHarryPotter` (7 pieces): old `_getBestTranslation` vs. the new `computeContactDy`, same dataset, same pose choices, same final packed layout, 3.7x-4.2x faster.

| metric    | final result (old vs new)                     | total time (old to new) |
|-----------|------------------------------------------------|---------------------------|
| centroid  | identical: area=23936.5, bounds=(0,0,186,208)  | 8.59s to 2.29s |
| modifdtw  | identical: area=23177.0, bounds=(0,0,182,231)  | 12.19s to 2.90s |

Before/after plots of the lower piece's `upperJoint` and the upper piece's `lowerJoint`, for 3 real piece pairs (full writeup in `BeforeandAfter/README.md`):

| | |
|---|---|
| ![pair 0](BeforeandAfter/joint_pair_0.png) | ![pair 1](BeforeandAfter/joint_pair_1.png) |
| ![pair 2](BeforeandAfter/joint_pair_2.png) | ![zoom on pair 0 contact point](BeforeandAfter/joint_pair_0_zoom.png) |

The zoom on pair 0's contact point confirms the two pieces only touch (`intersection_area=0.0`, `distance=0.0`, `overlaps=False`) — no actual polygon overlap, just tangency.

## 2026-12-19

- `packer.py`: `computeContactDy` now reads `gap = min(upperY - lowerY); return -gap` instead of `max(lowerY - upperY)` — same result, but `gap` is a plain, positive separation distance instead of a value whose sign only makes sense once you notice the array is all non-positive.
- `packer.py`: `_jointToXY` builds `x`/`y` and applies the duplicate-x nudge in a single pass over the joint, instead of two list comprehensions plus a separate loop.
- `packer.py`: `_sharedXRange` finds the shared x range in O(1) (no `max`/`min` over whole arrays needed, since each joint is already sorted) and clips each array to it with `np.searchsorted` (binary search) before the union, so `np.union1d`'s sort runs over the shared range only instead of each joint's full span.

### Validation

Checked whether the duplicate-x nudge (added 2026-12-18) depends on which of the two polygons (upper/lower) or which direction the step goes (up/down) — it doesn't: nudging never drops a point (unlike the old `np.unique`), so both y-values of a vertical face stay available as breakpoints regardless of which one is nudged. Confirmed directly: `computeContactDy` gives the identical result (`-70.0`) whether a duplicate pair is ordered (high, low) or (low, high). Also confirmed 3 consecutive points sharing the same x cascade correctly (each gets pushed one more `1e-6` than the previous, x stays strictly increasing, no point lost).

Re-ran the full correctness suite after the optimization (brute-force-vs-analytic contact tests, the `smallHarryPotter` full-pack sanity test, the order-independence and 3-point-cascade tests above): all identical to before the optimization.

Microbenchmark (200 synthetic joints, 15-60 points each, 2000 repetitions):

| function | before | after | gain |
|---|---|---|---|
| `_jointToXY` alone | 19.46 us/call | 11.16 us/call | ~43% |
| `computeContactDy` (full) | 72.03 us/call | 60.96 us/call | ~15% |

## 2026-12-26

- `packer.py`: `_jointToXY` no longer resolves a same-x duplicate by nudging the second point forward by `EPS_X`. It now collapses the tie to a single `(x, y)` pair, keeping `max(y)` when the joint is a ceiling (`lower.upperJoint`) and `min(y)` when it's a floor (`upper.lowerJoint`) — passed explicitly via a new `keep` argument. `EPS_X` is gone; there's no duplicate x left to nudge.
- `packer.py`: `computeContactDy`'s parameters are renamed `ceilingJoint`/`floorJoint` (was `lowerJoint`/`upperJoint`, which named them after *which polygon* they came from, not what role they play — the actual source of the bug below), and it calls `_jointToXY(ceilingJoint, keep='max')` / `_jointToXY(floorJoint, keep='min')`. The local variables `lowerY`/`upperY` are renamed `ceilingY`/`floorY` to match.

### Bug found and fixed

The 2026-12-19 entry above claimed the duplicate-x nudge was "order-independent... since nudging never drops either value", and validated that by checking a single joint's tie, in both insertion orders, against a smooth opposing joint. That check was correct as far as it went, but incomplete: it never tried a duplicate x **in both joints at once**.

When the lower polygon's ceiling and the upper polygon's floor both have a vertical step at the *exact same x*, both got nudged by the same `EPS_X`, landing at the same two x positions (`x` and `x + 1e-6`). Which of the two y's from one joint ends up paired against which of the two y's from the other, at those two positions, then depends only on each array's insertion order — which `joint.py`'s `extractLowerJoint`/`extractUpperJoint` builds by walking the polygon boundary in *opposite* directions, so it is not something that matches up by construction. Reproduced directly: with a ceiling stepping between y=2 and y=6 and a floor stepping between y=1 and y=5 at the same x, the true worst-case overlap is always `max(ceiling) - min(floor) = 6 - 1 = 5`, but the old nudge returned `5.0` for 2 of the 4 step-direction combinations and `1.0` (understating the overlap by 4 units) for the other 2:

| ceiling step | floor step | old nudge (`dy`) | correct (`dy`) |
|---|---|---|---|
| up (2→6)   | up (1→5)   | 1.0 (wrong) | 5.0 |
| up (2→6)   | down (5→1) | 5.0 | 5.0 |
| down (6→2) | up (1→5)   | 5.0 | 5.0 |
| down (6→2) | down (5→1) | 1.0 (wrong) | 5.0 |

An understated `dy` means `_getBestTranslation` would stop the upper piece's descent before true contact, letting the two pieces physically overlap without the algorithm noticing — exactly the `NoValidPositioningException` / page-overlap class of bug the rest of the pipeline is trying to avoid.

The fix (collapsing each tie to `max` for the ceiling joint and `min` for the floor joint, instead of nudging by array order) removes the ambiguous pairing altogether: after collapsing, each joint has at most one y per x, so there is nothing left for insertion order to affect.

### Validation

A throwaway `validate_contact_fix.py` script (not committed) checked:

1. Single-joint tie (step up / step down) against a smooth opposing joint — unaffected by the fix, still correct (`dy=2.0` either way), matching the one thing the 2026-12-19 validation did check.
2. All 4 ceiling-step × floor-step combinations with a coincident tie at the same x — all 4 now give the correct `dy=5.0` (confirmed the old code gives `1.0` for 2 of them by re-running the same script against the pre-fix code via `git stash`).
3. Three points sharing the same x (a thin "finger" that steps up then down) against a smooth opposing joint — still correct (`dy=2.0`), confirming the chained-duplicate case was never the actual problem; the coincident-tie-in-both-joints case was.
4. `_jointToXY` directly: confirms a duplicate x collapses to one point, with `y` equal to the max (ceiling) or min (floor) of the tied values.
5. A no-duplicate case, as a plain regression check.

Full-pack sanity check on `dataset/smallHarryPotter` (same one used in the 2026-12-18 entry), re-run against the fixed code — identical to the previously documented baseline, confirming the fix doesn't change behavior on this dataset's (non-pathological) pieces:

| metric    | area (before/baseline = after) | bounds (before/baseline = after) |
|-----------|-------------------------------|-----------------------------------|
| centroid  | 23936.5                        | (0, 0, 186, 208) |
| modifdtw  | 23177.0                        | (0, 0, 182, 231) |

## 2026-12-28

- `src/contact.py` & `src/packer.py`: replaced `_jointToXY` + `_sharedXRange` + `np.interp` with an exact $O(n + m)$ two-pointer segment sweep (`computeContactDy`). Collapsing duplicate-`x` points into a single `(x, y)` (even keeping `max`/`min`) distorted vertical faces `a -> b -> c` into diagonal segments on one side of the step (either creating a phantom ramp or cutting off part of the polygon). The new sweep groups each distinct `x` into a station `(x, y_in, y_out, y_ext)`, preserving both incoming/outgoing segment endpoints and checking vertical face extremes at every station — with no `np.interp`, no `np.union1d`, and no binary search.
- `src/solveParam.py`, `src/utils.py`, `src/packer.py`: added an optional `debugPlotDir` flag to `SolveParam` (disabled by default for speed) and `utils.plotPackVerification`, plotting the lower polygon in light blue + `upperJoint` in dark blue with markers, and the upper polygon in light green + `lowerJoint` in dark green with markers.
- `BeforeandAfter/contact_dy_explanation.svg`: added an explanatory vector diagram documenting analytic vertical contact and vertical-step preservation.
- `src/tests/testContactDy.py`: added 10 unit tests covering step-up/step-down vertical faces (left, right, and on-wall contact), floor steps, all 4 coincident-step combinations, 3-point vertical fingers, disjoint/touching ranges, and 150 randomized polylines verified against exact segment-vs-segment brute-force.
- `scripts/benchmark_vs_othon.py`: added a benchmark script to compare the new analytic sweep directly against Othon's original step-by-step search (commit `0a1b5d2`) on `mediumHarryPotter` and `harryPotter` (pages, bounds/areas, overlap check, and speedup).

