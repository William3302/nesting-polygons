from shapely.geometry import Polygon
import numpy as np
from sortedcontainers import SortedList

EPS = 1e-6

isDebug = False

def extractLowerJoint(polygon: Polygon):
    points = list(polygon.exterior.coords)[:-1]
    points = [tuple(round(coord, 5) for coord in point) for point in points]
    nPoints = len(points)

    dtwPoints = SortedList(key=lambda p: p[0])
    farRightIdx = max(enumerate(points), key=lambda item: (item[1][0], item[1][1]))[0]
    startingPoint = points[farRightIdx]
    dtwPoints.add(startingPoint)

    prev = farRightIdx
    cur = (farRightIdx - 1) % nPoints
    i = 0
    while cur != farRightIdx:
        right = points[prev]
        left = points[cur]
        if left[0] > right[0]:
            left, right = right, left

        debug(f"iteration {i}: ({points[cur][0], points[cur][1]})")

        betweenPoints = getAllBetweenPoints(left, right, dtwPoints)
        for p in betweenPoints:
            if isAboveTheEdge(left, right, p):
                debug(f"removed: ({p[0], p[1]})")
                dtwPoints.remove(p)

        curPoint = points[cur]

        aroundPointLeft, aroundPointRight = getAroundPoints(curPoint, dtwPoints)
        if aroundPointLeft != None:
            debug(f"aroundLeft: ({aroundPointLeft[0], aroundPointLeft[1]})")
        if aroundPointRight != None:
            debug(f"aroundRight: ({aroundPointRight[0], aroundPointRight[1]})")
        if aroundPointLeft == None or aroundPointRight == None:
            debug(f"added: ({curPoint[0], curPoint[1]})")
            dtwPoints.add(curPoint)
        elif isUnderTheEdge(aroundPointLeft, aroundPointRight, curPoint):
            debug(f"added: ({curPoint[0], curPoint[1]})")
            dtwPoints.add(curPoint)

        cur = (cur - 1) % nPoints
        prev = (prev - 1) % nPoints

        i += 1

    return np.array(list(dtwPoints))

def extractUpperJoint(polygon: Polygon):
    points = list(polygon.exterior.coords)[:-1]
    points = [tuple(round(coord, 5) for coord in point) for point in points]
    nPoints = len(points)

    dtwPoints = SortedList(key=lambda p: p[0])
    farRightIdx = max(enumerate(points), key=lambda item: (item[1][0], -item[1][1]))[0]
    startingPoint = points[farRightIdx]
    dtwPoints.add(startingPoint)

    prev = farRightIdx
    cur = (farRightIdx + 1) % nPoints
    while cur != farRightIdx:
        right = points[prev]
        left = points[cur]
        if left[0] > right[0]:
            left, right = right, left

        betweenPoints = getAllBetweenPoints(left, right, dtwPoints)
        for p in betweenPoints:
            if isUnderTheEdge(left, right, p):
                dtwPoints.remove(p)

        curPoint = points[cur]

        aroundPointLeft, aroundPointRight = getAroundPoints(curPoint, dtwPoints)
        if aroundPointLeft == None or aroundPointRight == None:
            dtwPoints.add(curPoint)
        elif isAboveTheEdge(aroundPointLeft, aroundPointRight, curPoint):
            dtwPoints.add(curPoint)

        cur = (cur + 1) % nPoints
        prev = (prev + 1) % nPoints

    return np.array(list(dtwPoints))

def getAllBetweenPoints(left, right, points: SortedList):
    startIdx = points.bisect_left((left[0] - EPS, 0))
    endIdx = points.bisect_right((right[0] + EPS , 0))
    return points[startIdx:endIdx]

def getAroundPoints(p, points: SortedList):
    if len(points) == 0:
        return None, None
    rightPointIdx = points.bisect_right((p[0] + EPS , 0))

    if rightPointIdx == len(points):
        right = None
    else:
        right = points[rightPointIdx]

    if rightPointIdx == 0:
        left = None
    else:
        left = points[rightPointIdx - 1]

    return left, right

def isAboveTheEdge(left, right, point):
    x1, y1 = left
    x2, y2 = right
    px, py = point

    if isEqual(x1, x2):
        return py + EPS > max(y1, y2)

    projected_y = (px*(y2-y1) + x2*y1 - x1*y2) / (x2 - x1)
    return py - EPS > projected_y

def isUnderTheEdge(left, right, point):
    x1, y1 = left
    x2, y2 = right
    px, py = point

    if isEqual(x1, x2):
        return py - EPS < min(y1, y2)

    projected_y = (px*(y2-y1) + x2*y1 - x1*y2) / (x2 - x1)
    return py + EPS < projected_y

def isEqual(a, b):
    return abs(a-b) < EPS

def debug(text):
    if isDebug:
        print(text)