import os
import time
from typing import List

from src.packer import Packer, NoValidPositioningException
from src.piece import Piece
from src.pieceSet import createPieceSet
from src.pager import Pager
from src.solveParam import SolveParam
import src.utils as utils

def solve(param: SolveParam, dataSource, debug=False):
    pieces = _readDataset(dataSource, param.dataset)
    pieceSet = createPieceSet(pieces, param.pieceSet, page=param.pageSize)
    packer = Packer(param)
    pager = Pager(param.pageSize, param.dtheta)

    startTime = time.time()
    iteration = 1
    while pieceSet.size() > 1:
        iterationStart = time.time()

        try:
            piece1, piece2 = pieceSet.getAndRemovePiecesToPack()
            concatenatedPiece = packer.pack(piece1, piece2, debug=debug)
            pieceSet.addPiece(concatenatedPiece)
        except NoValidPositioningException:
            pager.addPiece(piece1)
            pieceSet.addPiece(piece2)

        iterationEnd = time.time()
        print(f"iteration {iteration} duration {iterationEnd - iterationStart}")
        iteration += 1

    pager.addPiece(pieceSet.getLastPiece())

    endTime = time.time()
    print(f"total duration {endTime - startTime}")

    return pager.getPages()

def _readDataset(source, dataset) -> List[Piece]:
    datasetDir = source + dataset
    allPaths = os.listdir(datasetDir)
    images = [f for f in allPaths if os.path.isfile(os.path.join(datasetDir, f))]

    pieces = []
    for img in images:
        componentPath = f"{datasetDir}/{img}"
        imagePath = f"{datasetDir}/original/{img}"
        pieces.append(Piece(componentPath=componentPath, imagePath=imagePath))

    return pieces