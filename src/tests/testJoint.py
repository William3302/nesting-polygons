from src.joint import extractLowerJoint, extractUpperJoint
from src.tests.testUtils import readPolygons
import matplotlib.pyplot as plt
from shapely.geometry import Polygon, MultiPolygon
from shapely import affinity

def plotMultipolygon(multipolygon, points=None, title='plotMultipolygon', figsize=(7, 7)):
    """
    Plots a Shapely MultiPolygon, Polygon, or a list of Polygons (with/without holes),
    and optionally multiple groups of points, each with a different color.

    Args:
        multipolygon (shapely.geometry.MultiPolygon or shapely.geometry.Polygon or list):
            The geometry to plot.
        points (list of list of tuple, optional): List of point groups.
            Each group is a list of (x, y) tuples. Each group will have a unique color.
        figsize (tuple): Size of the figure.
    """
    # Normalize input to a list of Polygons
    if isinstance(multipolygon, Polygon):
        polygons = [multipolygon]
    elif isinstance(multipolygon, MultiPolygon):
        polygons = list(multipolygon.geoms)
    elif isinstance(multipolygon, list) and all(isinstance(p, Polygon) for p in multipolygon):
        polygons = multipolygon
    else:
        raise TypeError("Input must be a Polygon, MultiPolygon, or a list of Polygons.")

    _, ax = plt.subplots(figsize=figsize)

    # Plot each polygon
    for poly in polygons:
        # Outer boundary
        x, y = poly.exterior.xy
        ax.plot(x, y, 'b-', linewidth=2)
        ax.fill(x, y, color='lightblue', alpha=0.5)

        # Holes
        for interior in poly.interiors:
            ix, iy = interior.xy
            ax.plot(ix, iy, 'b-', linewidth=2)

    # Plot multiple groups of points
    if points:
        colors = plt.cm.tab10.colors  # 10 distinct colors
        for i, group in enumerate(points):
            if not group:
                continue
            px, py = zip(*group)
            label = 'joint'
            if i == 0:
                label = 'boundary points'
            ax.plot(
                px, py, 'o',
                color=colors[i % len(colors)],
                markersize=5,
                label=label
            )

    ax.set_xlabel("X-axis")
    ax.set_ylabel("Y-axis")
    ax.set_title(title)
    ax.grid(True)

    if points:
        ax.legend()

    plt.show()

if __name__ == '__main__':
    dataset = 'mediumHarryPotter'
    sourcePath = './dataset/'

    # Read angle (as int) and option ('U' or 'L')
    angle_str = input("Enter angle (degrees): ").strip()
    option = input("Enter option ('u'/'U' for upper, 'l'/'L' for lower): ").strip().lower()

    # Convert angle to int
    try:
        angle = int(angle_str)
    except ValueError:
        print("Invalid angle. Please enter a numeric value.")
        exit(1)

    # Validate option
    option = option.upper()
    if option not in ('U', 'L'):
        print("Invalid option. Must be 'u'/'U' or 'l'/'L'.")
        exit(1)

    polygons = readPolygons(dataset, sourcePath)
    rotatedPolygons = [affinity.rotate(p, angle, origin='center') for p in polygons]


    for i, p in enumerate(rotatedPolygons):
        if option == 'L':
            lowerJoint = list(extractLowerJoint(p))
            plotMultipolygon(p, points=[p.exterior.coords, lowerJoint], title=f'lowerJoint polygon {i}')
        else:
            upperJoint = list(extractUpperJoint(p))
            plotMultipolygon(p, points=[p.exterior.coords, upperJoint], title=f'upperJoint polygon {i}')
