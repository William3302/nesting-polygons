from typing import List, Tuple

from src.piece import Piece
import src.utils as utils

DTHETA = 90

class Pager:
    def __init__(self, pageSize: Tuple):
        self.width = pageSize[0]
        self.height = pageSize[1]
        self.dtheta = DTHETA
        self.pages: List["Piece"] = []

    def getPages(self) -> List["Piece"]:
        return self.pages

    def addPiece(self, piece: "Piece"):
        for _ in range(0, 360, self.dtheta):
            if self._isRotatedPieceFit(piece):
                piece.setToOrigin()
                self.pages.append(piece)
                return
            piece.rotate(self.dtheta)
        utils.plotComponents(piece)
        raise Exception("attempt to add piece that doesn't fit in page")


    def isPieceFit(self, piece: "Piece"):
        for _ in range(0, 360, self.dtheta):
            if self._isRotatedPieceFit(piece):
                return True
            piece.rotate(self.dtheta)

        return False

    def _isRotatedPieceFit(self, piece: "Piece"):
        minx, miny, maxx, maxy = piece.getBounds()
        pieceWidth = maxx - minx
        pieceHeight = maxy - miny

        return pieceWidth < self.width and pieceHeight < self.height