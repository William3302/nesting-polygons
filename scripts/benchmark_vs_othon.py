"""Benchmark the exact two-pointer computeContactDy against Othon's original
step-by-step vertical search (commit 0a1b5d2) on mediumHarryPotter and harryPotter.

Usage (from repository root):
    python3 -m scripts.benchmark_vs_othon
    python3 -m scripts.benchmark_vs_othon --datasets mediumHarryPotter harryPotter --metrics centroid
    python3 -m scripts.benchmark_vs_othon --datasets smallHarryPotter mediumHarryPotter --plot-dir BeforeandAfter/verification
"""

import argparse
import copy
import time
from shapely.geometry import Polygon

from src.packer import Packer, NoValidPositioningException, computeMetric, INF
from src.solveParam import SolveParam
from src.solver import SimpleSolver


def _othon_get_best_translation(self, lower, _upper):
    """Exact reproduction of Othon's _getBestTranslation from commit 0a1b5d2."""
    upper = copy.deepcopy(_upper)
    initialDy = upper.adjustVertically(lower)

    minxLower, _, maxxLower, _ = lower.getBounds()
    minxUpper, _, maxxUpper, _ = upper.getBounds()
    bestDx = 0
    bestDy = 0
    bestMetric = INF
    found = False

    start = int(minxLower - maxxUpper + 1)
    end = int(maxxLower - minxUpper - 1)
    samples = range(start, end, 5)
    for dx in samples:
        positionedUpper = copy.deepcopy(upper)
        positionedUpper.translate(xoff=dx, yoff=0)
        dy = 0
        while not lower.polygon.intersects(positionedUpper.polygon):
            positionedUpper.translate(xoff=0, yoff=-1)
            dy -= 1

        if not self._fitsInPage(positionedUpper.getBounds(), lower.getBounds()):
            continue

        found = True
        metric = computeMetric(lower, positionedUpper, self.translationMetricType)
        if metric < bestMetric:
            bestMetric = metric
            bestDx = dx
            bestDy = dy

    if not found:
        raise NoValidPositioningException

    upper.translate(xoff=bestDx, yoff=bestDy)
    return upper, bestDx, bestDy + initialDy


def _check_page_overlaps(page):
    """Return (num_overlaps, max_overlap_area) among the page's components."""
    comps = [page.components] if isinstance(page.components, Polygon) else list(page.components.geoms)
    overlaps = 0
    max_area = 0.0
    for i in range(len(comps)):
        for j in range(i + 1, len(comps)):
            inter = comps[i].intersection(comps[j])
            area = inter.area
            if area > 1e-6:
                overlaps += 1
                if area > max_area:
                    max_area = area
    return overlaps, max_area


def run_once(dataset: str, metric: str, use_othon: bool, dtheta: int, piece_set: str, plot_dir=None):
    orig_method = Packer._getBestTranslation
    if use_othon:
        Packer._getBestTranslation = _othon_get_best_translation
    try:
        param = SolveParam(
            dataset=dataset,
            dtheta=dtheta,
            translation=metric,
            rotation=metric,
            pieceSet=piece_set,
            pageSize=(210, 297),
            dpi=96,
            solverType='simple',
            debugPlotDir=plot_dir,
        )
        solver = SimpleSolver(param, './dataset/')
        t0 = time.perf_counter()
        pages = solver.solve()
        elapsed = time.perf_counter() - t0
    finally:
        Packer._getBestTranslation = orig_method

    summary = []
    total_overlaps = 0
    max_overlap = 0.0
    for idx, page in enumerate(pages, 1):
        ov, max_a = _check_page_overlaps(page)
        total_overlaps += ov
        max_overlap = max(max_overlap, max_a)
        bounds = tuple(round(v, 2) for v in page.getBounds())
        summary.append({
            'page': idx,
            'area': round(page.getArea(), 2),
            'bounds': bounds,
            'overlaps': ov,
        })
    return {
        'elapsed': elapsed,
        'num_pages': len(pages),
        'pages': summary,
        'total_overlaps': total_overlaps,
        'max_overlap_area': max_overlap,
    }


def main():
    parser = argparse.ArgumentParser(description="Compare new analytic sweep vs Othon's original solver.")
    parser.add_argument('--datasets', nargs='+', default=['mediumHarryPotter', 'harryPotter'])
    parser.add_argument('--metrics', nargs='+', default=['centroid'])
    parser.add_argument('--dtheta', type=int, default=90)
    parser.add_argument('--piece-set', default='smallest-first')
    parser.add_argument('--plot-dir', default=None, help='Optional directory to save verification plots for the new solver')
    args = parser.parse_args()

    print(f"{'Dataset':<20} {'Metric':<10} {'Pages (Old/New)':<16} {'Time Old (s)':<14} {'Time New (s)':<14} {'Speedup':<10} {'Overlaps (New)'}")
    print("-" * 102)

    for dataset in args.datasets:
        for metric in args.metrics:
            old_res = run_once(dataset, metric, use_othon=True, dtheta=args.dtheta, piece_set=args.piece_set)
            pdir = f"{args.plot_dir}/{dataset}_{metric}" if args.plot_dir else None
            new_res = run_once(dataset, metric, use_othon=False, dtheta=args.dtheta, piece_set=args.piece_set, plot_dir=pdir)
            speedup = old_res['elapsed'] / new_res['elapsed'] if new_res['elapsed'] > 0 else float('inf')

            print(
                f"{dataset:<20} {metric:<10} "
                f"{old_res['num_pages']}/{new_res['num_pages']:<14} "
                f"{old_res['elapsed']:<14.2f} {new_res['elapsed']:<14.2f} "
                f"{speedup:<10.2f}x {new_res['total_overlaps']} (max={new_res['max_overlap_area']:.4f})"
            )
            print("  Old pages:", old_res['pages'])
            print("  New pages:", new_res['pages'])


if __name__ == '__main__':
    main()
