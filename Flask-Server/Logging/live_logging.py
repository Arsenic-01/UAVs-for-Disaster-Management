
import socket
import random
import config
import datetime
import pymysql 
from flask_socketio import SocketIO, emit
from threading import Thread
from initialize import *

live_logging = config.LIVE_LOGGING

log_thread = Thread()
# db_logging = config.DB_LOGGING

try:
    c = pymysql.connect(host='localhost',user=config.DB_USER,passwd = config.DB_PASSWORD,port = 3306,db="uav_for_disaster_management")
    cur = c.cursor()
except Exception as e:
    print("[Error in connecting to DB]" + str(e))



HOST = config.LOG_HOST
PORT = config.LOG_PORT


HEADERSIZE = 10

print("Logger PORT : ",PORT)

conn = ''


# For asynchronously setting up the logger
@socketio.on('connect',namespace='/log_server_setup')
def log_server_setup():
    global log_thread
    print("Log server completed ")
    thread = socketio.start_background_task(setupLogServer())


# For setting websocker connection with log client
def setupLogServer():
    if live_logging == True:
        try:
            global conn
            s = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((HOST,PORT))
            s.listen(5)
            conn, addr = s.accept()
            
        except:
            print("Live logging Failed ")
        


def log(msg,msg_type='msg',db=False):
    print("Log msg ",msg)
    if live_logging == True:
        try:
            data = "~"+ msg_type + "~" + msg
            # Add length of msg as header at start of the msg
            new_msg = f'{len(data):<{HEADERSIZE}}' + data
            conn.send(bytes(new_msg, "utf-8"))
        except Exception as e:
            print("Live logging Failed due to ",e)

        try:

            if db == True:
                sql = "INSERT INTO Logs (date, time, message, log_type) VALUES (%s, %s, %s, %s)"
                date = datetime.datetime.now().date()
                time = datetime.datetime.now().time()
                cur.execute(sql,(date, time, msg, msg_type))
                c.commit()
        except Exception as e:
            print("DB logging Failed due to ",e)
        
        

