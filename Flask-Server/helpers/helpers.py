from initialize import *
from communications.sms_support import send_sms
from communications.call_support import send_call
# from initialize import COLLECT_GPS_COORDINATE
import Global



def save_gps_coordinates(latitude, longitude):
    log.log("Detected People GPS Location Saved")
    date = str(datetime.datetime.now().date())
    time = str(datetime.datetime.now().time())
    time = time.split('.')[0]          #Time without milliseconds
    Global.PEOPLE_LATITUDE = latitude
    Global.PEOPLE_LONGITUDE = longitude
    aa = [latitude, longitude, Global.TOTAL_PEOPLE_DETECTED, Global.SEARCH_RADIUS]
    sql = "INSERT INTO people_location(date, time, latitude, longitude, total_people, captured_image_id, search_radius) VALUES(%s, %s, %s, %s, %s, %s, %s)"
    cursor = conn.cursor()
    send_call(latitude, longitude, Global.TOTAL_PEOPLE_DETECTED, Global.SEARCH_RADIUS)
    send_sms(latitude, longitude, Global.TOTAL_PEOPLE_DETECTED, Global.SEARCH_RADIUS)
    cursor.execute(sql,(date, time, latitude, longitude, Global.TOTAL_PEOPLE_DETECTED, Global.IMAGE_ID, str(Global.SEARCH_RADIUS)))
    conn.commit()
    cursor.close()


def save_fire_gps_coordinates(latitude, longitude):
    log.log("Detected Fire GPS Location Saved")
    date = str(datetime.datetime.now().date())
    time = str(datetime.datetime.now().time())
    time = time.split('.')[0]             #Time without milliseconds
    Global.FIRE_LATITUDE = latitude
    Global.FIRE_LONGTITUDE = longitude
    sql = "INSERT INTO detected_fire_location(date, time, latitude, longitude, captured_image_id) VALUES(%s, %s, %s, %s, %s)"
    cursor = conn.cursor()
    cursor.execute(sql,(date, time, latitude, longitude, Global.FIRE_IMAGE_ID))
    conn.commit()
    cursor.close()


def save_flood_gps_coordinates(latitude, longitude):
    log.log("Detected Flood GPS Location Saved")
    date = str(datetime.datetime.now().date())
    time = str(datetime.datetime.now().time())
    time = time.split('.')[0]             #Time without milliseconds
    Global.FLOOD_LATITUDE = latitude
    Global.FLOOD_LONGITUDE = longitude
    sql = "INSERT INTO detected_flood_location(date, time, latitude, longitude, captured_image_id) VALUES(%s, %s, %s, %s, %s)"
    cursor = conn.cursor()
    cursor.execute(sql,(date, time, latitude, longitude, Global.FLOOD_IMAGE_ID))
    conn.commit()
    cursor.close()


def save_incident_gps_coordinates(latitude, longitude):
    log.log("Detected Incident GPS Location Saved")
    date = str(datetime.datetime.now().date())
    time = str(datetime.datetime.now().time())
    time = time.split('.')[0]             #Time without milliseconds
    Global.INCIDENT_LATITUDE = latitude
    Global.INCIDENT_LONGITUDE = longitude
    sql = "INSERT INTO detected_incident_location(date, time, latitude, longitude, captured_image_id) VALUES(%s, %s, %s, %s, %s)"
    cursor = conn.cursor()
    cursor.execute(sql,(date, time, latitude, longitude, Global.INCIDENT_ID))
    conn.commit()
    cursor.close()

def save_structural_damage_gps_coordinates(latitude, longitude):
    log.log("Detected Structural damage GPS Location Saved")
    date = str(datetime.datetime.now().date())
    time = str(datetime.datetime.now().time())
    time = time.split('.')[0]             #Time without milliseconds
    Global.STRUCTURAL_DAMAGE_LATITUDE = latitude
    Global.STRUCTURAL_DAMAGE_LONGITUDE = longitude
    sql = "INSERT INTO detected_structural_damage_location(date, time, latitude, longitude, captured_image_id) VALUES(%s, %s, %s, %s, %s)"
    cursor = conn.cursor()
    cursor.execute(sql,(date, time, latitude, longitude, Global.STRUCTURAL_DAMAGE_ID))
    conn.commit()
    cursor.close()

def preflight_checks():
    while Global.SEND_PREFLIGHT_DATA:
        try:
            data_to_send = []
            for drone_id in range(0,config.TOTAL_DRONES):
                data = requests.get(DRONES_HOSTNAME[drone_id]['HOSTNAME_DRONEKIT'] + "/drone/api/get_preflight_checks")
                if data.status_code == 200:
                    preflight_data = data.json()
                    fc_connection = preflight_data["fc_connection"]
                    accelerometer = preflight_data["Accelerometer"]
                    barometer = preflight_data["Barometer"]
                    compass = preflight_data["Compass"]
                    gps_status = preflight_data["GPS_status"]
                    gps_visible_sat = preflight_data["GPS_visible_sat"]
                    ekf_status = preflight_data["EKF_status"]
                    battery_level = preflight_data["Battery_level"]
                    system_status = preflight_data["System_status"]
                    is_armable = preflight_data["Is_armable"]
                    heart_beat = preflight_data["Heart_beat"]

                    if fc_connection == True:
                        fc_connection_status = "success"
                    else:
                        fc_connection_status = "failed"
                    
                    if accelerometer == True:
                        accelerometer_status = 'success'
                    else:
                        accelerometer_status = 'failed'
                    
                    if barometer == True:
                        barometer_status = 'success'
                    else:
                        barometer_status = 'failed'

                    if compass == True:
                        compass_status = "success"
                    else:
                        compass_status = "failed"

                    if gps_status == 0 or gps_status == 1:
                        gps_status_ui = "no lock"
                    elif gps_status == 2:
                        gps_status_ui = "2d lock"
                    elif gps_status == 3:
                        gps_status_ui = "3d lock"

                    
                    if ekf_status == True:
                        ekf_status_ui = "success"
                    else:
                        ekf_status_ui = "failed"

                    if battery_level >= 80:
                        battery_level_status = "success"
                    else:
                        battery_level_status = "failed"


                    if is_armable == True:
                        is_armable_status = "success"
                    else:
                        is_armable_status = "failed"

                    if heart_beat <= 5:
                        heart_beat_status = "success"
                    else:
                        heart_beat_status = "failed"

                    data = {
                        "fc_connection" : fc_connection_status,
                        "accelerometer" : accelerometer_status,
                        "barometer" : barometer_status,
                        "compass" : compass_status,
                        "gps_status" : gps_status_ui,
                        "gps_visible_sat" : gps_visible_sat,
                        "ekf_status" : ekf_status_ui,
                        "battery_level" : battery_level_status,
                        "system_status" : system_status,
                        "is_armable" : is_armable_status,
                        "heart_beat" : heart_beat_status,
                        "drone_id": drone_id,
                    }
                    data_to_send.append(data)

            socketio.emit("data", { "data": data_to_send }, namespace='/preflight_checks')
            socketio.sleep(5)
        except Exception as e:
            log.log(str(e))