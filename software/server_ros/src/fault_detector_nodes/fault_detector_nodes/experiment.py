import time
import os 
import cv2
import numpy as np
from waitress import serve
import threading
from fault_detector_nodes.receiver import HTTPReceiver
from fault_detector_nodes.vision import spaghetti_detector, PrinterMotionDetector




def on_receive_callback(received_frame):
    img = cv2.imdecode(received_frame.image_bytes, cv2.IMREAD_COLOR)
    cv2.imwrite("{}.jpg".fromat(received_frame.frame_id), img)
    sp_detector = spaghetti_detector()
    motion_detector = PrinterMotionDetector()
    frame_body = bytes(received_frame.image_bytes)
    start_time = time.time()
    sp_detector.predict(frame_body)
    spaghetti_detection_time = time.time() - start_time 
    spaghetti_confidance = sp_detector.result["spaghetti_confidence"]
    
    jpeg_array =  np.frombuffer(received_frame.image_bytes, dtype=np.uint8)
    image_to_check = cv2.imdecode(jpeg_array, cv2.IMREAD_COLOR)
    try:
        gray = cv2.cvtColor(image_to_check, cv2.COLOR_BGR2GRAY) if image_to_check.ndim == 3 else image_to_check
    except Exception: 
        gray = image_to_check
    start_time = time.time()
    dictionary = motion_detector._get_aruco_dict()
    corners, ids = self._detect_aruco(gray, dictionary)
    detected, info = self._marker_info(corners, ids)
    aruco_detection_time = time.time() - start_time
    
    
    

    



if __name__ == __main__():
    os.mkdir("captures", exist_ok=True)
    http_receiver = HTTPReceiver(on_receive_callback)
    thread = threading.Thread(target=serve,
        args=(http_receiver_node.receiver.app,),
        kwargs={"host": "0.0.0.0", "port": 8080},
        daemon=True)
    thread.start()
    
