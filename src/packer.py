import numpy as np
import copy
from fastdtw import fastdtw

from src.piece import concatenatePiece, Piece, PackingPoly
from src.solveParam import SolveParam
import src.utils as utils

class NoValidPositioningException(Exception):
    def __init__(self, message="A valid piece positioning could not be found."):
        super().__init__(message)

class Packer:
    def __init__(self, param: SolveParam):
        self.dtheta = param.dtheta
        self.translationMetricType = param.transMetric
        self.rotationMetricType = param.rotMetric
        self.pageSize = param.pageSize

    def pack(self, lowerPiece: "Piece", upperPiece: "Piece", debug=False):
        bestDthetaLower, bestDthetaUpper, bestDxUpper, bestDyUpper, _ = self._getBestPose(lowerPiece, upperPiece, debug)  
        print(bestDthetaLower, bestDthetaUpper, bestDxUpper, bestDyUpper)
        lowerPiece.rotate(bestDthetaLower)
        upperPiece.rotate(bestDthetaUpper)
        upperPiece.translate(bestDxUpper, bestDyUpper)
        concatenated = concatenatePiece(lowerPiece, upperPiece)
        if debug:
            utils.plotComponents(concatenated, title='concatenated components', figsize=(6,6))
            utils.plotPiece(concatenated, title=f'concatenated piece, area={concatenated.getArea()}', figsize=(6,6))
        return concatenated

    def _getBestPose(self, lowerPiece: "Piece", upperPiece: "Piece", debug):
        lowerRotatedPolygons = lowerPiece.getAllRotations(self.dtheta)
        upperRotatedPolygons = upperPiece.getAllRotations(self.dtheta)

        for i in range(len(lowerRotatedPolygons)):
            lowerRotatedPolygons[i].setUpperJoint()
            upperRotatedPolygons[i].setLowerJoint()

        bestDxUpper = 0
        bestDyUpper = 0
        bestDthetaLower = 0
        bestDthetaUpper = 0
        bestMetric = float('inf')

        found = False

        for lower in lowerRotatedPolygons:
            for upper in upperRotatedPolygons:
                try:
                    translatedUpper, bestDx, bestDy = self._getBestTranslation(lower, upper, debug)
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


    def _getBestTranslation(self, lower: "PackingPoly", _upper: "PackingPoly", debug):
        upper = copy.deepcopy(_upper)
        initialDy = upper.adjustVertically(lower)

        minxLower, _, maxxLower, _ = lower.getBounds()
        minxUpper, _, maxxUpper, _ = upper.getBounds()
        bestDx = 0
        bestDy = 0
        bestMetric = float('inf')
        found = False


        start = int(minxLower - maxxUpper + 1)
        end = int(maxxLower - minxUpper - 1)
        samples = range(start, end, 5)
        # samples = np.linspace(start, end, num=min(20, abs(end - start) + 1), dtype=int)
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
              dtw = float('inf')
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