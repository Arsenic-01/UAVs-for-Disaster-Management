import tensorflow as tf
saved_model_dir = "./"
#converter = tf.lite.TFLiteConverter.from_saved_model(saved_model_dir)
saved_model_obj = tf.saved_model.load(export_dir=saved_model_dir)
concrete_func = saved_model_obj.signatures['serving_default']
converter = tf.lite.TFLiteConverter.from_concrete_functions([concrete_func])
tflite_model = converter.convert()
open("converted_model.tflite", "wb").write(tflite_model)
