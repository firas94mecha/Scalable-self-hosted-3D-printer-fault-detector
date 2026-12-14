# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import os
import time
import threading
import csv
from flask import request

import cv2
import numpy as np
from waitress import serve

from fault_detector_nodes.receiver import HTTPReceiver
from fault_detector_nodes.vision import spaghetti_detector, PrinterMotionDetector

EXPERIMENT_NAME = 'printer_motion_dataset'
CAPTURE_DIR = EXPERIMENT_NAME


# Create detectors once.
sp_detector = spaghetti_detector()
motion_detector = PrinterMotionDetector()

class HTTPReceiverExperiment(HTTPReceiver):
    EXP_DATA_ENDPOINT = "/api/v1/exp_data"
    EXP_REQUEST_HEADERS = (
        'X-Frame-IDs',
        'X-Experiment-Frame-Times', # array of frames acquiring time for the whole experinment
        'X-Experiment-Post-Times', # array of post requests time for the whole experinment
    )

    def __init__(self):
        super().__init__(self.on_receive_callback)
        self.frames = []
        self.result_data = []
        self.frame_IDs = None
        self.frame_acquiring_time = None
        self.frame_post_time = None
        self.experiment_ready = False

        @self.app.post(self.EXP_DATA_ENDPOINT)  # The decorator means: When the server receives POST /api/v1/frames, call receive_frame().
        def receive_experiment_data():
            missing_headers = [name for name in self.EXP_REQUEST_HEADERS if request.headers.get(name) is None]
            if missing_headers:
                return {
                    "status": "error",
                    "error": "missing_required_headers",
                    "missing": missing_headers,
                }, 400
            frame_IDs_text =  request.headers.get("X-Frame-IDs")
            frame_acquiring_time_text = request.headers.get("X-Experiment-Frame-Times")
            frame_post_time_text = request.headers.get("X-Experiment-Post-Times")
            try:
                self.frame_IDs = np.array([int(i) for i in frame_IDs_text.split()])
                self.frame_acquiring_time = np.array([int(i) for i in frame_acquiring_time_text.split()])
                self.frame_post_time = np.array([int(i) for i in frame_post_time_text.split()])
            except ValueError:
                return {
                    "status": "error",
                    "error": "invalid_numeric_header",
                }, 400

            self.experiment_ready = True

            return {
                "status": "accepted"
            }, 200

    def run_exp(self):
        for frame_index, frame_body in enumerate(self.frames):
            # ---------------------------------------------------------
            # 1. JPEG decode
            # ---------------------------------------------------------
    
            start_time = time.perf_counter()
    
            jpeg_array = np.frombuffer(frame_body, dtype=np.uint8)
    
            image = cv2.imdecode(jpeg_array, cv2.IMREAD_COLOR)
    
            jpeg_decode_time = time.perf_counter() - start_time
    
            if image is None:
                print(f"ERROR: Failed to decode frame {self.frame_IDs[frame_index]}")
                return
    
            print(
                f"JPEG decode: "
                f"{jpeg_decode_time * 1000:.2f} ms"
            )
    
            # ---------------------------------------------------------
            # 2. Save received image
            # ---------------------------------------------------------
    
            output_path = os.path.join(CAPTURE_DIR, f"{self.frame_IDs[frame_index]}.jpg")
    
            cv2.imwrite(output_path, image)
            # ---------------------------------------------------------
            # 3. Spaghetti detection
            # ---------------------------------------------------------

            start_time = time.perf_counter()

            sp_detector.predict(frame_body)
        
            spaghetti_detection_time = (time.perf_counter() - start_time)
        
            spaghetti_confidence = (sp_detector.result["spaghetti_confidence"])
        
            print(
                f"Spaghetti detection: "
                f"{spaghetti_detection_time * 1000:.2f} ms"
            )
        
            print(
                f"Spaghetti confidence: "
                f"{spaghetti_confidence}"
            )
        
            # ---------------------------------------------------------
            # 4. Convert image to grayscale
            # ---------------------------------------------------------
            start_time = time.perf_counter()
        
            if image.ndim == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
        
            grayscale_time = time.perf_counter() - start_time
            # ---------------------------------------------------------
            # 5. ArUco detection
            # ---------------------------------------------------------
            start_time = time.perf_counter()

            corners, ids = motion_detector._detect_aruco(gray)
        
            detected, info = motion_detector._marker_info(corners, ids)
        
            aruco_detection_time = (time.perf_counter() - start_time)
            print(
                f"Grayscale conversion: "
                f"{grayscale_time * 1000:.2f} ms"
            )
        
            print(
                f"ArUco detection: "
                f"{aruco_detection_time * 1000:.2f} ms"
            )
        
            print(
                f"ArUco detected: "
                f"{detected}"
            )
        
            if detected:
                print(
                    f"ArUco center: "
                    f"{info['center_px']}"
                )
        
            # ---------------------------------------------------------
            # 6. Summary
            # ---------------------------------------------------------
            
        
            print("\nFrame summary:")
            print(f"  frame_id:              {self.frame_IDs[frame_index]}")
            print(f"  jpeg_size:             {len(frame_body)} bytes")
            print(
                f"  jpeg_decode:           "
                f"{jpeg_decode_time * 1000:.2f} ms"
            )
            print(
                f"  spaghetti_detection:   "
                f"{spaghetti_detection_time * 1000:.2f} ms"
            )
            print(
                f"  spaghetti_confidence:  "
                f"{spaghetti_confidence}"
            )
            print(
                f"  aruco_detection:       "
                f"{aruco_detection_time * 1000:.2f} ms"
            )
            print(f"  aruco_detected:        {detected}")
        
            frame_result = {
                'frame_id': self.frame_IDs[frame_index],
                'frame_acquiring_time_ms': self.frame_acquiring_time[frame_index] / 1000,
                'frame_post_time_ms': self.frame_post_time[frame_index] / 1000,
                'jpeg_size_kb': len(frame_body) / 1024,
                'jpeg_decode_time_ms': jpeg_decode_time * 1000,
                'spaghetti_detection_time_ms': spaghetti_detection_time * 1000,
                'spaghetti_confidence': spaghetti_confidence.item(),
                'aruco_detection_time_ms': aruco_detection_time * 1000,
                'aruco_detected': detected,
            }

            self.result_data.append(frame_result)
            
        csv_path = f"{EXPERIMENT_NAME}.csv"

        with open(csv_path, "w", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "frame_id",
                    "frame_acquiring_time_ms",
                    "frame_post_time_ms",
                    "jpeg_size_kb",
                    "jpeg_decode_time_ms",
                    "spaghetti_detection_time_ms",
                    "spaghetti_confidence",
                    "aruco_detection_time_ms",
                    "aruco_detected",
                ],
            )

            writer.writeheader()

            for frame_result in self.result_data:
                writer.writerow({**frame_result})

                


    def on_receive_callback(self, received_frame):
        """
        Process one frame received by HTTPReceiver.
        """

        frame_id = received_frame.frame_id
        frame_body = bytes(received_frame.image_bytes)

        print(f"\nReceived frame {frame_id}")
        print(f"JPEG size: {len(frame_body)} bytes")

        self.frames.append(frame_body)
        

if __name__ == "__main__":

    os.makedirs(CAPTURE_DIR, exist_ok=True)

    http_receiver = HTTPReceiverExperiment()

    server_thread = threading.Thread(
        target=serve,
        args=(http_receiver.app,),
        kwargs={
            "host": "0.0.0.0",
            "port": 8080,
        },
        daemon=True,
    )

    server_thread.start()

    print("HTTP receiver started.")
    print("Listening on 0.0.0.0:8080")

    # Keep the experiment process alive.
    try:
        while True:
            if http_receiver.experiment_ready:
                http_receiver.run_exp()
                print(".......................... experiment results are ready!.............................")
                break


    except KeyboardInterrupt:
        print("\nExperiment stopped.")