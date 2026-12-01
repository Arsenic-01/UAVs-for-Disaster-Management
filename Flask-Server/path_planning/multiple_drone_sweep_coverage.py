import math

from pyproj import Transformer
from shapely.geometry import Polygon, LineString
from shapely.ops import split, unary_union
from centerline.geometry import Centerline

from path_planning.grid_based_sweep_coverage import planning


DEFAULT_RESOLUTION = 0.000065


def extend_dividing_line(start, end, polygon):
    """
    Extend a line in both directions beyond the
    polygon's bounding box.
    """

    dx = end[0] - start[0]
    dy = end[1] - start[1]

    length = math.hypot(dx, dy)

    if length < 1e-9:
        raise ValueError("Dividing line has zero length.")

    # Unit direction vector
    ux = dx / length
    uy = dy / length

    # Midpoint of original dividing line
    mid_x = (start[0] + end[0]) / 2
    mid_y = (start[1] + end[1]) / 2

    min_x, min_y, max_x, max_y = polygon.bounds

    # Maximum distance from midpoint to bounding-box corners
    corners = [
        (min_x, min_y),
        (min_x, max_y),
        (max_x, min_y),
        (max_x, max_y)
    ]

    extension = 2 * max(
        math.hypot(x - mid_x, y - mid_y)
        for x, y in corners
    ) + 1.0

    return LineString([
        (
            mid_x - ux * extension,
            mid_y - uy * extension
        ),
        (
            mid_x + ux * extension,
            mid_y + uy * extension
        )
    ])


def split_polygon(polygon, dividing_line):
    """
    Split a polygon and retain valid polygonal regions.
    """

    result = split(polygon, dividing_line)

    return [
        part
        for part in result.geoms
        if (
            part.geom_type == "Polygon"
            and part.is_valid
            and not part.is_empty
            and part.area > 0
        )
    ]


