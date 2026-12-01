import requests
import json
import cv2 as cv
from flask import Flask, Response, request
#from flaskthreads import AppContextThread
import MySQLdb
app = Flask(__name__)

# conn = MySQLdb.connect(host='localhost',user='team_nikola',passwd='password',port=8090, db="fake_data")

counter = 1
def gen():
    cap = cv.VideoCapture("fire.mp4")

    while True:

        ret, frame = cap.read()

        if ret == False:
            break

        (flag, frame) = cv.imencode(".jpg",frame)

        yield (b'--frame\r\n'
                b'Content-Type: image/jpeg\r\n\r\n'+ bytearray(frame)+ b'\r\n')


    cap.release()


@app.route("/drone/api/send_stream",methods=["POST","GET"])

def send_stream():
    
   return Response(gen(),mimetype='multipart/x-mixed-replace; boundary=frame')

   

@app.route("/drone/api/get_data",methods=["POST"])

def get_data():
    data = request.get_json()
    print("Data from server : ",data)
    total_people = data['total_people']
    print("total people : ",total_people)
    latitude = "28.620585"
    longitude = "77.228609"
    data = {'total_people':total_people,'latitude':latitude,'longitude':longitude}
   # headers = {'Content-Type':'application/json', 'Accept':'text/plain' }
   # r = requests.post('http://192.168.1.108:5000/api/detected_gps_coordinates',headers=headers,json=data)

   # print("status : ",r)
    response = app.response_class(response=json.dumps(data),status=200,mimetype='application/json')
   # return Response("{'body':'Data recieved'}",status=200,mimetype='application/json')
    return response

@app.route("/drone/api/get_drone_parameters",methods=["GET"])

# 20.012724330741143, 73.82043013147933
def get_drone_parameter():
    global counter
    battery = 10 
    latitude = "20.012915767312915"
    longitude = "73.82124666728396"
    altitude = 1500
    gps_location = "212332"
    distance_from_home = 1500
    compass_heading = "heading"
    companion_status = "Up"
    # cursor = conn.cursor()
    # sql = "INSERT INTO fake_dashboard_data VALUES(%s,%s,%s,%s,%s,%s,%s,%s)"
    # cursor.execute(sql,(counter, battery, latitude, longitude,gps_location, altitude, compass_heading, companion_status))
    # conn.commit()
    counter = counter + 1
    json_data = {
            "battery" : battery,
            "latitude" : latitude,
            "longitude" : longitude,
            "gps_location" : gps_location,
            "altitude" : altitude,
            "distance_from_home" : distance_from_home,
            "compass_heading" : compass_heading,
            "companion_status" : companion_status
            }
    response = app.response_class(response= json.dumps(json_data),status=200,mimetype='application/json')

    return response

@app.route("/drone/api/get_preflight_checks",methods=['GET'])
def get_preflight_checks():
    f = True
    if f == True:
        json_data = {
                "fc_connection" : True,
                "Accelerometer" : True,
                "Barometer" : True,
                "Compass" : True,
                "GPS_status" : 3,
                "GPS_visible_sat" : "10",
                "EKF_status" : True,
                "Battery_level" : 80,
                "System_status" : "STANDBY",
                "Is_armable" : True,
                "Heart_beat" : 3
            }
    else:
        json_data = {
                "fc_connection" : False,
                "Accelerometer" : True,
                "Barometer" : False,
                "Compass" : False,
                "GPS_status" : 0,
                "GPS_visible_sat" : "0",
                "EKF_status" : False,
                "Battery_level" : 0,
                "System_status" : "POWEROFF",
                "Is_armable" : False,
                "Heart_beat" : 100
            }
        
    
    response = app.response_class(response=json.dumps(json_data),status=200,mimetype='application/json')
    return response

# @app.route("/drone/api/fake_dashboard_data",methods=['GET'])
# def fake_dashboard_data():
#     global counter
#     cursor = conn.cursor()
#     sql = "SELECT * FROM fake_dashboard_data WHERE id = %s"
#     cursor.execute(sql,[counter])
#     data = cursor.fetchone()
#     data = list(data)
#     print("data ",data)
#     battery_level = data[1]
#     lat = data[2]
#     lon = data[3]
#     gps_location = data[4]
#     alt = data[5]
#     distance_from_home = 150
#     compass_heading = data[6]
#     companion_status = data[7]
    
    
#     counter = counter + 1
#     json_data = {
#             "battery" : battery_level,
#             "latitude" : lat,
#             "longitude" : lon,
#             "gps_location" : gps_location,
#             "altitude" : alt,
#             "distance_from_home" : distance_from_home,
#             "compass_heading" : compass_heading,
#             "companion_status" : companion_status
#             }
#     response = app.response_class(response= json.dumps(json_data),status=200,mimetype='application/json')

#     return response
    
@app.route("/drone/api/get_location",methods=['GET'])
def get_location():
    #global vehicle
    #location = vehicle.location.global_frame
    lat = "20.013707"
    lon = "73.822350"
    alt = "3434"
    result = {'lat' : lat, 'lon' : lon, 'alt' : alt}
    response = app.response_class(response=json.dumps(result),status=200,mimetype='application/json')
    return response
            
if __name__ == "__main__":
    app.run(host='0.0.0.0',port=6001,debug=True)

