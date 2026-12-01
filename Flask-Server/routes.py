
from config import DISASTER_DETECTION
from initialize import *
from helpers.helpers import *
from path_planning.grid_based_sweep_coverage import path_planning
import Global
from communications.sms_support import send_sms
from communications.call_support import send_call
# os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "protocol_whitelist;file,rtp,udp"



def drone1_gen():
    log.log("Video Streaming from Drone 1 started")

    disaster_detection_model = load_disaster_model()

    try:
        frame_counter = 0
        disaster_counter = 0
        fire_detection_counter = 0
        if config.SKIP_FRAMES is True:
            SKIP_FRAMES = frame_counter%2
        elif config.SKIP_FRAMES is False:
            SKIP_FRAMES = 1
        AVERAGE_PERSON_WIDTH = config.AVERAGE_PERSON_WIDTH

        capture_people = config.VIDEO_FPS * config.TIME_GAP
        

        drone_stream = requests.get(DRONES_HOSTNAME[int(0)]['HOSTNAME']+'/drone/api/send_stream',stream=True)
        print("drone",drone_stream)
        if drone_stream.status_code != 200:
            log.log("[Streaming] Error while connecting to drone; Status code : "+str(drone_stream.status_code),"error")
            yield b"error"

        byte_frame = b''
        for chunk in drone_stream.iter_content(chunk_size=1024):

            byte_frame += chunk
            a = byte_frame.find(b'\xff\xd8')    
            b = byte_frame.find(b'\xff\xd9')

            
            if a != -1 and b != -1:
                # print("1 : ", capture_people)
                # print("2 : ", frame_counter)
                frame_jpg = byte_frame[a:b+2]
                byte_frame = byte_frame[b+2:]
                incoming_frame = cv.imdecode(np.fromstring(frame_jpg, dtype=np.uint8),cv.IMREAD_COLOR)

                frame_counter = frame_counter + 1
                if frame_counter%5 == 0 and DISASTER_DETECTION is False:
                # if DISASTER_DETECTION is False:

                    # with detection_graph.as_default():
                    
                    people = []
                    DTO_distance = []
                    people_counter = 0
                    actual_frame = incoming_frame # copy of frame
                    frame_height, frame_width, _ = incoming_frame.shape
                    focal_length_pixels = (config.CAMERA_FOCAL_LENGTH/config.SENSOR_WIDTH) * frame_width

                    (boxes, scores, classes, num) = tf_session_drone1.run(
                                                        [detection_boxes, detection_scores, detection_classes, num_detections],
                                                        feed_dict={image_tensor: np.expand_dims(actual_frame, axis=0)})

                    detected = 0
                    for i, box in enumerate(boxes[0]):
                        if scores[0][i] > 0.5 and classes[0][i] == 1.0:
                            detected = detected + 1
                            box_width = box[3] * frame_width
                            distance = ((AVERAGE_PERSON_WIDTH * focal_length_pixels) / box_width) / 39.3701
                            DTO_distance.append(distance)
                            cv.rectangle(actual_frame,(int(box[1]*frame_width),int(box[0]*frame_height)),(int(box[3]*frame_width),int(box[2]*frame_height)),(0,0,255),2)
                        else:
                            break


                    people.append(detected)

                    # print("in ---")
                    # print('cap : ', capture_people)
                    # print('frame : ', frame_counter)
                    if capture_people == frame_counter:
                        actual_distance = 0.0
                        if len(DTO_distance) != 0:
                            actual_distance = mean(DTO_distance)
                        total_people = mode(people)
                        if actual_distance != 0 and total_people != 0:
                            Global.COLLECT_GPS_COORDINATE = True
                            Global.TOTAL_PEOPLE_DETECTED = total_people
                            print("Total people detected on drone 1 :",total_people)
                            Global.SEARCH_RADIUS = actual_distance
                            id = uuid.uuid4() # Generate random uuid
                            Global.IMAGE_ID = id.hex
                            cv.imwrite("./static/detected_people/"+str(id.hex)+".jpg",actual_frame)
                        capture_people = capture_people + (config.VIDEO_FPS * config.TIME_GAP)

                    

                    (flag,out_frame) = cv.imencode(".jpg",actual_frame)

                    
                    yield (b'--frame\r\n'
                        b'Content-Type: image/jpeg\r\n\r\n' + bytearray(out_frame) + b'\r\n')
                elif DISASTER_DETECTION is True:
                    if capture_people == frame_counter:
                        capture_people = capture_people + (config.VIDEO_FPS * config.TIME_GAP)

                    bgr_converted = cv.cvtColor(incoming_frame, cv.COLOR_RGB2BGR)
                    pixels = np.asarray(bgr_converted)
                    pixels = pixels.astype('float32')

                    pixels = (pixels / 127.5) - 1
                    read_image = cv.resize(pixels,(240,240))

                    read_image = read_image.reshape((-1,read_image.shape[0],read_image.shape[1],read_image.shape[2]))

                    result = disaster_detection_model.predict(read_image)
                    prediction = result.argmax(axis=1)[0]
                    disaster_counter = disaster_counter + 1
                    output = Global.DISASTER_CLASSES[prediction]
                    if output == 'Fire':
                        Global.COLLECT_FIRE_GPS_COORDINATES = True
                        id = uuid.uuid4()
                        Global.FIRE_IMAGE_ID = id.hex
                        if disaster_counter%15 == 0:
                            cv.imwrite("./static/detected_fire_images/"+str(id.hex)+".jpg",incoming_frame)
                        cv.putText(incoming_frame, output + ' detected', (35, 50), cv.FONT_HERSHEY_SIMPLEX,
                                            1.25, (0, 255, 0), 5)

                        (flag,out_frame) = cv.imencode(".jpg",incoming_frame)
                        yield (b'--frame\r\n'
                                            b'Content-Type: image/jpeg\r\n\r\n' + bytearray(out_frame) + b'\r\n')
                    elif output == 'Flood':
                        Global.COLLECT_FLOOD_GPS_COORDINATES = True
                        id = uuid.uuid4()
                        Global.FLOOD_IMAGE_ID = id.hex
                        if disaster_counter%15 == 0:
                            cv.imwrite("./static/detected_flood_images/"+str(id.hex)+".jpg",incoming_frame)
                        cv.putText(incoming_frame, output + ' detected', (35, 50), cv.FONT_HERSHEY_SIMPLEX,
                                            1.25, (0, 255, 0), 5)
                        (flag,out_frame) = cv.imencode(".jpg",incoming_frame)
                        yield (b'--frame\r\n'
                                            b'Content-Type: image/jpeg\r\n\r\n' + bytearray(out_frame) + b'\r\n')

                    elif output == 'Traffic Incident':
                        Global.COLLECT_INCIDENT_GPS_COORDINATES = True
                        id = uuid.uuid4()
                        Global.INCIDENT_ID = id.hex
                        if disaster_counter%15 == 0:
                            cv.imwrite("./static/detected_incident_images/"+str(id.hex)+".jpg",incoming_frame)
                        cv.putText(incoming_frame, output + ' detected', (35, 50), cv.FONT_HERSHEY_SIMPLEX,
                                            1.25, (0, 255, 0), 5)
                        (flag,out_frame) = cv.imencode(".jpg",incoming_frame)
                        yield (b'--frame\r\n'
                                            b'Content-Type: image/jpeg\r\n\r\n' + bytearray(out_frame) + b'\r\n')
                    elif output == 'collapsed_building':
                        Global.COLLECT_STRUCTURAL_DAMAGE_GPS_COORDINATES = True
                        id = uuid.uuid4()
                        Global.STRUCTURAL_DAMAGE_ID = id.hex
                        if disaster_counter%15 == 0:
                            cv.imwrite("./static/detected_structural_damage_images/"+str(id.hex)+".jpg",incoming_frame)
                        cv.putText(incoming_frame, output + ' detected', (35, 50), cv.FONT_HERSHEY_SIMPLEX,
                                            1.25, (0, 255, 0), 5)
                        (flag,out_frame) = cv.imencode(".jpg",incoming_frame)
                        yield (b'--frame\r\n'
                                            b'Content-Type: image/jpeg\r\n\r\n' + bytearray(out_frame) + b'\r\n')    
                else:
                #     frame_counter = frame_counter + 1

                # # frame_counter = frame_counter + 1
                #     if capture_people == frame_counter:
                #         capture_people = capture_people + (config.VIDEO_FPS * config.TIME_GAP)

                    (flag,out_frame) = cv.imencode(".jpg",incoming_frame)
                    yield (b'--frame\r\n'
                                            b'Content-Type: image/jpeg\r\n\r\n' + bytearray(out_frame) + b'\r\n')


    except Exception as e:
        log.log("[Streaming API] "+str(e),'error')


