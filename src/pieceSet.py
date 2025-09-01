from abc import ABC, abstractmethod
from typing import List, Tuple

from src.piece import Piece
import src.utils as utils


class UnknownOrderingHeuristicError(Exception):
    def __init__(self, heuristic: str):
        super().__init__(f"Unknown ordering heuristic: '{heuristic}'")
        self.heuristic = heuristic

def createPieceSet(pieces: List["Piece"], heuristic: str):
    match heuristic:
        case 'stack':
            return PieceStack(pieces)
        case 'queue':
            return PieceQueue(pieces)
    raise UnknownOrderingHeuristicError(heuristic)

class PieceSet(ABC):
    def __init__(self):
        return

    @abstractmethod
    def getAndRemovePiecesToPack(self) -> Tuple["Piece", "Piece"]:
        pass

    @abstractmethod
    def addPiece(self, piece: "Piece"):
        pass

    @abstractmethod
    def size(self) -> int:
        pass

    @abstractmethod
    def getLastPiece(self) -> "Piece":
        pass

class PieceStack(PieceSet):
    def __init__(self, pieces: List["Piece"]):
        self.pieceStack = sorted(pieces, key=lambda piece: -piece.getArea())

    def getAndRemovePiecesToPack(self) -> Tuple["Piece", "Piece"]:
        piece1 = self.pieceStack.pop()
        piece2 = self.pieceStack.pop()
        if piece1 is None or piece2 is None:
            raise Exception("Not enough pieces in stack")

        return piece1, piece2

    def addPiece(self, piece: "Piece"):
        self.pieceStack.append(piece)

    def size(self) -> int:
        return len(self.pieceStack)

    def getLastPiece(self) -> "Piece":
        if self.size() == 0:
            raise Exception("No pieces in stack")

        return self.pieceStack[-1]

class PieceQueue(PieceSet):
    def __init__(self, pieces: List["Piece"]):
        self.pieceStack = sorted(pieces, key=lambda piece: -piece.getArea())

    def getAndRemovePiecesToPack(self) -> Tuple["Piece", "Piece"]:
        piece1 = self.pieceStack.pop(0)
        piece2 = self.pieceStack.pop(0)
        if piece1 is None or piece2 is None:
            raise Exception("Not enough pieces in stack")

        return piece1, piece2

    def addPiece(self, piece: "Piece"):
        self.pieceStack.append(piece)

    def size(self) -> int:
        return len(self.pieceStack)

    def getLastPiece(self) -> "Piece":
        if self.size() == 0:
            raise Exception("No pieces in stack")

        return self.pieceStack[-1]