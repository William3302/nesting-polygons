import os
from src.concaveHull import getPolygonFromImage

def readPolygons(dataset: str, sourcePath: str):
    datasetDir = sourcePath + dataset
    images = [
        f for f in os.listdir(datasetDir)
        if os.path.isfile(os.path.join(datasetDir, f))
    ]

    polygons = []
    for img in images:
        imagePath = f"{datasetDir}/{img}"
        polygons.append(getPolygonFromImage(imagePath))

    return polygons