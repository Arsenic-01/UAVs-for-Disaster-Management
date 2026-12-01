from tensorflow.python.platform import gfile
# import tensorflow as tf
import tensorflow.compat.v1 as tf
tf.disable_v2_behavior()
# from tensorflow.contrib import tensorrt as trt
from tensorflow.python.compiler.tensorrt import trt_convert as trt

graph_filename ='./model/frozen_inference_graph.pb'

f = gfile.FastGFile(graph_filename, 'rb')

# define graph def object
frozen_graph_def = tf.GraphDef()

# store frozen graph from pb file
frozen_graph_def.ParseFromString(f.read())


# bbox_output_node = "concat"
class_output_node = "Postprocessor/convert_scores"
# output_node_name = "MobilenetV2/Predictions/Reshape_1"
# output_node_name = [bbox_output_node, class_output_node]
output_node_name = class_output_node
workspace_size = 1 << 30
precision = "FP32"
batch_size = 1

trt_graph = trt.create_inference_graph(
                frozen_graph_def,
                [output_node_name],
                max_batch_size=batch_size,
                max_workspace_size_bytes=workspace_size,
                precision_mode=precision)

# write modified graph def to disk
graph_filename_converted = 'mobilenet_ssd__frozen_tensorrt.pb'

with gfile.FastGFile(graph_filename_converted, 'wb') as s:
	s.write(trt_graph.SerializeToString())
