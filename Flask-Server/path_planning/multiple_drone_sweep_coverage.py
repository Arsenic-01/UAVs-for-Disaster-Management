from initialize import *
from path_planning.grid_based_sweep_coverage import planning


def path_planning_multiple_drone(original_polygon):
    '''
    Step 1: Convert espg_4326(which uses degrees) to espg_3857(which is metric system)
    '''

    transformer = Transformer.from_crs(4326, 3857, always_xy=True)
    espg_4326_points = original_polygon[:-1]
    espg_3857_points = []

    for pt in transformer.itransform(espg_4326_points):
        espg_3857_points.append(geometry.Point(pt[0], pt[1]))

    '''
    Step 2: Find the centerline
    '''

    polygon = geometry.Polygon([[p.x, p.y] for p in espg_3857_points])
    attributes = {"id": 1, "name": "polygon", "valid": True}
    centerline = Centerline(polygon, **attributes)
    centerline_coordinates_espg_3857 = centerline.bounds

    '''
    Step 3: Convert espg_3857(which is metric system) to espg_4326(which uses degrees) 
    '''

    centerline_coordinates_espg_4326 = []

    inProj = Proj(init='epsg:3857')
    outProj = Proj(init='epsg:4326')

    x_min_espg_3857 = centerline_coordinates_espg_3857[0]
    y_min_espg_3857 = centerline_coordinates_espg_3857[1]
    x_max_espg_3857 = centerline_coordinates_espg_3857[2]
    y_max_espg_3857 = centerline_coordinates_espg_3857[3]

    x_min_espg_4326,y_min_espg_4326 = transform(inProj,outProj,x_min_espg_3857, y_min_espg_3857)
    x_max_espg_4326,y_max_espg_4326 = transform(inProj,outProj,x_max_espg_3857, y_max_espg_3857)

    centerline_coordinates_espg_4326.append((x_min_espg_4326, y_min_espg_4326))
    centerline_coordinates_espg_4326.append((x_max_espg_4326, y_max_espg_4326))

    '''
    Step 4: Divide the polygon into two subpolygons along the centerline.
    '''

    POLY = "POLYGON" + "(("
    for longitude, latitude in original_polygon:
        POLY += str(longitude) + ' ' + str(latitude) + ','
    POLY = POLY[:-1]
    POLY += "))"

    LINE =  "LINESTRING" + ' ' + '(' + str(x_min_espg_4326) + ' ' + str(y_min_espg_4326) + ',' + ' ' + str(x_max_espg_4326) + ' ' + str(y_max_espg_4326) + ')'

    poly = wkt.loads(POLY)
    line = wkt.loads(LINE)

    merged = linemerge([poly.boundary, line])
    borders = unary_union(merged)
    polygons = polygonize(borders)


    final_areas_for_multiple_drones = []
    for poly in polygons:
        # operate and convert to two lists
        p = str(poly)
        p = p.strip('POLYGON ((')
        p = p.strip('))')
        x = p.split(", ")
        list1 = []
        list2 = []
        for s in x:
            co_ordinate = str(s)
            co_ordinate = s.split(' ')
            list1.append(float(co_ordinate[0])) #longitude
            list2.append(float(co_ordinate[1])) #latitude
        
        # call sweep method for each plygon

        ox = list1
        oy = list2
        resolution = 0.000065


        # Returns two lists of x and y co-ordinates
        px, py = planning(ox, oy, resolution)
        # for testing
        # for i, j in zip(px, py):
            # print(str(i) + "," + str(j))

        new_lst = [list(x) for x in zip(px, py)]
        final_areas_for_multiple_drones.append(new_lst)
        # print(len(final_areas_for_multiple_drones))
    
    return final_areas_for_multiple_drones