def path_planning_multiple_drone(
    original_polygon,
    resolution=DEFAULT_RESOLUTION
):
    """
    Generate sweep coverage paths for two UAVs.

    Input:
        [(longitude, latitude), ...]

    Output:
        [
            [[lon, lat], ...],  # UAV 1
            [[lon, lat], ...]   # UAV 2
        ]
    """

    # -----------------------------------------------
    # STEP 1: Validate input polygon
    # -----------------------------------------------

    coordinates = [
        (float(point[0]), float(point[1]))
        for point in original_polygon
    ]

    if len(coordinates) < 3:
        raise ValueError(
            "At least three coordinates are required."
        )

    if coordinates[0] != coordinates[-1]:
        coordinates.append(coordinates[0])

    original_shape = Polygon(coordinates)

    if original_shape.is_empty:
        raise ValueError("Input polygon is empty.")

    if not original_shape.is_valid:
        raise ValueError("Input polygon is invalid.")

    if resolution <= 0:
        raise ValueError("Resolution must be positive.")

    # -----------------------------------------------
    # STEP 2: Coordinate transformation
    # -----------------------------------------------

    forward_transformer = Transformer.from_crs(
        "EPSG:4326",
        "EPSG:3857",
        always_xy=True
    )

    reverse_transformer = Transformer.from_crs(
        "EPSG:3857",
        "EPSG:4326",
        always_xy=True
    )

    projected_coordinates = list(
        forward_transformer.itransform(coordinates)
    )

    polygon = Polygon(projected_coordinates)

    # -----------------------------------------------
    # STEP 3: Generate centerline
    # -----------------------------------------------

    centerline = Centerline(
        polygon,
        interpolation_distance=0.5,
        id=1,
        name="polygon",
        valid=True
    )

    # Compatible with older and newer Centerline APIs
    centerline_geometry = getattr(
        centerline,
        "geometry",
        centerline
    )

    if centerline_geometry.is_empty:
        raise RuntimeError(
            "Centerline generation returned empty geometry."
        )

    x_min, y_min, x_max, y_max = (
        centerline_geometry.bounds
    )

    # -----------------------------------------------
    # STEP 4: Construct extended dividing line
    # -----------------------------------------------

    start_point = (x_min, y_min)
    end_point = (x_max, y_max)

    dividing_line = extend_dividing_line(
        start_point,
        end_point,
        polygon
    )

    # Perform splitting in projected coordinates,
    # before converting back to longitude/latitude.
    subpolygons = split_polygon(
        polygon,
        dividing_line
    )

    partition_method = "EXTENDED_CENTERLINE"

    print(
        f"[MULTI-UAV] Centerline split generated "
        f"{len(subpolygons)} regions"
    )

    # -----------------------------------------------
    # STEP 5: Fallback for difficult polygon shapes
    # -----------------------------------------------

    if len(subpolygons) != 2:

        print(
            "[MULTI-UAV] Trying fallback partitioning..."
        )

        min_x, min_y, max_x, max_y = polygon.bounds

        interior_point = polygon.representative_point()

        cx = interior_point.x
        cy = interior_point.y

        margin = math.hypot(
            max_x - min_x,
            max_y - min_y
        ) + 1.0

        candidate_lines = {
            "VERTICAL_FALLBACK": LineString([
                (cx, min_y - margin),
                (cx, max_y + margin)
            ]),

            "HORIZONTAL_FALLBACK": LineString([
                (min_x - margin, cy),
                (max_x + margin, cy)
            ])
        }

        valid_candidates = []

        for method, line in candidate_lines.items():

            parts = split_polygon(polygon, line)

            if len(parts) == 2:

                areas = [part.area for part in parts]

                balance = min(areas) / max(areas)

                valid_candidates.append(
                    (balance, method, parts)
                )

        if not valid_candidates:
            raise RuntimeError(
                "Unable to partition polygon "
                "into exactly two valid regions."
            )

        # Choose the fallback with better area balance
        _, partition_method, subpolygons = max(
            valid_candidates,
            key=lambda candidate: candidate[0]
        )

    # -----------------------------------------------
    # STEP 6: Validate partition integrity
    # -----------------------------------------------

    if len(subpolygons) != 2:
        raise RuntimeError(
            f"Expected 2 regions, got {len(subpolygons)}."
        )

    combined = unary_union(subpolygons)

    missing_or_excess_area = (
        polygon.symmetric_difference(combined).area
    )

    overlap_area = (
        subpolygons[0]
        .intersection(subpolygons[1])
        .area
    )

    tolerance = max(
        1e-6,
        polygon.area * 1e-8
    )

    if missing_or_excess_area > tolerance:
        raise RuntimeError(
            "Partition does not preserve original area."
        )

    if overlap_area > tolerance:
        raise RuntimeError(
            "Partitioned regions overlap."
        )

    area_1 = subpolygons[0].area
    area_2 = subpolygons[1].area

    balance_ratio = min(area_1, area_2) / max(
        area_1,
        area_2
    )

    print(f"[MULTI-UAV] Method: {partition_method}")
    print("[MULTI-UAV] Generated 2 valid subpolygons")

    print(
        f"[MULTI-UAV] Area distribution: "
        f"{area_1 / polygon.area * 100:.2f}% / "
        f"{area_2 / polygon.area * 100:.2f}%"
    )

    print(
        f"[MULTI-UAV] Area balance: "
        f"{balance_ratio:.4f}"
    )

    # -----------------------------------------------
    # STEP 7: Generate independent UAV sweep paths
    # -----------------------------------------------

    final_paths = []

    for index, subpolygon in enumerate(subpolygons):

        projected_boundary = list(
            subpolygon.exterior.coords
        )

        geographical_boundary = list(
            reverse_transformer.itransform(
                projected_boundary
            )
        )

        ox = [
            point[0]
            for point in geographical_boundary
        ]

        oy = [
            point[1]
            for point in geographical_boundary
        ]

        # Existing single-UAV sweep coverage algorithm
        px, py = planning(
            ox,
            oy,
            resolution
        )

        if len(px) < 2 or len(px) != len(py):
            raise RuntimeError(
                f"UAV {index + 1} generated "
                "an invalid sweep path."
            )

        path = [
            [float(x), float(y)]
            for x, y in zip(px, py)
        ]

        if not all(
            math.isfinite(x) and math.isfinite(y)
            for x, y in path
        ):
            raise RuntimeError(
                f"UAV {index + 1} generated "
                "non-finite coordinates."
            )

        final_paths.append(path)

        print(
            f"[MULTI-UAV] UAV {index + 1}: "
            f"{len(path)} waypoints"
        )

    return final_paths