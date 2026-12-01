
# For counting number of people in set of frame

VIDEO_FPS = 20

TIME_GAP = 1


#for calculating Drone 2 Obj distance

SENSOR_WIDTH = 2.74

CAMERA_FOCAL_LENGTH = 3.6	

AVERAGE_PERSON_WIDTH = 22

FLASK_PORT = 5000

# DRONE_HOSTNAME_1 = "http://localhost:6000"
# DRONE_HOSTNAME_DRONEKIT_1 = "http://localhost:6000"

# DRONE_HOSTNAME_2 = "http://localhost:6000"
# DRONE_HOSTNAME_DRONEKIT_2 = "http://localhost:6000"

# One actual drone and one mock drone

#DRONES_HOSTNAME = [
#  {
#    'HOSTNAME': 'http://192.168.0.120:5000',
#    'HOSTNAME_DRONEKIT': 'http://192.168.0.120:5001'
#  },
#  {
#    'HOSTNAME': 'http://localhost:6001',
#    'HOSTNAME_DRONEKIT': 'http://localhost:6001'
#  }
#]

# For Actual drones

DRONES_HOSTNAME = [
  {
    'HOSTNAME': 'http://192.168.0.120:5000',
    'HOSTNAME_DRONEKIT': 'http://192.168.0.120:5001'
  },
  {
    'HOSTNAME': 'http://192.168.0.121:5000',
    'HOSTNAME_DRONEKIT': 'http://192.168.0.121:5001'
  }
]

# For test purposes

# DRONES_HOSTNAME = [
#   {
#     'HOSTNAME': 'http://localhost:6000',
#     'HOSTNAME_DRONEKIT': 'http://localhost:6000'
#   },
#   {
#     'HOSTNAME': 'http://localhost:6001',
#     'HOSTNAME_DRONEKIT': 'http://localhost:6001'
#   }
# ]

TOTAL_DRONES = 2


NodeODM_IP = "localhost"
NodeODM_PORT = "3000"


SECRET_KEY = '6472491661b3385d47716babb1b8ec125495e50eaaa2d30369f12bd38f1f4024'

TWILIO_ACCOUNT_ID = "ACc9949034bde076d64670a33b1b215fcb"
TWILIO_ACCOUNT_TOKEN = "75b69af0d27b384103e6f6699b47e85d"

THINGSPEAK_READ_KEY = "QIVRJD5UHR88LVEJ"
THINGSPEAK_WRITE_KEY = "TEPISCJ9TFCSM44P"
THINGSPEAK_URL = "https://api.thingspeak.com/"

SMS_NUMBER = "+1 251 564 0316"
SMS_TO = ["+91 8421985646", "+91 7498659885", "+91 7498659885"]

# DB Configurations
DB_USER = "team_nikola"
DB_PASSWORD = "password"

DISASTER_DETECTION = False

# Live alerts configuration

sms_alerts = False
call_alerts = False

# Log Confifuration

LIVE_LOGGING = False
DB_LOGGING = False

# random_port = random.randint(10000,65534)
LOG_HOST = "127.0.0.1"
LOG_PORT = 9011

USE_GPU = False

# For skipping frames from people detection
SKIP_FRAMES = False
