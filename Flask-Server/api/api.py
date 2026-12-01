from initialize import *
from helpers.helpers import *
import Global
from path_planning.grid_based_sweep_coverage import path_planning
from path_planning.multiple_drone_sweep_coverage import path_planning_multiple_drone


@app.route("/api/get_gps_map",methods=['GET'])

def get_gps_map():
    cursor = conn.cursor()
    date = str(datetime.datetime.now().date())
    sql = "SELECT latitude, longitude, total_people, captured_image_id, search_radius FROM people_location WHERE date = %s"
    cursor.execute(sql,[date])
    gps_data = cursor.fetchall()
    #converting tuple to list
    gps_data = list(gps_data) 
    data = []
    total_people = []
    image_id = []
    search_radius = []
    points = []
    for i in gps_data:
        coordinates = [i[1],i[0]]
        total_people.append(i[2])
        image_id.append(i[3])
        radius = round(float(i[4]), 4)
        search_radius.append(str(radius))
        #creating geojson
        points.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": coordinates
            }
        })

    log.log("GPS coordinates : " + str(points))
    data = {"gps":points,"total_people": total_people, "image_id": image_id, "search_radius": search_radius }
    return jsonify(data)


@app.route("/api/drone_parameters",methods=['GET'])
def drone_parameters():
    data_to_send = []
    for drone_id in range(0, config.TOTAL_DRONES):
        data = ''
        try:
            data = requests.get(DRONES_HOSTNAME[drone_id]["HOSTNAME_DRONEKIT"]+"/drone/api/get_drone_parameters")
            Global.DRONE_CONNECTION_STATUS = 'Online'
        except:
            Global.DRONE_CONNECTION_STATUS = "Offline"
            Global.MISSION_STATUS = 1
            drone_data = {
                'battery': 'NA', 
                'latitude' : 'NA',
                'longitude' : 'NA', 
                'altitude' : 'NA', 
                'distance_from_home' : 'NA',
                'compass_heading' : 'NA', 
                'companion_status' : 'NA',
                'drone_connection_status' : 'Offline',
                'drone_id': drone_id 
            }
            data_to_send.append(drone_data)

        if Global.DRONE_CONNECTION_STATUS == "Online":
            # print("status code : ",data.status_code)
            if data.status_code == 200:
                Global.DRONE_CONNECTION_STATUS = "Online"
                parameters = data.json()
                # print("parameters : ",parameters)
                # print("drone id : ", drone_id)
                battery = parameters['battery']
                latitude = parameters['latitude']
                longitude = parameters['longitude']
                #gps_location = str(latitude) + ', ' + str(longitude)
                altitude = parameters['altitude']
                distance_from_home = parameters['distance_from_home']
                compass_heading = parameters['compass_heading']
                companion_status = parameters['companion_status']
                Global.GPS_LATITUDE = latitude
                Global.GPS_LONGITUDE = longitude
                Global.BATTERY = battery
                Global.MISSION_STATUS = 0
                if drone_id == 0:
                    if Global.COLLECT_FIRE_GPS_COORDINATES is True:
                        # print("Saving fire GPS")
                        log.log("Saving Fire Coordinates")
                        save_fire_gps_coordinates(latitude,longitude)
                    if Global.COLLECT_GPS_COORDINATE is True:
                        # print("IN SAVE GPS")
                        log.log("Saving People Coordinates")
                        save_gps_coordinates(latitude,longitude)
                        Global.COLLECT_GPS_COORDINATE = False
                    if Global.COLLECT_FLOOD_GPS_COORDINATES is True:
                        log.log("Saving Flood Coordinates")
                        
                        # print("Saving flood coordinates")
                        save_flood_gps_coordinates(latitude, longitude)
                    if Global.COLLECT_INCIDENT_GPS_COORDINATES is True:
                        # print("Saving incident GPS")
                        log.log("Saving Incident Coordinates")
                        save_incident_gps_coordinates(latitude, longitude)
                    if Global.COLLECT_STRUCTURAL_DAMAGE_GPS_COORDINATES is True:
                        # print("Saving structural damage GPS")
                        log.log("Saving structural damage Coordinates")

                        save_structural_damage_gps_coordinates(latitude, longitude)
                drone_data = {
                    'battery': battery,
                    'latitude' : latitude,
                    'longitude' : longitude,
                    'altitude' : altitude,
                    'distance_from_home' : distance_from_home,
                    'compass_heading' : compass_heading,
                    'companion_status' : companion_status, 
                    'drone_connection_status' : Global.DRONE_CONNECTION_STATUS,
                    'drone_id': drone_id  
                }
                data_to_send.append(drone_data)
    # print("Data : ",data_to_send)
    return jsonify(data_to_send) 


@app.route("/api/get_gps_fire",methods=['GET'])

def get_gps_fire():
    cursor = conn.cursor()
    date = str(datetime.datetime.now().date())
    sql = "SELECT latitude, longitude, captured_image_id FROM detected_fire_location WHERE date = %s"
    cursor.execute(sql,[date])
    gps_data = cursor.fetchall()
    #converting tuple to list
    gps_data = list(gps_data) 
    data = []
    image_id = []
    points = []
    for i in gps_data:
        coordinates = [i[1],i[0]]
        image_id.append(i[2])
        #creating geojson
        points.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": coordinates
            }
        })

    data = {"gps":points,"image_id": image_id}
    return jsonify(data)

@app.route("/api/get_gps_flood",methods=['GET'])

