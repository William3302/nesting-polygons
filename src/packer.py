import numpy as np
import copy
from fastdtw import fastdtw

from src.piece import concatenatePiece, Piece, PackingPoly
from src.solveParam import SolveParam
import src.utils as utils

INF = 100000000

RIGID_DTW_STEP_MM = 1.0
RIGID_DTW_MIN_POINTS = 10

class NoValidPositioningException(Exception):
    def __init__(self, message="A valid piece positioning could not be found."):
        super().__init__(message)

class Packer:
    def __init__(self, param: SolveParam):
        self.dtheta = param.dtheta
        self.translationMetricType = param.transMetric
        self.rotationMetricType = param.rotMetric
        self.pageSize = param.pageSize

    def pack(self, lowerPiece: "Piece", upperPiece: "Piece"):
        bestDthetaLower, bestDthetaUpper, bestDxUpper, bestDyUpper, _ = self._getBestPose(lowerPiece, upperPiece)  
        print(bestDthetaLower, bestDthetaUpper, bestDxUpper, bestDyUpper)
        lowerPiece.rotate(bestDthetaLower)
        upperPiece.rotate(bestDthetaUpper)
        upperPiece.translate(bestDxUpper, bestDyUpper)
        concatenated = concatenatePiece(lowerPiece, upperPiece)
        return concatenated

    def _getBestPose(self, lowerPiece: "Piece", upperPiece: "Piece"):
        lowerRotatedPolygons = lowerPiece.getAllRotations(self.dtheta)
        upperRotatedPolygons = upperPiece.getAllRotations(self.dtheta)

        for i in range(len(lowerRotatedPolygons)):
            lowerRotatedPolygons[i].setUpperJoint()
            upperRotatedPolygons[i].setLowerJoint()

        bestDxUpper = 0
        bestDyUpper = 0
        bestDthetaLower = 0
        bestDthetaUpper = 0
        bestMetric = INF

        found = False

        for lower in lowerRotatedPolygons:
            for upper in upperRotatedPolygons:
                try:
                    translatedUpper, bestDx, bestDy = self._getBestTranslation(lower, upper)
                    found = True
                    poseMetric = computeMetric(lower, translatedUpper, self.rotationMetricType)
                    if poseMetric < bestMetric:
                        bestMetric = poseMetric
                        bestDxUpper = bestDx
                        bestDyUpper = bestDy
                        bestDthetaLower = lower.angle
                        bestDthetaUpper = upper.angle
                except NoValidPositioningException:
                    continue
        
        if not found:
            print("not found")
            raise NoValidPositioningException

        return bestDthetaLower, bestDthetaUpper, bestDxUpper, bestDyUpper, bestMetric


    def _getBestTranslation(self, lower: "PackingPoly", _upper: "PackingPoly"):
        upper = copy.deepcopy(_upper)
        initialDy = upper.adjustVertically(lower)

        if self.translationMetricType == 'rigid_vector_dtw':
            return self._getBestTranslationRigidVectorDTW(lower, upper, initialDy)

        minxLower, _, maxxLower, _ = lower.getBounds()
        minxUpper, _, maxxUpper, _ = upper.getBounds()
        bestDx = 0
        bestDy = 0
        bestMetric = INF
        found = False


        start = int(minxLower - maxxUpper + 1)
        end = int(maxxLower - minxUpper - 1)
        samples = range(start, end, 5)
        # samples = np.linspace(start, end, num=min(20, abs(end - start) + 1), dtype=int)
        for dx in samples:
            positionedUpper = copy.deepcopy(upper)
            positionedUpper.translate(xoff=dx, yoff=0)

            dy = computeContactDy(lower.upperJoint, positionedUpper.lowerJoint)
            if dy is None:
                continue
            positionedUpper.translate(xoff=0, yoff=dy)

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

    def _getBestTranslationRigidVectorDTW(self, lower: "PackingPoly", upper: "PackingPoly", initialDy):
        # Instead of sampling dx every 5 units and calling computeContactDy
        # at each one, rigidVectorDTW reads the full (dx, dy) displacement
        # off the joints directly, from the open-begin/open-end diagonal
        # where lower.upperJoint - upper.lowerJoint is most nearly constant
        # (i.e. the longest run where the two curves are congruent after a
        # single rigid shift). a=lower's joint (fixed reference), b=upper's
        # joint (the one being moved), so v_bar = mean(a - b) is exactly the
        # translation that brings upper's joint onto lower's. computeContactDy
        # is still the final word on contact: it corrects whatever gap/overlap
        # v_bar's average leaves.
        _, lowerJointResampled = lower.resample_uniform(step_mm=RIGID_DTW_STEP_MM)
        upperJointResampled, _ = upper.resample_uniform(step_mm=RIGID_DTW_STEP_MM)

        vBar, _, length = rigidVectorDTW(lowerJointResampled, upperJointResampled, min_points=RIGID_DTW_MIN_POINTS)
        if vBar is None or length == 0:
            raise NoValidPositioningException

        dx, dy = float(vBar[0]), float(vBar[1])
        positionedUpper = copy.deepcopy(upper)
        positionedUpper.translate(xoff=dx, yoff=dy)

        contactDy = computeContactDy(lower.upperJoint, positionedUpper.lowerJoint)
        if contactDy is None:
            raise NoValidPositioningException
        positionedUpper.translate(xoff=0, yoff=contactDy)
        dy += contactDy

        if not self._fitsInPage(positionedUpper.getBounds(), lower.getBounds()):
            raise NoValidPositioningException

        return positionedUpper, dx, dy + initialDy

    def _fitsInPage(self, upperPieceBounds, lowerPieceBounds):
        minxLower, minyLower, maxxLower, maxyLower = lowerPieceBounds
        minxUpper, minyUpper, maxxUpper, maxyUpper = upperPieceBounds

        width = max(maxxLower, maxxUpper) - min(minxLower, minxUpper)
        height = max(maxyLower, maxyUpper) - min(minyLower, minyUpper)

        return self.pageSize[0] > width and self.pageSize[1] > height or self.pageSize[1] > width and self.pageSize[0] > height

