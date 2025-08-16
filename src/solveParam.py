A4_WIDTH = 210
A4_HEIGHT = 297

class SolveParam:
    def __init__(self, dataset, dtheta=90, translation='centroid', rotation='centroid', pieceSet='stack', pageSize=(A4_WIDTH, A4_HEIGHT)):
        self.dataset = dataset
        self.dtheta = dtheta
        self.pageSize = pageSize
        self.pieceSet = pieceSet
        self.setMetricTypes(translation, rotation)

    def setMetricTypes(self, translation, rotation):
        self.transMetric = translation
        self.rotMetric = rotation