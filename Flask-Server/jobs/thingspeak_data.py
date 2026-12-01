# from initialize import conn
import requests
import Global
import datetime
import pymysql
import config

conn1 = pymysql.connect(host='localhost',user=config.DB_USER,passwd = config.DB_PASSWORD,port =3306,db="uav_for_disaster_management")


def update_thingspeak_db_data():
  # log.log("Executing Job")
  date = str(datetime.datetime.now().date())
  sql = "INSERT INTO thingspeak_data(people_latitude, people_longitude, fire_latitude, fire_longitude, flood_latitude, flood_longitude, battery, mission_status, created_at) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)"
  cursor = conn1.cursor()
  cursor.execute(sql,(Global.PEOPLE_LATITUDE, Global.PEOPLE_LONGITUDE, Global.FIRE_LATITUDE, Global.FIRE_LONGTITUDE, Global.FLOOD_LATITUDE, Global.FLOOD_LONGITUDE, Global.BATTERY, Global.MISSION_STATUS, date))
  conn1.commit()
  cursor.close()



def update_thingspeak_channel():
  url = config.THINGSPEAK_URL + "update"
  read_key = config.THINGSPEAK_READ_KEY
  write_key = config.THINGSPEAK_WRITE_KEY
  date = str(datetime.datetime.now().date())
  msg = ''

  if Global.TOTAL_PEOPLE_DETECTED != 0:
    msg = 'People detected !!!'
  elif Global.FIRE_LATITUDE != 0:
    msg = 'Fire detected !!!'
  elif Global.FLOOD_LATITUDE != 0:
    msg = 'Flood detected !!!'
  
  params = {
    'api_key': write_key,
    'field1': Global.PEOPLE_LATITUDE,
    'field2': Global.PEOPLE_LONGITUDE,
    'field3': Global.FIRE_LATITUDE,
    'field4': Global.FIRE_LONGTITUDE,
    'field5': Global.FLOOD_LATITUDE,
    'field6': Global.FLOOD_LONGITUDE,
    'field7': Global.TOTAL_PEOPLE_DETECTED,
    'field8': Global.MISSION_STATUS,
    'status': msg
  }

  try:
    response = requests.get(url, params=params)
    if response.status_code == 200:
      print('Thingspeak data uploaded ')
  except:
    print('Thingspeak API errors')


