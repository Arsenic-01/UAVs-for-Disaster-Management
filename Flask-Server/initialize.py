import os
import statistics 
from statistics import mode, mean
import glob
import requests
import urllib.request
import json
import random
import uuid
import socket
from PIL import Image
from time import sleep
import datetime
from threading import Thread, Event
import math
import sys
from enum import IntEnum
from functools import wraps
import atexit


from flask_socketio import SocketIO, emit
import cv2 as cv
import numpy as np
from tensorflow.keras.models import load_model

# from tensorflow.keras.models import load_model
import tensorflow.compat.v1 as tf
tf.disable_v2_behavior()
from flask import Flask, render_template, request,Response, session, redirect, url_for, jsonify,send_file, stream_with_context
import pymysql
import asyncio
from scipy.spatial.transform import Rotation as Rot
import orjson
from flask_cors import CORS


from pyproj import Transformer, Proj, transform
from shapely import geometry, wkt
from shapely.geometry import Polygon
from shapely.ops import linemerge, unary_union, polygonize
from centerline.geometry import Centerline
from twilio.rest import Client
from apscheduler.schedulers.background import BackgroundScheduler
#  jobs.thingspeak_data
from jobs.thingspeak_data import *





from ODM.api import *  #PyODM

import config


if config.USE_GPU is True:
    # For forcing TF to use CPU instead of GPU
    os.environ["CUDA_VISIBLE_DEVICES"]="0"
else:
    os.environ["CUDA_VISIBLE_DEVICES"]="-1"


app = Flask(__name__)
CORS(app)


socketio = SocketIO(app, async_mode='threading', logger=True, engineio_logger=True, monitor_clients=True)

# It necessary that this import is after socketio, app object creation
import Logging.live_logging as log

app.secret_key = config.SECRET_KEY

app.config['DEBUG'] = False

app.config['HOST'] = '0.0.0.0'
# app.make_null_session

twilio_client = Client(config.TWILIO_ACCOUNT_ID, config.TWILIO_ACCOUNT_TOKEN)


use_fire_detection = False

DRONES_HOSTNAME = config.DRONES_HOSTNAME
thread = Thread()
thread1 = Thread()
thread2 = Thread()

threads = [thread1, thread2]
thread_stop_event = Event()



# Becomes true when people are detected 




AVERAGE_PERSON_WIDTH = config.AVERAGE_PERSON_WIDTH



if thread.isAlive():
    DRONE_CONNECTION_STATUS = 'Online'


conn = pymysql.connect(host='localhost',user=config.DB_USER,passwd = config.DB_PASSWORD,port =3306,db="uav_for_disaster_management")


scheduler = BackgroundScheduler()

scheduler.add_job(func=update_thingspeak_channel, trigger="interval", seconds=30)

scheduler.start()

atexit.register(lambda: scheduler.shutdown())

detection_graph = tf.Graph()
with detection_graph.as_default():
  od_graph_def = tf.GraphDef()
  with tf.gfile.GFile('./model/frozen_inference_graph.pb', 'rb') as fid:
    serialized_graph = fid.read()
    od_graph_def.ParseFromString(serialized_graph)
    tf.import_graph_def(od_graph_def, name='')


# disaster_detection_model=load_model("./model/disaster_detection.h5")


def load_disaster_model():
    model = load_model("./model/disaster_detection_v2.h5") # updated to v2 model
    model._make_predict_function() 
    print('model loaded') # just to keep track in your server
    return model

tf_session_drone1 = tf.Session(graph=detection_graph)
tf_session_drone2 = tf.Session(graph=detection_graph)


image_tensor = detection_graph.get_tensor_by_name('image_tensor:0')
detection_boxes = detection_graph.get_tensor_by_name('detection_boxes:0')
detection_scores = detection_graph.get_tensor_by_name('detection_scores:0')
detection_classes = detection_graph.get_tensor_by_name('detection_classes:0')
num_detections = detection_graph.get_tensor_by_name('num_detections:0')