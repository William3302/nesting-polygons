A4_WIDTH = 210
A4_HEIGHT = 297

class SolveParam:
    def __init__(self, dataset, dtheta=90, translation='centroid', rotation='centroid', pieceSet='stack', pageSize=(A4_WIDTH, A4_HEIGHT), dpi=96, solverType='simple', debugPlotDir=None):
        """
        Parameters to solve packing problem
        dataset: cleaned dataset with all components that you want to pack in png (1px to 1mm).
            The original pieces, in the original resolution, should be in a 'original' subfolder
        dtheta: minimum angle, in degrees, that a piece can rotate
        translation: metric to evaluate the translation step
        rotation: metric to evaluate the best relative pose between two pieces
        pieceSet: heuristic to choose the pieces that are going to be packed in each iteration
        pageSize: dimensions of the page (width, height) in MILIMETERS
        dpi: dpi of the original resolution (the pieces in the 'original' folder)
        debugPlotDir: optional directory path to save before/after verification figures for each pack (None disables plotting)
        """
        self.dataset = dataset
        self.dtheta = dtheta
        self.pageSize = pageSize
        self.pieceSet = pieceSet
        self.dpi = dpi
        self.solverType = solverType
        self.debugPlotDir = debugPlotDir
        self.setMetricTypes(translation, rotation)

    def setMetricTypes(self, translation, rotation):
        self.transMetric = translation
        self.rotMetric = rotation

    def setPieceSetHeuristic(self, heuristic):
        self.pieceSet = heuristic