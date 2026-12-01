#For testing NodeODM Processing

import os
import cv2
import glob

from ODM.api import *

cap = cv2.VideoCapture('survey_footage.mp4')

frame_count = 0
counter = 0
frames_to_process = []

while(cap.isOpened()):
	
	ret, frame = cap.read()

	if ret == False:
		break

	frame_count = frame_count + 1

	if (frame_count % 5) == 0:
		counter = counter + 1
		if counter > 51:
			cv2.imwrite('./ODM_processing_images/i'+str(counter)+'.jpg',frame)
			frames_to_process.append('./ODM_processing_images/i'+str(counter)+'.jpg')




 

#print("frames to process : ",frames_to_process)			 

n = Node('localhost',3000)

task = n.create_task(frames_to_process,{'dsm': True})
task.wait_for_completion()
print("Complete")
os.listdir(task.download_assets("results"))