def drone2_gen():
    log.log("Video Streaming from Drone 2 started")
    drone_stream = requests.get(DRONES_HOSTNAME[int(1)]['HOSTNAME']+'/drone/api/send_stream',stream=True)
    if drone_stream.status_code != 200:
        log.log("[Streaming] Error while connecting to drone; Status code : "+str(drone_stream.status_code),"error")
        yield b"error"

    byte_frame = b''
    for chunk in drone_stream.iter_content(chunk_size=1024):

        byte_frame += chunk
        a = byte_frame.find(b'\xff\xd8')    
        b = byte_frame.find(b'\xff\xd9')

        if a != -1 and b != -1:
            frame_jpg = byte_frame[a:b+2]
            byte_frame = byte_frame[b+2:]
            incoming_frame = cv.imdecode(np.fromstring(frame_jpg, dtype=np.uint8),cv.IMREAD_COLOR)
            (flag,out_frame) = cv.imencode(".jpg",incoming_frame)
            yield (b'--frame\r\n'
                    b'Content-Type: image/jpeg\r\n\r\n' + bytearray(out_frame) + b'\r\n')




def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if 'user' in session:
            return f(*args, **kwargs)
        else:
            return redirect(url_for('login'))

    return wrap


@app.route('/',methods=['GET','POST'])
def login():
    # print("endpoint : ",request.method)
    if request.method == 'POST':
        cursor = conn.cursor()
        username = request.form['username']
        password = request.form['password']
        log.log("Username :"+str(username))
        sql = "SELECT password FROM Users WHERE username = %s"
        cursor.execute(sql,[username])
        data = cursor.fetchone()
        if data == None:
            return Response("{'body' : 'Invalid credentials'}",status=401,mimetype='application/json')
        
        actual_password = list(data)[0]
        if actual_password == password:
            session['user'] = request.form['username']
            log.log("User "+str(session['user'])+" Logged In")

            # return redirect(url_for('preflight_checks_ui'))
            json_data = {
                'redirect' : url_for('preflight_checks_ui')
            }
            response = app.response_class(response= json.dumps(json_data),status=200,mimetype='application/json')
            return response
        else:
            return Response("{'body' : 'Invalid credentials'}",status=401,mimetype='application/json')
    
    if request.method == 'GET':        
        return render_template('login.html')

