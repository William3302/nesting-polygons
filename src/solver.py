import os
import time
from typing import List
from abc import ABC, abstractmethod

from src.packer import Packer, NoValidPositioningException
from src.piece import Piece
from src.pieceSet import createPieceSet
from src.pager import Pager
from src.solveParam import SolveParam
import src.utils as utils

class Solver(ABC):
    def __init__(self, param: SolveParam, dataSource, debug=False):
        self.pieces = _readDataset(dataSource, param.dataset)
        self.pieceSet = createPieceSet(self.pieces, param.pieceSet, page=param.pageSize)
        self.packer = Packer(param)
        self.pager = Pager(param.pageSize, param.dtheta)
        self.debug = debug
        return
    @abstractmethod
    def solve(self, param: SolveParam, dataSource, debug=False):
        pass

def getSolver(param: SolveParam, dataSource, debug=False) -> Solver:
    match param.solverType:
        case 'simple':
            return SimpleSolver(param, dataSource, debug)
        case 'retry':
            return RetrySolver(param, dataSource, debug)
    raise Exception(f"Solver type should be 'simple' or 'retry'. Got: '{param.solverType}'")

class SimpleSolver(Solver):    
    def solve(self):
        startTime = time.time()
        iteration = 1
        while self.pieceSet.size() > 1:
            iterationStart = time.time()

            try:
                piece1, piece2 = self.pieceSet.getAndRemovePiecesToPack()
                concatenatedPiece = self.packer.pack(piece1, piece2, debug=self.debug)
                self.pieceSet.addPiece(concatenatedPiece)
            except NoValidPositioningException:
                self.pager.addPiece(piece1)
                self.pieceSet.addPiece(piece2)

            iterationEnd = time.time()
            print(f"iteration {iteration} duration {iterationEnd - iterationStart}")
            iteration += 1

        self.pager.addPiece(self.pieceSet.getLastPiece())

        endTime = time.time()
        print(f"total duration {endTime - startTime}")

        return self.pager.getPages()
    
class RetrySolver(Solver):
    def solve(self):
        startTime = time.time()
        iteration = 1
        while self.pieceSet.size() > 1:
            iterationStart = time.time()
            
            piece1, piece2 = self.pieceSet.getAndRemovePiecesToPack()

            flag = True
            while flag:
                try:
                    concatenatedPiece = self.packer.pack(piece1, piece2, debug=self.debug)
                    self.pieceSet.addPiece(concatenatedPiece)
                    flag = False
                except NoValidPositioningException:
                    piece2, ok = self.pieceSet.retryPiece()
                    print("retry with another piece")
                    if not ok:
                        self.pager.addPiece(piece1)
                        self.pieceSet.addPiece(piece2)
                        flag = False

            iterationEnd = time.time()
            print(f"iteration {iteration} duration {iterationEnd - iterationStart}")
            iteration += 1

        self.pager.addPiece(self.pieceSet.getLastPiece())

        endTime = time.time()
        print(f"total duration {endTime - startTime}")

        return self.pager.getPages()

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