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
        case 'stack':
            return PieceStack(pieces)
        case 'queue':
            return PieceQueue(pieces)
        case 'random':
            return PieceRandomizer(pieces)
        case 'pairwithpage':
            return PairsWithPage(pieces, page)
        case 'randomwithpage':
            return PieceRandomizerWithPage(pieces, page)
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
        self.pieceQueue = sorted(pieces, key=lambda piece: -piece.getArea())

    def getAndRemovePiecesToPack(self) -> Tuple["Piece", "Piece"]:
        piece1 = self.pieceQueue.pop(0)
        piece2 = self.pieceQueue.pop(0)
        if piece1 is None or piece2 is None:
            raise Exception("Not enough pieces in stack")

        return piece1, piece2

    def addPiece(self, piece: "Piece"):
        self.pieceQueue.append(piece)

    def size(self) -> int:
        return len(self.pieceQueue)

    def getLastPiece(self) -> "Piece":
        if self.size() == 0:
            raise Exception("No pieces in stack")

        return self.pieceQueue[-1]
    
class PairsWithPage(PieceSet):
    def __init__(self, pieces: List["Piece"], page):
        self.pieceQueue = sorted(pieces, key=lambda piece: -piece.getArea())
        self.pageArea = page[0] * page[1]

    def getAndRemovePiecesToPack(self) -> Tuple["Piece", "Piece"]:
        piece1 = self.pieceQueue.pop(0)
        removeIdx = 0
        for i in range(len(self.pieceQueue)):
            remainingArea = self.pageArea - piece1.getArea()
            if self.pieceQueue[i].getArea() * 3 < remainingArea:
                removeIdx = i
                break

        piece2 = self.pieceQueue.pop(removeIdx)
        if piece1 is None or piece2 is None:
            raise Exception("Not enough pieces in stack")

        return piece1, piece2

    def addPiece(self, piece: "Piece"):
        self.pieceQueue.append(piece)

    def size(self) -> int:
        return len(self.pieceQueue)

    def getLastPiece(self) -> "Piece":
        if self.size() == 0:
            raise Exception("No pieces in stack")

        return self.pieceQueue[-1]
    
class PieceRandomizer(PieceSet):
    def __init__(self, pieces: List["Piece"]):
        self.pieces = pieces

    def getAndRemovePiecesToPack(self) -> Tuple["Piece", "Piece"]:
        if len(self.pieces) < 2:
            raise Exception("Not enough pieces in stack")

        indices = random.sample(range(len(self.pieces)), 2)

        # Sort in reverse so we pop without shifting indexes wrongly
        indices.sort(reverse=True)

        piece1 = self.pieces.pop(indices[0])
        piece2 = self.pieces.pop(indices[1])

        return piece1, piece2

    def addPiece(self, piece: "Piece"):
        self.pieces.append(piece)

    def size(self) -> int:
        return len(self.pieces)

    def getLastPiece(self) -> "Piece":
        if self.size() == 0:
            raise Exception("No pieces in stack")

        return self.pieces[-1]
    
class PieceRandomizerWithPage(PieceSet):
    def __init__(self, pieces: List["Piece"], page):
        self.pieces = pieces
        self.pageArea = page[0] * page[1]

    def getAndRemovePiecesToPack(self) -> Tuple["Piece", "Piece"]:
        if len(self.pieces) < 2:
            raise Exception("Not enough pieces in stack")

        indices = random.sample(range(len(self.pieces)), 1)
        piece1 = self.pieces.pop(indices[0])
        remainingArea = self.pageArea - piece1.getArea()

        filteredList = [i for i in range(len(self.pieces)) if self.pieces[i].getArea() * 1.2 < remainingArea]

        if len(filteredList) > 0:
            i = random.sample(range(len(filteredList)), 1)[0]
            piece2 = self.pieces.pop(i)
        else:
            piece2 = self.pieces.pop(0)

        return piece1, piece2

    def addPiece(self, piece: "Piece"):
        self.pieces.append(piece)

    def size(self) -> int:
        return len(self.pieces)

    def getLastPiece(self) -> "Piece":
        if self.size() == 0:
            raise Exception("No pieces in stack")

        return self.pieces[-1]