def get_gps_flood():
    cursor = conn.cursor()
    date = str(datetime.datetime.now().date())
    sql = "SELECT latitude, longitude, captured_image_id FROM detected_flood_location WHERE date = %s"
    cursor.execute(sql,[date])
    gps_data = cursor.fetchall()
    #converting tuple to list
    gps_data = list(gps_data) 
    data = []
    image_id = []
    points = []
    for i in gps_data:
        coordinates = [i[1],i[0]]
        image_id.append(i[2])
        #creating geojson
        points.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": coordinates
            }
        })

    data = {"gps":points,"image_id": image_id}
    return jsonify(data)

@app.route("/api/get_gps_incidents",methods=['GET'])

def get_gps_incidents():
    cursor = conn.cursor()
    date = str(datetime.datetime.now().date())
    sql = "SELECT latitude, longitude, captured_image_id FROM detected_incident_location WHERE date = %s"
    cursor.execute(sql,[date])
    gps_data = cursor.fetchall()
    #converting tuple to list
    gps_data = list(gps_data) 
    data = []
    image_id = []
    points = []
    for i in gps_data:
        coordinates = [i[1],i[0]]
        image_id.append(i[2])
        #creating geojson
        points.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": coordinates
            }
        })

    data = {"gps":points,"image_id": image_id}
    print("images ----------------------------------------------- : ", data)

    return jsonify(data)

@app.route("/api/get_gps_structural_damage",methods=['GET'])

def get_gps_structural_damage():
    cursor = conn.cursor()
    date = str(datetime.datetime.now().date())
    sql = "SELECT latitude, longitude, captured_image_id FROM detected_structural_damage_location WHERE date = %s"
    cursor.execute(sql,[date])
    gps_data = cursor.fetchall()
    #converting tuple to list
    gps_data = list(gps_data) 
    print("images ----------------------------------------------- : ", gps_data)

    data = []
    image_id = []
    points = []
    for i in gps_data:
        coordinates = [i[1],i[0]]
        image_id.append(i[2])
        #creating geojson
        points.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": coordinates
            }
        })

    data = {"gps":points,"image_id": image_id}

    return jsonify(data)



@app.route("/api/get_live_gps",methods=['GET'])
def get_live_gps():
    coordinates = [Global.GPS_LONGITUDE, Global.GPS_LATITUDE]
    point = {
         "geometry": {"type": "Point", "coordinates": coordinates }, "type": "Feature", "properties": {}}

    log.log(point)
    print("Live GPS :",point)
    return jsonify(point)


# @app.route("/api/drone_parameters",methods=['GET'])

# def drone_parameters():
#     data = send_drone_parameters()
#     return jsonify(data)


@app.route("/api/get_current_gps",methods=['GET'])
def get_current_gps():
    data = requests.get(DRONES_HOSTNAME[0]['HOSTNAME_DRONEKIT']+"/drone/api/get_location")
    print("data from drone : ",data.json())
    if data.status_code == 200:
        coordinates = data.json()
        latitude = coordinates['lat']
        longitude = coordinates['lon']
        gps_coordinates = [latitude, longitude]
        point = {
            "geometry" : {"type":"Point","coordinates": gps_coordinates}, "type": "Feature", "properties": {}
        }
        log.log(jsonify(point))
        return jsonify(point)



@app.route("/api/get_3d_model",methods=['GET'])
def get_3d_model():
    return send_file("./static/3d_model/model.gltf",mimetype="model/gltf+json",attachment_filename='model.gltf')


# Todo - add first coordinate as last coordinate
@app.route("/api/polygon_coordinates",methods=['POST'])
def polygon_coordinates():
    data_json = request.get_json()
    coordinates_data = []
    latitude = []
    longitude = []
    polygons = []

    for coordinates in data_json["output_data"]:
        temp = []
        temp.append(coordinates['latitude'])
        temp.append(coordinates['longitude'])
        latitude.append(coordinates['latitude'])
        longitude.append(coordinates['longitude'])
        coordinates_data.append(temp)

    if config.TOTAL_DRONES == 1:
        path_coordinates = path_planning(latitude,longitude)
        path_coordinates_json = { "polygon1": path_coordinates }

    else:
        path_coordinates = path_planning_multiple_drone(coordinates_data)

        for polygon in range(0,len(path_coordinates)) :
            temp = []
            for points in path_coordinates[polygon]:
                temp.append([points[1],points[0]])
            polygons.append(temp)
        path_coordinates_json = { "polygon1": polygons[0], "polygon2": polygons[1] }

        
    response = app.response_class(response=json.dumps(path_coordinates_json),status=200,mimetype='application/json')
    return response


@app.route("/api/polygon_coordinates_fixed",methods=['GET'])
def polygon_coordinates_fixed():

    drone1 = [
        ['73.822061','20.013353'],
        ['73.82202160','20.01335760'],
        ['73.82193980','20.01335130'],
        ['73.82194120','20.01333240'],
        ['73.82202030','20.01333740'],
        ['73.82202030', '20.01331730'],
        ['73.82194120', '20.01331220'],
        ['73.82194120', '20.01329330'],
        ['73.82201900', '20.01329960'],
        ['73.82204310', '20.01336520']
    ]

    drone2 = [
        ['73.822042', '20.013432'],
        ['73.82193180', '20.01342440'],
        ['73.82193030', '20.01344550'],
        ['73.82202300', '20.01345090'],
        ['73.82202130', '20.01346900'],
        ['73.82192980','20.01346530'],
        ['73.82192980', '20.01347950'],
        ['73.82201920', '20.01348800'],
        ['73.82203140', '20.01343570']
    ]
    path_coordinates_json = { "polygon1": drone1, "polygon2": drone2 }

        
    response = app.response_class(response=json.dumps(path_coordinates_json),status=200,mimetype='application/json')
    return response