import config

#importing dronekit libraries
from dronekit import connect, VehicleMode, LocationGlobalRelative, APIException, LocationLocal, TimeoutError
from pymavlink import mavutil
import time

connection_string = config.connection_string
baudrate = config.baudrate

IS_FC_CONNECTED = False
IS_FC_ARMABLE = False


print("[ INFO ] Dronekit Script Started.. ")
print("[ INFO ] Connecting to vehicle on ",connection_string)
try:
    vehicle = connect(connection_string, baud=baudrate)
    IS_FC_CONNECTED = True
except OSError:
    print("[ ERROR ] No Serial Port detected!")
    IS_FC_CONNECTED = False
except APIException:
    print("[ ERROR ] Timeout!")
    IS_FC_CONNECTED = False
    
#battery = vehicle.battery
#print("Battery: "+str(battery))


def get_preflight_checks():
    if IS_FC_CONNECTED:
        try:
            battery = vehicle.battery
            gps_fix_type = vehicle.gps_0.fix_type
            gps_sats_visible = vehicle.gps_0.satellites_visible
            ekf_status = vehicle.ekf_ok
            battery_level = battery.level
            system_status = vehicle.system_status.state
            IS_FC_ARMABLE = vehicle.is_armable
        except TimeoutError:
            print()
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
                    "Is_armable":IS_FC_ARMABLE
        }
        #print(json_data)
        print("FC Connection %s" % IS_FC_CONNECTED)
        print("GPS STATUS %s" % gps_fix_type)
        print("GPS visible sats: %s" % gps_sats_visible)
        print("EKF Status %s" % ekf_status)
        print("battery level: %s" % battery_level)
        print("System_status %s" % system_status)
        print("FC ARMABLE? %s" % IS_FC_ARMABLE)
    else:
        json_data = {"fc_connection":False}
        print(json_data)


'''
battery = vehicle.battery
battery_level = battery.level
battery_voltage = battery.voltage

location_obj = vehicle.location.global_relative_frame
location_local = vehicle.location.local_frame
lat = location_obj.lat
lon = location_obj.lon
alt = location_obj.alt
    
distance_from_home = location_local.distance_home()
print("distance from home %s" % distance_from_home)
print(type(distance_from_home))
#Distance from home is given 3D when 'down' is known, otherwise 2D distance

compass_heading = vehicle.heading

companion_status = "up"
json_data = {
            "battery" : battery_level,
            "latitude" : lat,
            "longitude" : lon,
            "altitude" : alt,
            "distance_from_home" : distance_from_home,
            "compass_heading" : compass_heading,
            "companion_status" : companion_status
            }

print(json_data)

'''
print("\n\n Printing new function")
while True:
	print("\n\n Printing values")
	get_preflight_checks()
	time.sleep(3)
vehicle.close()
