import matplotlib.pyplot as plt
from shapely import affinity

from src.piece import PackingPoly
from src.packer import rigidVectorDTW, RIGID_DTW_STEP_MM, RIGID_DTW_MIN_POINTS
from src.tests.testUtils import readPolygons


def plotRigidVectorDTW(lower: PackingPoly, upper: PackingPoly, lowerJointResampled, upperJointResampled, vBar, title):
    _, ax = plt.subplots(figsize=(7, 7))

    for poly, color in ((lower.polygon, 'b'), (upper.polygon, 'g')):
        x, y = poly.exterior.xy
        ax.plot(x, y, color=color, linewidth=1, alpha=0.4)
        ax.fill(x, y, color=color, alpha=0.08)

    lx, ly = zip(*lowerJointResampled)
    ux, uy = zip(*upperJointResampled)
    ax.plot(lx, ly, 'o', color='tab:blue', markersize=3, label='lower.upperJoint (resampled)')
    ax.plot(ux, uy, 'o', color='tab:green', markersize=3, label='upper.lowerJoint (resampled)')

    if vBar is not None:
        # anchor v_bar at upper's resampled joint midpoint, pointing toward
        # the displacement that brings it onto lower's joint
        anchorIdx = len(upperJointResampled) // 2
        ax0, ay0 = upperJointResampled[anchorIdx]
        ax.annotate(
            '', xy=(ax0 + vBar[0], ay0 + vBar[1]), xytext=(ax0, ay0),
            arrowprops=dict(arrowstyle='->', color='red', linewidth=2),
        )
        ax.plot([], [], color='red', label=f'v_bar=({vBar[0]:.2f}, {vBar[1]:.2f})')

    ax.set_xlabel('X-axis')
    ax.set_ylabel('Y-axis')
    ax.set_title(title)
    ax.grid(True)
    ax.legend()
    ax.set_aspect('equal')
    plt.show()


if __name__ == '__main__':
    dataset = 'mediumHarryPotter'
    sourcePath = './dataset/'

    polygons = readPolygons(dataset, sourcePath)
    lowerAngle = int(input("Angulo da peca de baixo (graus): ").strip() or 0)
    upperAngle = int(input("Angulo da peca de cima (graus): ").strip() or 0)
    lowerIdx = int(input(f"Indice da peca de baixo (0-{len(polygons) - 1}): ").strip() or 0)
    upperIdx = int(input(f"Indice da peca de cima (0-{len(polygons) - 1}): ").strip() or 1)

    lowerPolygon = affinity.rotate(polygons[lowerIdx], lowerAngle, origin='center')
    upperPolygon = affinity.rotate(polygons[upperIdx], upperAngle, origin='center')

    lower = PackingPoly(lowerPolygon)
    upper = PackingPoly(upperPolygon)
    lower.setUpperJoint()
    upper.setLowerJoint()

    initialDy = upper.adjustVertically(lower)
    print(f"initialDy (adjustVertically) = {initialDy}")

    _, lowerJointResampled = lower.resample_uniform(step_mm=RIGID_DTW_STEP_MM)
    upperJointResampled, _ = upper.resample_uniform(step_mm=RIGID_DTW_STEP_MM)

    print(f"lower.upperJoint: {len(lower.upperJoint)} pontos -> {len(lowerJointResampled)} reamostrados (step={RIGID_DTW_STEP_MM}mm)")
    print(f"upper.lowerJoint: {len(upper.lowerJoint)} pontos -> {len(upperJointResampled)} reamostrados (step={RIGID_DTW_STEP_MM}mm)")

    vBar, cost, length = rigidVectorDTW(lowerJointResampled, upperJointResampled, min_points=RIGID_DTW_MIN_POINTS)

    if vBar is None:
        print(f"Nenhuma diagonal com >= {RIGID_DTW_MIN_POINTS} pontos foi encontrada.")
    else:
        print(f"v_bar = {vBar}, custo = {cost:.6f}, L = {length}")

    plotRigidVectorDTW(
        lower, upper, lowerJointResampled, upperJointResampled, vBar,
        title=f'rigid_vector_dtw: custo={cost:.4f} L={length}' if vBar is not None else 'rigid_vector_dtw: sem diagonal valida',
    )
