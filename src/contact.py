"""Exact analytic vertical contact computation between two piecewise-linear joints.

A joint is a sequence of (x, y) vertices sorted in non-decreasing x:
- `ceilingJoint`: upper boundary of the lower polygon (`lower.upperJoint`)
- `floorJoint`:   lower boundary of the upper polygon (`upper.lowerJoint`)

Consecutive points sharing the same x represent a vertical face (step) at that x.
Instead of dropping duplicate-x points (which distorts vertical faces into diagonals)
or nudging them by an epsilon (which depends on insertion order), we group each
x-coordinate into a station `(x, y_in, y_out, y_ext)` and run an O(n + m) two-pointer
sweep over the shared x-range.
"""

from math import inf


def _buildStations(joint, isCeiling: bool):
    """Compress a joint sorted by x into strictly-increasing x stations.

    Each station is `(x, y_in, y_out, y_ext)`:
      - `x`:     distinct x-coordinate
      - `y_in`:  y of the first point at x (incoming segment endpoint)
      - `y_out`: y of the last point at x (outgoing segment endpoint)
      - `y_ext`: max(y) at x if isCeiling else min(y) at x (vertical face extreme)
    """
    stations = []
    for pt in joint:
        px = float(pt[0])
        py = float(pt[1])
        if stations and px == stations[-1][0]:
            sx, y_in, _, y_ext = stations[-1]
            if isCeiling:
                if py > y_ext:
                    y_ext = py
            else:
                if py < y_ext:
                    y_ext = py
            stations[-1] = (sx, y_in, py, y_ext)
        else:
            stations.append((px, py, py, py))
    return stations


def _evalSegment(stations, idx: int, x: float) -> float:
    """Evaluate the non-vertical segment between stations[idx] and stations[idx + 1] at x."""
    x0, _, y0_out, _ = stations[idx]
    x1, y1_in, _, _ = stations[idx + 1]
    if x == x0:
        return y0_out
    if x == x1:
        return y1_in
    return y0_out + (y1_in - y0_out) * (x - x0) / (x1 - x0)


def computeContactDy(ceilingJoint, floorJoint):
    """Compute exact vertical translation `dy` to bring `floorJoint` into contact with `ceilingJoint`.

    Both joints are piecewise-linear functions of x that may contain vertical jumps
    (consecutive points with identical x). Returns `-gap`, where `gap` is the exact
    minimum vertical separation `floor_y(x) - ceiling_y(x)` over their shared x-range,
    or `None` if their x-ranges do not overlap.
    """
    c = _buildStations(ceilingJoint, isCeiling=True)
    f = _buildStations(floorJoint, isCeiling=False)
    nc = len(c)
    nf = len(f)
    if nc == 0 or nf == 0:
        return None

    # Shared x-range in O(1) without calling min/max over full arrays.
    lo = c[0][0] if c[0][0] > f[0][0] else f[0][0]
    hi = c[-1][0] if c[-1][0] < f[-1][0] else f[-1][0]
    if lo > hi:
        return None

    # Advance only the pointer whose joint starts before `lo` (no binary search needed).
    i = 0
    if c[0][0] < lo:
        while i + 1 < nc and c[i + 1][0] <= lo:
            i += 1

    j = 0
    if f[0][0] < lo:
        while j + 1 < nf and f[j + 1][0] <= lo:
            j += 1

    minGap = inf

    while True:
        cx = c[i][0]
        fx = f[j][0]

        # 1. Exact check at the current station x (handles vertical faces,
        #    coincident steps in both joints, and 3+ point vertical fingers).
        if cx == fx:
            gap = f[j][3] - c[i][3]
            if gap < minGap:
                minGap = gap
        elif cx > fx:
            # c[i] lies inside floor segment [f[j], f[j + 1]]
            gap = _evalSegment(f, j, cx) - c[i][3]
            if gap < minGap:
                minGap = gap
        else:
            # f[j] lies inside ceiling segment [c[i], c[i + 1]]
            gap = f[j][3] - _evalSegment(c, i, fx)
            if gap < minGap:
                minGap = gap

        # If either joint has no further segment, we just evaluated `hi` and are done.
        if i + 1 >= nc or j + 1 >= nf:
            break

        # 2. Exact check on the overlapping non-vertical sub-interval [xL, xR].
        #    Since both segments are linear on (xL, xR), the minimum separation
        #    is attained at xL+ or xR-.
        xL = cx if cx > fx else fx
        cNextX = c[i + 1][0]
        fNextX = f[j + 1][0]
        xR = cNextX if cNextX < fNextX else fNextX

        if xL < xR:
            gapL = _evalSegment(f, j, xL) - _evalSegment(c, i, xL)
            if gapL < minGap:
                minGap = gapL
            gapR = _evalSegment(f, j, xR) - _evalSegment(c, i, xR)
            if gapR < minGap:
                minGap = gapR

        # Advance whichever segment ends first (or both if they end together).
        if cNextX < fNextX:
            i += 1
        elif fNextX < cNextX:
            j += 1
        else:
            i += 1
            j += 1

    return -minGap
