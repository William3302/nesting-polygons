import numpy as np
import copy
from fastdtw import fastdtw

from src.piece import concatenatePiece, Piece, PackingPoly
from src.solveParam import SolveParam
import src.utils as utils

INF = 100000000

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
    
    def _fitsInPage(self, upperPieceBounds, lowerPieceBounds):
        minxLower, minyLower, maxxLower, maxyLower = lowerPieceBounds
        minxUpper, minyUpper, maxxUpper, maxyUpper = upperPieceBounds

        width = max(maxxLower, maxxUpper) - min(minxLower, minxUpper)
        height = max(maxyLower, maxyUpper) - min(minyLower, minyUpper)

        return self.pageSize[0] > width and self.pageSize[1] > height or self.pageSize[1] > width and self.pageSize[0] > height

def _jointToXY(joint, keep):
    # joint points come already sorted by x. A repeated x marks a vertical
    # face of the polygon, and np.interp needs a strictly increasing x, so
    # the duplicate has to be resolved to one (x, y) pair. Which of the two
    # y's is safe to keep depends on the joint's role, not on which point
    # happens to come first in the array (that order is just an artifact of
    # which direction extractLowerJoint/extractUpperJoint walked the
    # polygon boundary in): a ceiling joint (keep='max') must never
    # understate how high its material reaches at that x, and a floor
    # joint (keep='min') must never understate how low its material
    # reaches, or computeContactDy could let the two polygons overlap.
    # Collapsing the tie outright (instead of nudging it apart by an
    # epsilon, as before) also removes a real bug: with both joints having
    # an epsilon-identical duplicate at the same x, the nudge paired
    # whichever y happened to land first in each array, which for half of
    # the upper/lower x step-up/step-down combinations paired the wrong
    # two y's and understated the true overlap (see README Changelog).
    pick = max if keep == 'max' else min
    x = []
    y = []
    for px, py in joint:
        if x and px == x[-1]:
            y[-1] = pick(y[-1], py)
        else:
            x.append(px)
            y.append(py)
    return np.asarray(x, dtype=float), np.asarray(y, dtype=float)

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

def computeContactDy(ceilingJoint, floorJoint):
    # ceilingJoint (the lower polygon's upperJoint) and floorJoint (the
    # upper polygon's lowerJoint) are piecewise-linear y(x) functions. The
    # first contact when descending is at the x with the smallest
    # separation (floorY - ceilingY); that minimum of a piecewise-linear
    # function is attained at one of its breakpoints, so no need to step
    # the piece down one unit at a time and test polygon.intersects.
    x1, y1 = _jointToXY(ceilingJoint, keep='max')
    x2, y2 = _jointToXY(floorJoint, keep='min')
    xs = _sharedXRange(x1, x2)
    if xs is None:
        return None

    ceilingY = np.interp(xs, x1, y1)
    floorY = np.interp(xs, x2, y2)
    gap = float(np.min(floorY - ceilingY))
    return -gap

def computeMetric(lower: "PackingPoly", upper: "PackingPoly", metricType: str):
    match metricType:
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