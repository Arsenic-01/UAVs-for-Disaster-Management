# from gevent import monkey
# monkey.patch_all()
from initialize import *
from api.api import *
from routes import *




if __name__ == "__main__":
    app.run(host='0.0.0.0',debug=True,port=5000, threaded=True, ssl_context=('cert.pem', 'key.pem'))
    
    # socketio.run(app,host='0.0.0.0',port=config.FLASK_PORT,use_reloader=False,certfile='cert.pem',keyfile='key.pem')
    # socketio.run(app,host='0.0.0.0',port=config.FLASK_PORT,use_reloader=False)
