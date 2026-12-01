from gevent import monkey
from server import app as application
monkey.patch_all()
from initialize import *



if __name__ == '__main__':
    socketio.run(app,host='0.0.0.0',port=config.FLASK_PORT,use_reloader=False)
    # socketio.run(app)