EPS_X = 1e-6

def _jointToXY(joint):
    # joint points come already sorted by x. A repeated x marks a vertical
    # face of the polygon; nudging it instead of dropping it (np.unique did)
    # keeps that near-vertical edge instead of replacing it with a long,
    # overly pessimistic straight line to the next distinct x. Done in a
    # single pass over joint instead of two list comprehensions plus a
    # separate nudge loop.
    n = len(joint)
    x = np.empty(n, dtype=float)
    y = np.empty(n, dtype=float)
    prevX = -np.inf
    for i, (px, py) in enumerate(joint):
        if px <= prevX:
            px = prevX + EPS_X
        x[i] = px
        y[i] = py
        prevX = px
    return x, y

def _sharedXRange(x1, x2):
    # Both x1/x2 are already sorted, so the x range they share can be found
    # in O(1), and each can be clipped to it with a binary search instead of
    # a full boolean mask. Clipping before the union keeps np.union1d's sort
    # over just the shared range instead of each array's full span.
    if len(x1) < 2 or len(x2) < 2:
        return None
    lo = x1[0] if x1[0] > x2[0] else x2[0]
    hi = x1[-1] if x1[-1] < x2[-1] else x2[-1]
    if lo > hi:
        return None
    x1c = x1[np.searchsorted(x1, lo):np.searchsorted(x1, hi, side='right')]
    x2c = x2[np.searchsorted(x2, lo):np.searchsorted(x2, hi, side='right')]
    xs = np.union1d(x1c, x2c)
    return xs if len(xs) > 0 else None

def computeContactDy(lowerJoint, upperJoint):
    # lowerJoint/upperJoint are piecewise-linear y(x) functions. The first
    # contact when descending is at the x with the smallest separation
    # (upperY - lowerY); that minimum of a piecewise-linear function is
    # attained at one of its breakpoints, so no need to step the piece down
    # one unit at a time and test polygon.intersects.
    x1, y1 = _jointToXY(lowerJoint)
    x2, y2 = _jointToXY(upperJoint)
    xs = _sharedXRange(x1, x2)
    if xs is None:
        return None

    lowerY = np.interp(xs, x1, y1)
    upperY = np.interp(xs, x2, y2)
    gap = float(np.min(upperY - lowerY))
    return -gap

