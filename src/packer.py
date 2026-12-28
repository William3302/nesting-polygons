import numpy as np
import copy
from fastdtw import fastdtw

from src.contact import computeContactDy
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
        self.debugPlotDir = param.debugPlotDir
        self._packIndex = 0

    def pack(self, lowerPiece: "Piece", upperPiece: "Piece"):
        bestDthetaLower, bestDthetaUpper, bestDxUpper, bestDyUpper, _ = self._getBestPose(lowerPiece, upperPiece)
        print(bestDthetaLower, bestDthetaUpper, bestDxUpper, bestDyUpper)
        lowerPiece.rotate(bestDthetaLower)
        upperPiece.rotate(bestDthetaUpper)

        if self.debugPlotDir is not None:
            lowerSnap = PackingPoly(lowerPiece.polygon)
            lowerSnap.setUpperJoint()
            upperBefore = PackingPoly(upperPiece.polygon)
            upperBefore.adjustVertically(lowerSnap)
            upperBefore.setLowerJoint()

        upperPiece.translate(bestDxUpper, bestDyUpper)

        if self.debugPlotDir is not None:
            upperAfter = PackingPoly(upperPiece.polygon)
            upperAfter.setLowerJoint()
            exportPath = f"{self.debugPlotDir}/pack_{self._packIndex:03d}.png"
            utils.plotPackVerification(
                lowerSnap.polygon, upperBefore.polygon, upperAfter.polygon,
                lowerSnap.upperJoint, upperBefore.lowerJoint, upperAfter.lowerJoint,
                title=f"pack {self._packIndex}: rot=({bestDthetaLower}, {bestDthetaUpper}), dx={bestDxUpper}, dy={bestDyUpper:.2f}",
                exportPath=exportPath,
            )
            self._packIndex += 1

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