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
