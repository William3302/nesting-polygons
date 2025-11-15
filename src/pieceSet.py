from abc import ABC, abstractmethod
from typing import List, Tuple
import random

from src.piece import Piece
import src.utils as utils


class UnknownOrderingHeuristicError(Exception):
    def __init__(self, heuristic: str):
        super().__init__(f"Unknown ordering heuristic: '{heuristic}'")
        self.heuristic = heuristic

def createPieceSet(pieces: List["Piece"], heuristic: str, page):
    match heuristic:
        case 'smallest-first':
            return PieceStack(pieces, page, ascending=True)
        case 'largest-first':
            return PieceStack(pieces, page, ascending=False)
        case 'pairwise':
            return PieceQueue(pieces, page)
        case 'random':
            return PieceRandomizer(pieces, page)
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

    @abstractmethod
    def retryPiece(self) -> Tuple["Piece", bool]:
        pass

class PieceStack(PieceSet):
    def __init__(self, pieces: List["Piece"], page, ascending: bool = True):
        sign = 1
        if ascending:
            sign = -1

        self.pieceStack = sorted(pieces, key=lambda piece: sign * piece.getArea())
        self.pageArea = page[0] * page[1]
        self.notUsed = []

    def getAndRemovePiecesToPack(self) -> Tuple["Piece", "Piece"]:
        self.piece1 = self.pieceStack.pop()
        self.piece2 = self.pieceStack.pop()
        if self.piece1 is None or self.piece2 is None:
            raise Exception("Not enough pieces in stack")

        return self.piece1, self.piece2

    def addPiece(self, piece: "Piece"):
        while len(self.notUsed) > 0:
            p = self.notUsed.pop(0)
            self.pieceStack.append(p)
        if piece is not None:
            self.pieceStack.append(piece)

    def retryPiece(self):
        self.notUsed.append(self.piece2)
        if self.size() == 0:
            return None, False
        
        self.piece2 = self.pieceStack.pop()
        remainingArea = self.pageArea - self.piece1.getArea()
        
        while self.size() > 0 and self.piece2.getArea() > remainingArea:
            self.notUsed.append(self.piece2)
            self.piece2 = self.pieceStack.pop()

        if self.piece2.getArea() > remainingArea:
            self.notUsed.append(self.piece2)
            return None, False
        
        return self.piece2, True

    def size(self) -> int:
        return len(self.pieceStack)

    def getLastPiece(self) -> "Piece":
        if self.size() == 0:
            raise Exception("No pieces in stack")

        return self.pieceStack[-1]

class PieceQueue(PieceSet):
    def __init__(self, pieces: List["Piece"], page):
        self.pieceQueue = pieces
        self.pageArea = page[0] * page[1]
        self.notUsed = []

    def getAndRemovePiecesToPack(self) -> Tuple["Piece", "Piece"]:
        self.piece1 = self.pieceQueue.pop(0)
        self.piece2 = self.pieceQueue.pop(0)
        if self.piece1 is None or self.piece2 is None:
            raise Exception("Not enough pieces in queue")

        return self.piece1, self.piece2

    def addPiece(self, piece: "Piece"):
        while len(self.notUsed) > 0:
            self.pieceQueue.append(self.notUsed.pop())

        if piece is not None:
            self.pieceQueue.append(piece)

    def retryPiece(self):
        self.notUsed.append(self.piece2)
        if self.size() == 0:
            return None, False
        
        self.piece2 = self.pieceQueue.pop(0)
        remainingArea = self.pageArea - self.piece1.getArea()
        
        while self.size() > 0 and self.piece2.getArea() > remainingArea:
            self.notUsed.append(self.piece2)
            self.piece2 = self.pieceQueue.pop(0)

        if self.piece2.getArea() > remainingArea:
            self.notUsed.append(self.piece2)
            return None, False
        
        return self.piece2, True

    def size(self) -> int:
        return len(self.pieceQueue)

    def getLastPiece(self) -> "Piece":
        if self.size() == 0:
            raise Exception("No pieces in queue")

        return self.pieceQueue[-1]
    
class PieceRandomizer(PieceSet):
    def __init__(self, pieces: List["Piece"], page):
        self.pieces = pieces
        self.pageArea = page[0] * page[1]
        self.notUsed = []

    def getAndRemovePiecesToPack(self) -> Tuple["Piece", "Piece"]:
        if len(self.pieces) < 2:
            raise Exception("Not enough pieces in list")

        idx = random.sample(range(len(self.pieces)), 1)[0]
        self.piece1 = self.pieces.pop(idx)

        idx = random.sample(range(len(self.pieces)), 1)[0]
        self.piece2 = self.pieces.pop(idx)

        return self.piece1, self.piece2

    def addPiece(self, piece: "Piece"):
        while len(self.notUsed) > 0:
            self.pieces.append(self.notUsed.pop())
        self.pieces.append(piece)

        if piece is not None:
            self.pieces.append(piece)

    def retryPiece(self):
        self.notUsed.append(self.piece2)
        if self.size() == 0:
            return None, False
        
        self.piece2 = self.pieces.pop(0)
        remainingArea = self.pageArea - self.piece1.getArea()
        
        while self.size() > 0 and self.piece2.getArea() > remainingArea:
            self.notUsed.append(self.piece2)
            self.piece2 = self.pieces.pop(0)

        if self.piece2.getArea() > remainingArea:
            self.notUsed.append(self.piece2)
            return None, False
        
        return self.piece2, True

    def size(self) -> int:
        return len(self.pieces)

    def getLastPiece(self) -> "Piece":
        if self.size() == 0:
            raise Exception("No pieces in list")

        return self.pieces[-1]