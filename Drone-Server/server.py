
#Importing Libraries - Flask
import requests
from flask import Flask, Response, request


#Import Other Libraries
import json
import cv2 as cv

#cap = cv.VideoCapture(0)

app = Flask(__name__)




def gen():
    cap = cv.VideoCapture(0)
    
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
    return Response("{'body':'Data recieved'}",status=200,mimetype='application/json')

if __name__ == "__main__":
    app.run(host='0.0.0.0',debug=True)
