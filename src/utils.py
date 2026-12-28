from shapely.geometry import Polygon, MultiPolygon
from matplotlib import pyplot as plt

def plotMultipolygon(multipolygon, points=None, title='plotMultipolygon', figsize=(3, 3)):
    """
    Plots a Shapely MultiPolygon, Polygon, or a list of Polygons (with/without holes),
    and optionally a list of points.

    Args:
        multipolygon (shapely.geometry.MultiPolygon or shapely.geometry.Polygon or list):
            The geometry to plot.
        points (list of tuple, optional): List of (x, y) points to plot on top.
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

    # Create plot
    fig, ax = plt.subplots(figsize=figsize)

    # Plot each polygon
    for poly in polygons:
        # Outer boundary
        x, y = poly.exterior.xy
        ax.plot(x, y, 'b-', linewidth=2)
        ax.fill(x, y, color='lightblue', alpha=0.5)

        for interior in poly.interiors:
            ix, iy = interior.xy
            ax.plot(ix, iy, 'b-', linewidth=2)

    # Plot additional points if provided
    if points:
        px, py = zip(*points)
        ax.plot(px, py, 'ko', markersize=5, label='Points')

    ax.set_xlabel("X-axis")
    ax.set_ylabel("Y-axis")
    ax.set_title(title)
    ax.grid(True)

    if points:
        ax.legend()

    plt.show()

def plotComponents(piece, points=None, title='plotComponents', figsize=(3, 3)):
    # Create plot
    fig, ax = plt.subplots(figsize=figsize)

    # Plot each polygon
    components = piece.components
    if type(piece.components) == Polygon:
        components = [piece.components]
    else:
        components = list(piece.components.geoms)
    for component in components:
        x, y = component.exterior.xy
        ax.plot(x, y, 'b-', linewidth=2)
        ax.fill(x, y, color='lightblue', alpha=0.5)

        for interior in component.interiors:
            ix, iy = interior.xy
            ax.plot(ix, iy, 'b-', linewidth=2)


    # Plot additional points if provided
    if points:
        px, py = zip(*points)
        ax.plot(px, py, 'ko', markersize=5, label='Points')

    ax.set_xlabel("X-axis")
    ax.set_ylabel("Y-axis")
    ax.set_title(title)
    ax.grid(True)

    if points:
        ax.legend()

    plt.show()

def plotPiece(piece, title='plotPiece', figsize=(3, 3)):
    # Create plot
    fig, ax = plt.subplots(figsize=figsize)

    poly = piece.polygon
    # Outer boundary
    x, y = poly.exterior.xy
    ax.plot(x, y, 'b-', linewidth=2)
    ax.fill(x, y, color='lightblue', alpha=0.5)
    for interior in poly.interiors:
            ix, iy = interior.xy
            ax.plot(ix, iy, 'b-', linewidth=2)


    if piece.upperJoint is not None:
        px, py = zip(*list(piece.upperJoint))
        ax.plot(px, py, 'r', markersize=5)

    if piece.lowerJoint is not None:
        px, py = zip(*list(piece.lowerJoint))
        ax.plot(px, py, 'r', markersize=5)

    ax.set_xlabel("X-axis")
    ax.set_ylabel("Y-axis")
    ax.set_title(title)
    ax.grid(True)

    plt.show()

def plotPage(piece, pagesize, dpi, title='page', figsize=(6, 6), exportFile='', folder='./results'):
    # Create plot
    fig, ax = plt.subplots()

    if exportFile != '':
        ax = fig.add_axes([0, 0, 1, 1])

    # Plot each polygon
    images = piece.images
    if type(piece.images) == Polygon:
        images = [piece.images]
    else:
        images = list(piece.images.geoms)
    for image in images:
        x, y = image.exterior.xy
        ax.plot(x, y, 'b-', linewidth=2)

        for interior in image.interiors:
            ix, iy = interior.xy
            ax.plot(ix, iy, 'b-', linewidth=2)

    xlim = pagesize[0]*dpi/96*3.7795
    ylim = pagesize[1]*dpi/96*3.7795
    ax.set_xlim(0, xlim)
    ax.set_ylim(0, ylim)
    ax.set_autoscale_on(False)
    ax.set_aspect('equal')

    if exportFile == '':
        ax.set_xlabel("X-axis")
        ax.set_ylabel("Y-axis")
        ax.set_title(title)
        ax.grid(True)
        plt.show()
        return
    

    fig.set_size_inches(xlim/96, ylim/96)
    ax.set_xticks([])
    ax.set_yticks([])
    plt.savefig(f'{folder}/{exportFile}', format='svg', bbox_inches=None, dpi=96)


def _drawPolyWithJoint(ax, poly, joint, polyColor, fillColor, jointColor, polyLabel, jointLabel):
    x, y = poly.exterior.xy
    ax.plot(x, y, color=polyColor, linewidth=1.8, label=polyLabel)
    ax.fill(x, y, color=fillColor, alpha=0.35)
    for interior in poly.interiors:
        ix, iy = interior.xy
        ax.plot(ix, iy, color=polyColor, linewidth=1.4)
    if joint is not None and len(joint) > 0:
        jx, jy = zip(*list(joint))
        ax.plot(jx, jy, '-o', color=jointColor, linewidth=2.0, markersize=3.5, label=jointLabel)


def plotPackVerification(lowerPoly, upperBeforePoly, upperAfterPoly,
                         lowerUpperJoint, upperBeforeLowerJoint, upperAfterLowerJoint,
                         title='', exportPath=''):
    """Plot before/after verification of a pack using distinct harmonious colors for polygons and joints.

    Lower piece: light blue polygon + dark blue upperJoint with point markers.
    Upper piece: light green polygon + dark green lowerJoint with point markers.
    """
    import os

    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5))

    for ax, upperPoly, upperJoint, panelTitle in [
        (axes[0], upperBeforePoly, upperBeforeLowerJoint, 'Before (adjusted above)'),
        (axes[1], upperAfterPoly, upperAfterLowerJoint, 'After (analytic contact)'),
    ]:
        _drawPolyWithJoint(
            ax, lowerPoly, lowerUpperJoint,
            polyColor='#6baed6', fillColor='#deebf7', jointColor='#08519c',
            polyLabel='lower polygon', jointLabel='lower.upperJoint'
        )
        _drawPolyWithJoint(
            ax, upperPoly, upperJoint,
            polyColor='#74c476', fillColor='#e5f5e0', jointColor='#006d2c',
            polyLabel='upper polygon', jointLabel='upper.lowerJoint'
        )
        ax.set_title(panelTitle)
        ax.set_aspect('equal', adjustable='datalim')
        ax.grid(True, alpha=0.4)
        ax.legend(fontsize=8, loc='upper right')

    if title:
        fig.suptitle(title, fontsize=11)
    fig.tight_layout()

    if exportPath:
        parent = os.path.dirname(exportPath)
        if parent:
            os.makedirs(parent, exist_ok=True)
        fig.savefig(exportPath, dpi=150, bbox_inches='tight')
        plt.close(fig)
    else:
        plt.show()