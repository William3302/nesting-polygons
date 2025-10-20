from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
import numpy as np
from typing import List

from src.concaveHull import ConcaveHull, getPolygonFromImage
from src.joint import extractLowerJoint, extractUpperJoint
import src.utils as utils

    class PackingPoly:
        def __init__(self, polygon: Polygon):
            if not isinstance(polygon, Polygon):
                raise TypeError("Expected a shapely.geometry.Polygon")

            self.polygon = polygon
            self.lowerJoint = None
            self.upperJoint = None
            self.angle = 0

        def setLowerJoint(self):
            self.lowerJoint = extractLowerJoint(self.polygon)

        def setUpperJoint(self):
            self.upperJoint = extractUpperJoint(self.polygon)

        def translate(self, xoff=0, yoff=0):
            self.polygon = affinity.translate(self.polygon, xoff=xoff, yoff=yoff)
            if self.lowerJoint is not None:
                self.lowerJoint += np.array([xoff, yoff])
            if self.upperJoint is not None:
                self.upperJoint += np.array([xoff, yoff])

        def rotate(self, angle):
            self.polygon = affinity.rotate(self.polygon, angle, origin='center')

            angleRadians = np.radians(angle)
            rotationMatrix = np.array([
                [np.cos(angleRadians), -np.sin(angleRadians)],
                [np.sin(angleRadians),  np.cos(angleRadians)]
            ])
            center = self.getCenter()

            if self.lowerJoint is not None:
                self.lowerJoint = (self.lowerJoint - center) @ rotationMatrix.T + center
            if self.upperJoint is not None:
                self.upperJoint = (self.upperJoint - center) @ rotationMatrix.T + center


        def getAllRotations(self, dtheta) -> List["PackingPoly"]:
            allRotations = []
            for angle in range(0, 360, dtheta):
                rotated = PackingPoly(polygon=self.polygon)
                rotated.rotate(angle)
                rotated.angle = angle
                allRotations.append(rotated)
            return allRotations

        def getBounds(self):
            """
            Get the bounding box as (minx, miny, maxx, maxy).
            """
            return self.polygon.bounds


        def getCenter(self):
            minx, miny, maxx, maxy = self.polygon.bounds
            return np.array([(minx + maxx) / 2, (miny + maxy) / 2])

        def getCoords(self):
            return list(self.polygon.exterior.coords)

        def getCentroid(self):
            return self.polygon.centroid.coords.xy

        def getArea(self):
            return self.polygon.area

        def adjustVertically(self, lower: "PackingPoly"):
            _, _, _, maxyLower = lower.getBounds()
            _, miny, _, _ = self.getBounds()
            dy = abs(miny - maxyLower)
            if(miny > maxyLower):
                dy *= -1
            self.translate(0, dy)
            return dy

    class Piece(PackingPoly):
        def __init__(self, polygon: Polygon = None, componentPath = '', imagePath = '', dpi=96.0):
            if polygon is not None:
                super().__init__(polygon)
            else:
                self._setPolygonFromImage(componentPath)

            if imagePath != '':
                self.images = MultiPolygon([getPolygonFromImage(imagePath)])
                self.alpha = dpi/96 * 3.7795

            self.components = MultiPolygon([self.polygon])

        def _setPolygonFromImage(self, path):
            super().__init__(getPolygonFromImage(path))

        def getComponentsArea(self):
            area = 0
            self.components.area
            return area

        def getMultiPolygon(self):
            multiPolygon = MultiPolygon()
            for component in self.components:
                multiPolygon = multiPolygon.union(component.polygon)
            return multiPolygon

        def translate(self, xoff=0, yoff=0):
            super().translate(xoff, yoff)
            self.components = affinity.translate(self.components, xoff, yoff)
            if self.images != None:
                self.images = affinity.translate(self.images, xoff*self.alpha, yoff*self.alpha)

        def rotate(self, angle):
            super().rotate(angle)
            self.components = affinity.rotate(self.components, angle, "center")
            if self.images != None:
                self.images = affinity.rotate(self.images, angle, "center")

        def setToOrigin(self):
            minx, miny, _, _ = self.getBounds()
            self.translate(-minx, -miny)

    def concatenatePiece(piece1: "Piece", piece2: "Piece"):
        boundary = piece1.getCoords() + piece2.getCoords()
        ch = ConcaveHull(np.array(boundary))
        concatenatedPiece = Piece(polygon=ch.getConcaveHull())
        concatenatedPiece.components = unary_union([piece1.components, piece2.components])
        if piece1.images != None and piece2.images != None:
            concatenatedPiece.images = unary_union([piece1.images, piece2.images])
            concatenatedPiece.alpha = piece1.alpha
        return concatenatedPiece