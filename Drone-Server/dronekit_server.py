#importing flask libraries
import requests
from flask import Flask, Response, request

#importing dronekit libraries
from dronekit import connect, VehicleMode, LocationGlobalRelative, APIException, LocationLocal, TimeoutError
from pymavlink import mavutil
import time

#importing config files
import config

#importing other libraries
import json

#Connection settings from config.py file
connection_string = config.connection_string
baudrate = config.baudrate



#Global variable for safe launch sequence and better safety
vehicle = ''
IS_FC_CONNECTED = False
IS_FC_ARMABLE = False


app = Flask(__name__)

def connect_to_drone(): 
    print("[ INFO ] Connecting to vehicle on "+connection_string)
    try:
        global vehicle
        vehicle = connect(connection_string, wait_ready=True, baud=baudrate)
        global IS_FC_CONNECTED
        IS_FC_CONNECTED = True
    except OSError:
        print("[ ERROR ] No Serial Port detected!")
    except APIException:
        print("[ ERROR ] Timeout!")
    
    print("[ INFO  ] Giving 5 seconds to FC to perform pre-flight checks.")
    time.sleep(5)
    global IS_FC_ARMABLE
    IS_FC_ARMABLE = vehicle.is_armable


@app.route("/drone/api/get_location",methods=['GET'])
def get_location():
    global vehicle
    location = vehicle.location.global_frame
    lat = location.lat
    lon = location.lon
    alt = location.alt
    result = {'lat' : lat, 'lon' : lon, 'alt' : alt}
    response = app.response_class(response=json.dumps(result),status=200,mimetype='application/json')
    return response

@app.route("/drone/api/get_preflight_checks",methods=["GET"])

def get_preflight_checks():
    global IS_FC_CONNECTED
    if IS_FC_CONNECTED:
        try:
            global IS_FC_ARMABLE
            gps_fix_type = vehicle.gps_0.fix_type
            gps_sats_visible = vehicle.gps_0.satellites_visible
            ekf_status = vehicle.ekf_ok
            system_status = vehicle.system_status.state
            IS_FC_ARMABLE = vehicle.is_armable
            last_heartbeat = vehicle.last_heartbeat
            battery = vehicle.battery
            battery_level = battery.level
            json_data = {
                        "fc_connection":IS_FC_CONNECTED,
                        "Accelerometer":True,
                        "Barometer":True,
                        "Compass":True,
                        "GPS_status":gps_fix_type,
                        "GPS_visible_sat":gps_sats_visible,
                        "EKF_status":ekf_status,
                        "Battery_level":battery_level,
                        "System_status":system_status,
                        "Is_armable":IS_FC_ARMABLE,
                        "Heart_beat":last_heartbeat
            }
            response = app.response_class(response= json.dumps(json_data),status=200,mimetype='application/json')
            return response
        except (TimeoutError,AttributeError):
            json_data = {
                        "fc_connection":False,
                        "Accelerometer":False,
                        "Barometer":False,
                        "Compass":False,
                        "GPS_status":0,
                        "GPS_visible_sat":0,
                        "EKF_status":False,
                        "Battery_level":0,
                        "System_status":'POWEROFF',
                        "Is_armable":False,
                        "Heart_beat":100
            }
            connect_to_drone()
            response = app.response_class(response= json.dumps(json_data),status=200,mimetype='application/json')
            return response
    else:
        json_data = {
                    "fc_connection":False,
                        "Accelerometer":False,
                        "Barometer":False,
                        "Compass":False,
                        "GPS_status":0,
                        "GPS_visible_sat":0,
                        "EKF_status":False,
                        "Battery_level":0,
                        "System_status":'POWEROFF',
                        "Is_armable":False,
                        "Heart_beat":100
        }
        connect_to_drone()
        response = app.response_class(response= json.dumps(json_data),status=200,mimetype='application/json')
        return response


@app.route("/drone/api/get_drone_parameters",methods=["GET"])

def get_drone_parameter():
    battery = vehicle.battery
    battery_level = battery.level
    battery_voltage = battery.voltage
    
    location_obj = vehicle.location.global_relative_frame
    location_local = vehicle.location.local_frame
    lat = location_obj.lat
    lon = location_obj.lon
    alt = location_obj.alt
    gps_location = str(lat)+','+str(lon)
    distance_from_home = vehicle.location.local_frame.distance_home()
    #print(type(distance_from_home))
    #Distance from home is given 3D when 'down' is known, otherwise 2D distance

    compass_heading = vehicle.heading

    companion_status = "up"
    json_data = {
            "battery" : battery_level,
            "latitude" : lat,
            "longitude" : lon,
            "gps_location" : gps_location,
            "altitude" : alt,
            "distance_from_home" : distance_from_home,
            "compass_heading" : compass_heading,
            "companion_status" : companion_status
            }
    response = app.response_class(response= json.dumps(json_data),status=200,mimetype='application/json')

    return response


#@app.route("/drone/api/prearm_check", methods=["POST","GET"])


if __name__ == "__main__":
    print("[ INFO ] Dronekit Script Started.. ")
    print("[ INFO ] Connecting to vehicle on "+connection_string)
    try:
        vehicle = connect(connection_string, wait_ready=True, baud=baudrate)
        IS_FC_CONNECTED = True
    except OSError:
        print("[ ERROR ] No Serial Port detected!")
    except APIException:
        print("[ ERROR ] Timeout!")
    
    print("[ INFO  ] Giving 5 seconds to FC to perform pre-flight checks.")
    time.sleep(5)
    IS_FC_ARMABLE = vehicle.is_armable

    app.run(host='0.0.0.0',debug=True,port=5001,use_reloader=False)

