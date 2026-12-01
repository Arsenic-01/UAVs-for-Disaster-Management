import socket
import argparse
import datetime
import time
import sys

from rich.console import Console
from termcolor import colored
import socketio

import config


# Size header representing length of incoming msg from server  
HEADERSIZE = 10

# Initializing console object
console = Console(width=100)

# Initializing socketio client
sio = socketio.Client()

# Initializing argument parser object
ap = argparse.ArgumentParser()

# Adding arguments to parser object
ap.add_argument("--ip",required=False)
ap.add_argument("--log_port",required=False)
ap.add_argument("--server_port",required=False)

# Parsing arguments from user
args = vars(ap.parse_args())

if args["ip"] == None or args["log_port"] == None:
    SERVER_HOST = config.LOG_HOST
    SERVER_PORT = config.LOG_PORT
    SETUP_PORT = config.FLASK_PORT
else:
    SERVER_HOST = args["ip"]
    SERVER_PORT = int(args["log_port"])
    SETUP_PORT = int(args["server_port"]) 



print("Logging Server HOST ",SERVER_HOST)
print("Loggging Server PORT :",SERVER_PORT)
print("Server Port : ",SETUP_PORT)


try:
    # Socketio connection is require to starting log setup asynchronously on server
    sio.connect("http://" + SERVER_HOST + ":" + str(SETUP_PORT), namespaces=['/log_server_setup'])
    # Wait for 10 sec inorder to setup logger at server
    time.sleep(10)
    s = socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    s.connect((SERVER_HOST, SERVER_PORT))
    
except (ConnectionRefusedError, socketio.exceptions.ConnectionError):
    print("Connection Refused by Server or Live logging is disabled")
    sio.disconnect()
    sys.exit()


# Disconnect socketio once logger is setup at server
sio.disconnect()

full_msg = ''
new_msg = True
while True:
        
        try:
            data = s.recv(16)
        except ConnectionResetError:
            print("Server Disconnected !")
            sio.disconnect()
            sys.exit()

        if data == b'':
            print("Server Disconnected")
            sio.disconnect()
            sys.exit()
        else:
            if new_msg:
                msglen = int(data[:HEADERSIZE])
                new_msg = False

            full_msg += data.decode("utf-8")

            if len(full_msg)-HEADERSIZE == msglen:

                type = full_msg.split('~')[1]
                msg = full_msg.split('~')[2]
                time = str(datetime.datetime.now())
                if type == 'msg':
                    log = "["+ time + "] Log : "
                    log_text = colored(log, 'blue', attrs=['bold'])
                    msg_text = colored(msg, 'green', attrs=['bold'])
                    print(log_text + msg_text)
                else:   
                    log = "["+ time + "] ERROR : " + msg
                    text = colored(log, 'red', attrs=['bold'])
                    print(text)

                new_msg = True
                full_msg = ''




