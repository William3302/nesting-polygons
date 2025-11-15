from src.solveParam import SolveParam
from src.solver import getSolver
from src.piece import Piece
import src.utils as utils

# Default page size is A4
PAGE_SIZE = (210, 297)

def getBoundingBoxArea(piece: "Piece"):
    minx, miny, maxx, maxy = piece.getBounds()
    bbox_area = (maxx - minx) * (maxy - miny)
    return bbox_area

if __name__ == '__main__':
    params = [SolveParam('harryPotter', dtheta=90, pieceSet='smallest-first', pageSize=PAGE_SIZE, dpi=96, solverType='simple'),]

    results = []
    source = './dataset/'
    for param in params:
        param.setMetricTypes('centroid', 'centroid')
        solver = getSolver(param, source, debug=False)
        results.append((param, solver.solve()))

    for param, result in results:
        page = 1
        for piece in result:
            utils.plotPage(piece, PAGE_SIZE, 96, exportFile=f'page{page}.svg')
            page += 1