def rigidVectorDTW(A, B, min_points=RIGID_DTW_MIN_POINTS):
    # A, B: uniformly resampled joints (step_mm apart), shapes (m, 2)/(n, 2).
    # For every open-begin/open-end diagonal of the (m, n) grid of vectors
    # d_ij = a_i - b_j -- i.e. every constant offset k = i - j -- score how
    # rigid that alignment is: Custo = (1/L^2) * sum(||d - v_bar||^2), v_bar
    # being the diagonal's mean vector. A low cost means a long run where A
    # and B are the same curve shifted by one fixed (dx, dy): a rigid match,
    # unlike elastic DTW which also rewards local warping.
    A = np.asarray(A, dtype=float)
    B = np.asarray(B, dtype=float)
    m, n = len(A), len(B)

    bestVBar = None
    bestCost = INF
    bestLength = 0

    for k in range(-(n - 1), m):
        iStart = max(0, k)
        iEnd = min(m - 1, n - 1 + k)
        length = iEnd - iStart + 1
        if length < min_points:
            continue

        idxI = np.arange(iStart, iEnd + 1)
        idxJ = idxI - k
        d = A[idxI] - B[idxJ]
        vBar = d.mean(axis=0)
        cost = np.sum((d - vBar) ** 2) / (length ** 2)

        if cost < bestCost:
            bestCost = cost
            bestVBar = vBar
            bestLength = length

    return bestVBar, bestCost, bestLength

def computeMetric(lower: "PackingPoly", upper: "PackingPoly", metricType: str):
    match metricType:
        case 'rigid_vector_dtw':
          _, lowerJointResampled = lower.resample_uniform(step_mm=RIGID_DTW_STEP_MM)
          upperJointResampled, _ = upper.resample_uniform(step_mm=RIGID_DTW_STEP_MM)
          _, cost, length = rigidVectorDTW(lowerJointResampled, upperJointResampled)
          if length == 0:
              return INF / 2
          return cost
        case 'modifdtw':
          l1 = list(upper.lowerJoint)
          l2 = list(lower.upperJoint)
          start_x = max(l1[0][0], l2[0][0])
          end_x   = min(l1[-1][0], l2[-1][0])
          l1 = [p for p in l1 if start_x <= p[0] <= end_x]
          l2 = [p for p in l2 if start_x <= p[0] <= end_x]
          dtw, _ = fastdtw(l1, l2)
          n = len(l1 + l2)
          if n <= 10:
              dtw = INF / 2
          dtw /= n ** 2
          # utils.plotMultipolygon([lower.polygon, upper.polygon], points=l1+l2, title=f'dtw={dtw}')
          return dtw
        case 'dtw':
          dtw, _ = fastdtw(upper.lowerJoint, lower.upperJoint)
          return dtw
        case 'centroid':
            return computeDistanceBetweenCentroids(upper, lower)
        case 'density':
            return -getBoundingBoxDensity(upper, lower)
    raise Exception

def computeDistanceBetweenCentroids(pl1: "PackingPoly", pl2: "PackingPoly"):
    x1, y1 = pl1.getCentroid()
    x2, y2 = pl2.getCentroid()
    return np.linalg.norm(np.array([x1[0], y1[0]])-np.array([x2[0], y2[0]]))

def getBoundingBoxDensity(pl1: "PackingPoly", pl2: "PackingPoly"):
    minx1, miny1, maxx1, maxy1 = pl1.getBounds()
    minx2, miny2, maxx2, maxy2 = pl2.getBounds()
    minx = min(minx1, minx2)
    miny = min(miny1, miny2)
    maxx = max(maxx1, maxx2)
    maxy = max(maxy1, maxy2)
    height = maxy - miny
    width = maxx - minx
    density = (pl1.getArea() + pl2.getArea()) / (height * width)

    return density