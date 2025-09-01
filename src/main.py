from solveParam import SolveParam
from solver import solve
from piece import Piece
import utils

# Default page size is A4
PAGE_SIZE = (210, 297)

def getBoundingBoxArea(piece: "Piece"):
    minx, miny, maxx, maxy = piece.getBounds()
    bbox_area = (maxx - minx) * (maxy - miny)
    return bbox_area

if __name__ == '__main__':
    params = [SolveParam('smallHarryPotter', dtheta=90, pieceSet='stack', pageSize=PAGE_SIZE, dpi=96)]

    results = []
    source = './dataset/'
    for param in params:
        param.setMetricTypes('modified_dtw', 'centroid')
        results.append((param, solve(param, source, debug=False)))

    for param, result in results:
        page = 1
        for piece in result:
            utils.plotPage(piece, PAGE_SIZE, 96, title=f'{param.dataset} page {page}')
            page += 1