@app.route('/dashboard')
@login_required
def homepage():
    return render_template("dashboard_updated.html")

@app.route("/drone1_video_stream",methods=["POST","GET"])

def drone1_video_stream():
    return Response(drone1_gen(),mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route("/drone2_video_stream",methods=["POST","GET"])

def drone2_video_stream():
    return Response(generate(),mimetype='multipart/x-mixed-replace; boundary=frame')

# @app.route("/video_stream",methods=["POST","GET"])

# def video_stream():
#     return Response(stream_with_context(gen()),mimetype='multipart/x-mixed-replace; boundary=frame')


#TO DO - Handle NodeODM exceptions
@app.route("/generate_3d_model",methods=["POST","GET"])

def generate_3d_model():
    log.log("Starting NodeODM Processing Node")
    images_to_process = glob.glob('./ODM_processing_images/*.jpg')
    n = Node(config.NodeODM_IP,config.NodeODM_PORT)
    task = n.create_task(images_to_process,{'dsm': True})
    log.log("Generating 3D Model")
    task.wait_for_completion()
    print("NodeODM Processing Completed")

    return Response("{'body': 'NodeODM processing complete' }",status=200,mimetype='application/json')


def generate():
    drone_stream = requests.get(DRONES_HOSTNAME[int(1)]['HOSTNAME']+'/drone/api/send_stream',stream=True)
    if drone_stream.status_code != 200:
            print("errror")
            yield b"error"
    byte_frame = b''
    for chunk in drone_stream.iter_content(chunk_size=1024):
        byte_frame += chunk
        a = byte_frame.find(b'\xff\xd8')    
        b = byte_frame.find(b'\xff\xd9')    

        if a != -1 and b != -1:
            frame_jpg = byte_frame[a:b+2]
            byte_frame = byte_frame[b+2:]
            incoming_frame = cv.imdecode(np.fromstring(frame_jpg, dtype=np.uint8),cv.IMREAD_COLOR)
            (flag,out_frame) = cv.imencode(".jpg",incoming_frame)
            yield (b'--frame\r\n'
                             b'Content-Type: image/jpeg\r\n\r\n' + bytearray(out_frame) + b'\r\n')



@app.route("/test",methods=["POST","GET"])
def test_stream():
    return Response(generate(),mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route("/preflight_checks",methods=['GET'])
@login_required
def preflight_checks_ui():

    return render_template("preflight_checks_updated.html")


@socketio.on('connect',namespace='/preflight_checks')
def preflight_checks_polling():
    log.log("Preflight UI connected ")
    log.log("Preflight Polling started")
    global thread
    thread = socketio.start_background_task(preflight_checks)


@socketio.on('disconnect',namespace='/preflight_checks')

def preflight_checks_disconnect():
    global thread
    # thread.join()
    Global.SEND_PREFLIGHT_DATA = False
    log.log("Preflight Checks ended")
    log.log('Preflight checks UI client disconnected')




@socketio.on('connect',namespace='/drone_parameters')

def test_connect():
    global thread
    log.log("Drone Parameter UI client connected")
    log.log("Drone parameters polling started")
    thread = socketio.start_background_task(send_drone_parameters)
       

         
@socketio.on('disconnect',namespace='/drone_parameters')

def test_disconnect():
    global thread
    # thread.join()
    log.log("Drone Parameter Polling ended for drone")
    log.log('Drone Parameter UI client disconnected')



@app.route("/detection_people_map",methods=['GET'])
@login_required
def detection_people_map():
    return render_template("mapbox-map.html")

@app.route("/fire_map",methods=['GET'])
@login_required
def render_fire_map():
    return render_template("fire_detection_map.html")


@app.route("/detected_flood_map",methods=['GET'])
@login_required
def render_flood_map():
    return render_template("flood_detection_map.html")


@app.route("/detected_incidents_map",methods=['GET'])
@login_required
def render_incidents_map():
    return render_template("incident_detection_map.html")


@app.route("/detected_structural_damage_map",methods=['GET'])
@login_required
def render_structural_damage_map():
    return render_template("structural_damage_detection_map.html")



@app.route("/render_3d_model",methods=['GET'])
def render_3d_model():
    return render_template("display_model_updated.html")


@app.route("/mission_planner",methods=['GET'])
@login_required
def input_area():
    return render_template("draw_polygon.html")



@app.route("/detected_people/",methods=['GET'])
@login_required
def detected_people():
    image_id = request.args.get('image_id')
    print("image_id :",image_id)
    # detected_folder = os.path.join('static','detected_people')
    # image_path = os.path.join(detected_folder,image_id+'.jpg')
    # image_path = "./detected_people/"+image_id+".jpg"
    image_path = "/static/detected_people/"+image_id+".jpg"
    data = [image_path]
    return render_template("display_detected_image.html",data = data)


@app.route("/detected_fire/",methods=['GET'])
@login_required
def detected_fire():
    image_id = request.args.get('image_id')
    print("image_id :",image_id)
    # detected_folder = os.path.join('static','detected_people')
    # image_path = os.path.join(detected_folder,image_id+'.jpg')
    # image_path = "./detected_people/"+image_id+".jpg"
    image_path = "/static/detected_fire_images/"+image_id+".jpg"
    data = [image_path]
    return render_template("display_detected_fire.html",data = data)


@app.route("/detected_flood/",methods=['GET'])
@login_required
def detected_flood():
    image_id = request.args.get('image_id')
    print("image_id :",image_id)
    # detected_folder = os.path.join('static','detected_people')
    # image_path = os.path.join(detected_folder,image_id+'.jpg')
    # image_path = "./detected_people/"+image_id+".jpg"
    image_path = "/static/detected_flood_images/"+image_id+".jpg"
    data = [image_path]
    return render_template("display_detected_flood.html",data = data)


@app.route("/detected_incidents/",methods=['GET'])
@login_required
def detected_incidents():
    image_id = request.args.get('image_id')
    # detected_folder = os.path.join('static','detected_people')
    # image_path = os.path.join(detected_folder,image_id+'.jpg')
    # image_path = "./detected_people/"+image_id+".jpg"
    image_path = "/static/detected_incident_images/"+image_id+".jpg"
    data = [image_path]
    return render_template("display_detected_incidents.html",data = data)


@app.route("/detected_structural_damage/",methods=['GET'])
@login_required
def detected_structural_damage():
    image_id = request.args.get('image_id')
    print("image_id :",image_id)
    # detected_folder = os.path.join('static','detected_people')
    # image_path = os.path.join(detected_folder,image_id+'.jpg')
    # image_path = "./detected_people/"+image_id+".jpg"
    image_path = "/static/detected_structural_damage_images/"+image_id+".jpg"
    data = [image_path]
    return render_template("display_detected_structural_damage.html",data = data)



@app.route("/path_testing",methods=['GET'])

def test_path_planning():
    latitude = [
        20.013239575675676,
        20.01405613130692,
        20.012947227567377,
        20.012478461363163,
        20.013239575675676
    ]

    longitude = [
        73.82005082173437,
        73.82211075825781,
        73.82230924172491,
        73.82016883893102,
        73.82005082173437
    ]

    path_coordinates = path_planning(latitude,longitude)

    # 

    temp1 = []
    

    for a in path_coordinates:
        temp2 = []
        temp2.append(a[0].item())
        temp2.append(a[1].item())
        temp1.append(temp2)
        # print("type: ",type(a[0].item()))

    
    print("data : ",temp1)

    json_data = orjson.dumps(temp1)

    return Response(json_data,status=200,mimetype='application/json')
