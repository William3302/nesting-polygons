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



