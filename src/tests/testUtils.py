import os
from src.concaveHull import getPolygonFromImage

def readPolygons(dataset: str, sourcePath: str):
    datasetDir = sourcePath + dataset
    images = os.listdir(datasetDir)

    polygons = []
    for img in images:
        imagePath = f"{datasetDir}/{img}"
        polygons.append(getPolygonFromImage(imagePath))

    return polygons