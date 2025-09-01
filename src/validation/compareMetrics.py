import pandas as pd
from src.solveParam import SolveParam
from src.solver import solve
from src.piece import Piece
import src.utils as utils

# Default page size is A4
PAGE_SIZE = (210, 297)

def getBoundingBoxArea(piece: "Piece"):
    minx, miny, maxx, maxy = piece.getBounds()
    bbox_area = (maxx - minx) * (maxy - miny)
    return bbox_area

metrics = ['centroid', 'density', 'dtw', 'modifdtw']

if __name__ == '__main__':
    param = SolveParam('harryPotter', dtheta=90, pieceSet='stack', pageSize=PAGE_SIZE, dpi=96)
    source = './dataset/'

    summaryResults = []

    for transMetric in metrics:
        for rotMetric in metrics:
            param.setMetricTypes(transMetric, rotMetric)
            result = solve(param, source, debug=False)

            for page, piece in enumerate(result, start=1):
                bbox_area = getBoundingBoxArea(piece)

                utils.plotPage(piece, PAGE_SIZE, 96, exportFile=f'{transMetric}_{rotMetric}_{page}.svg', folder='./results/compareMetrics')

                summaryResults.append({
                    'transMetric': transMetric,
                    'rotMetric': rotMetric,
                    'page': page,
                    'bbox_area': bbox_area
                })

    df = pd.DataFrame(summaryResults)
    df.to_csv(f'./results/compareMetrics/results.csv', index=False, sep=';', encoding='utf-8-sig', decimal=',')
