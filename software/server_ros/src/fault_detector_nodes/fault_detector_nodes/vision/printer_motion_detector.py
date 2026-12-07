# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

import numpy as np
import cv2

class PrinterMotionDetector():
    def __init__(self):
        self.images_buffer = []
        self.buffer_size = 10
        self.printer_is_moving = False
        # self.min_motion_distance = 3
        self.last_processed_frame = None
        self.JPEG_START = b"\xFF\xD8"
        self.JPEG_END = b"\xFF\xD9"

        self.pixel_difference_threshold = 15 # How much must one pixel change before I consider it changed?
        self.changed_pixels_threshold = 2000 # What fraction of the image must change before I call it motion?

        # self.aruco_dictionary = self._get_aruco_dict()
        # self.aruco_dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        # if self.aruco_dictionary is None:
        #     raise RuntimeError("OpenCV ArUco not available (cv2.aruco missing or dictionary invalid).")
        
           
    def update_buffer(self, frame_body):
        if self.check_jpg(frame_body):
            self.images_buffer.insert(0, frame_body)
            
            if len(self.images_buffer) > self.buffer_size:
                self.images_buffer.pop()
            
    def check_jpg(self, image: bytes):
        return image.startswith(self.JPEG_START) and image.endswith(self.JPEG_END)
            
    def check_printer_motion(self):
        if cv2 is None or np is None:
            raise RuntimeError("Missing deps: opencv/numpy")

        # aruco_center_list = []
        image_pixels_list = []
        for image_bytes in self.images_buffer:
            jpeg_array =  np.frombuffer(image_bytes, dtype=np.uint8)
            image_to_check = cv2.imdecode(jpeg_array, cv2.IMREAD_COLOR)
            try:
                gray = cv2.cvtColor(image_to_check, cv2.COLOR_BGR2GRAY) if image_to_check.ndim == 3 else image_to_check
            except Exception: 
                gray = image_to_check

            # corners, ids = self._detect_aruco(gray)
            # detected, info = self._marker_info(corners, ids)
            # if detected:
            #     aruco_center_list.append(info["center_px"])
            # else:
            image_pixels_list.append(gray.astype(np.int16))

        # for i in range(1, len(aruco_center_list)):
        #     distance = self._calculate_distance(aruco_center_list[0], aruco_center_list[i])
        #     # print("ArUco moved for:", distance)
        #     if distance >= self.min_motion_distance:
        #         return True
            
        for i in range(1, len(image_pixels_list)):
            diff = cv2.absdiff(image_pixels_list[0], image_pixels_list[i])
            changed_pixels = np.count_nonzero(diff > self.pixel_difference_threshold)
            # changed_fraction = float(changed_pixels.mean())
            if changed_pixels > self.changed_pixels_threshold:
                return True
            
        return False
        
    def reset_image_buffer(self):
        self.images_buffer = []

    # def _get_aruco_dict(self):
    #     if cv2 is None:
    #         return None
    #     aruco = getattr(cv2, "aruco", None)
    #     if aruco is None:
    #         return None
    #     # name = (cfg.get("aruco_dictionary") or "DICT_5X5_100").strip()
    #     # dict_id = getattr(aruco, name, None)
    #     dict_id = getattr(aruco, "DICT_5X5_100", None)
    #     #if dict_id is None:
    #     #    dict_id = getattr(aruco, "DICT_5X5_100", None)
    #     if dict_id is None:
    #         return None
    #     try:
    #         return aruco.getPredefinedDictionary(dict_id)
    #     except Exception:  # noqa: BLE001
    #         return None

    # def _detect_aruco(self, gray):
    #     """
    #     Returns (corners, ids) where ids is a python list[int].
    #     """
    #     if cv2 is None:
    #         return [], []
    #     aruco = getattr(cv2, "aruco", None)
    #     if aruco is None:
    #         return [], []

    #     try:
    #         params = aruco.DetectorParameters()
    #     except Exception:  # noqa: BLE001
    #         params = None

    #     # Newer API: ArucoDetector.
    #     detector = None
    #     try:
    #         if hasattr(aruco, "ArucoDetector") and self.aruco_dictionary is not None:
    #             detector = aruco.ArucoDetector(self.aruco_dictionary, params) if params is not None else aruco.ArucoDetector(
    #                 self.aruco_dictionary)
    #     except Exception:  # noqa: BLE001
    #         detector = None

    #     try:
    #         if detector is not None:
    #             corners, ids, _rejected = detector.detectMarkers(gray)
    #         else:
    #             corners, ids, _rejected = aruco.detectMarkers(gray, self.aruco_dictionary, parameters=params)
    #     except Exception:  # noqa: BLE001
    #         return [], []

    #     if ids is None:
    #         return corners or [], []
    #     try:
    #         id_list = [int(x) for x in ids.reshape(-1).tolist()]
    #     except Exception:  # noqa: BLE001
    #         id_list = []
    #     return corners or [], id_list

    # def _marker_info(self, corners, ids):
    #     """
    #     Returns (detected:int, info_dict:dict).
    #     """
    #     if np is None:
    #         return 0, {"ids": ids or []}
    #     if not ids or not corners:
    #         return 0, {"ids": []}
    #     # Use the first detected marker for summary center.
    #     try:
    #         c0 = np.asarray(corners[0]).reshape(-1, 2).astype(float)
    #         cx = float(c0[:, 0].mean())
    #         cy = float(c0[:, 1].mean())
    #         # Approx area via polygon area (shoelace).
    #         x = c0[:, 0]
    #         y = c0[:, 1]
    #         area = float(0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))))
    #     except Exception:  # noqa: BLE001
    #         cx, cy, area = None, None, None

    #     info = {"ids": list(ids)}
    #     if cx is not None and cy is not None:
    #         info["center_px"] = [round(cx, 3), round(cy, 3)]
    #     if area is not None:
    #         info["area_px2"] = round(area, 3)
    #     return 1, info

    # def _calculate_distance(self, a, b):
    #     return np.sqrt(np.square(a[0] - b[0]) + np.square(a[1] - b[1]))



