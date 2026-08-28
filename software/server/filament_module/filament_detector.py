import os
try:
    import cv2  # type: ignore
except Exception:  # noqa: BLE001
    cv2 = None

try:
    import numpy as np  # type: ignore
except Exception:  # noqa: BLE001
    np = None


class filament_detector:
    def __init__(self, path_to_image_directory : str):

        # self.client_id = client_id

        self.is_runout_sensor_connected = True
        self.is_motion_sensor_connected = True
        self.is_tangle_sensor_connected = True

        self.detect_runout_flag = True
        self.detect_motion_flag = True
        self.detect_tangle_flag = True

        self.allowed_runout_states = ["unknown", "present", "absent"]
        self.allowed_motion_states = ["unknown", "moving", "stall"]
        self.allowed_tangle_states = ["unknown", "normal", "tangle"]

        self.filament_status = {
            "runout": "unknown",
            "motion": "unknown",
            "tangle": "unknown",
        }

        self.runout_detected = False
        self.stall_detected = False
        self.tangle_detected = False
        self.printer_is_printing = False
        self.min_motion_distance = 3

        self.pixel_difference_threshold = 12 # How much must one pixel change before I consider it changed?
        self.changed_fraction_threshold = 0.1 # What fraction of the image must change before I call it motion?

        self.images_path = path_to_image_directory  # r"/home/test-user/Fault-Detector/software/server/receiver/captures"

    def get_filament_status(self, runout_state, motion_state, tangle_state, frame_id):

        if self.is_runout_sensor_connected and self.detect_runout_flag:
            if runout_state in self.allowed_runout_states:
                self.filament_status["runout"] = runout_state
                if runout_state == "absent":
                    self.runout_detected = True
                    self.sound_filament_alarm()
                else:
                    print(runout_state)
            else:
                print("this runout state is unsupported!")

        if self.is_motion_sensor_connected and self.detect_motion_flag:
            if motion_state in self.allowed_motion_states:
                self.filament_status["motion"] = motion_state
                if motion_state == "stall":
                    self.stall_detected = True
                    self.printer_is_printing = self.check_head_motion()
                    if self.printer_is_printing:
                        self.sound_filament_alarm()
                    else:
                        print("the filament is not moving but and the printer is not printing, there is no problem!")
                else:
                    print(motion_state)

            else:
                print("this motion state is unsupported!")

        if self.is_tangle_sensor_connected and self.detect_tangle_flag:
            if tangle_state in self.allowed_tangle_states:
                self.filament_status["tangle"] = tangle_state
                if tangle_state == "tangle":
                    self.tangle_detected = True
                    self.sound_filament_alarm()
                else:
                    print(tangle_state)
            else:
                print("this tangle state is unsupported!")

    def _get_aruco_dict(self):
        if cv2 is None:
            return None
        aruco = getattr(cv2, "aruco", None)
        if aruco is None:
            return None
        # name = (cfg.get("aruco_dictionary") or "DICT_5X5_100").strip()
        # dict_id = getattr(aruco, name, None)
        dict_id = getattr(aruco, "DICT_5X5_100", None)
        #if dict_id is None:
        #    dict_id = getattr(aruco, "DICT_5X5_100", None)
        if dict_id is None:
            return None
        try:
            return aruco.getPredefinedDictionary(dict_id)
        except Exception:  # noqa: BLE001
            return None

    def _detect_aruco(self, gray, dictionary):
        """
        Returns (corners, ids) where ids is a python list[int].
        """
        if cv2 is None:
            return [], []
        aruco = getattr(cv2, "aruco", None)
        if aruco is None:
            return [], []

        try:
            params = aruco.DetectorParameters()
        except Exception:  # noqa: BLE001
            params = None

        # Newer API: ArucoDetector.
        detector = None
        try:
            if hasattr(aruco, "ArucoDetector") and dictionary is not None:
                detector = aruco.ArucoDetector(dictionary, params) if params is not None else aruco.ArucoDetector(
                    dictionary)
        except Exception:  # noqa: BLE001
            detector = None

        try:
            if detector is not None:
                corners, ids, _rejected = detector.detectMarkers(gray)
            else:
                corners, ids, _rejected = aruco.detectMarkers(gray, dictionary, parameters=params)
        except Exception:  # noqa: BLE001
            return [], []

        if ids is None:
            return corners or [], []
        try:
            id_list = [int(x) for x in ids.reshape(-1).tolist()]
        except Exception:  # noqa: BLE001
            id_list = []
        return corners or [], id_list

    def _marker_info(self, corners, ids):
        """
        Returns (detected:int, info_dict:dict).
        """
        if np is None:
            return 0, {"ids": ids or []}
        if not ids or not corners:
            return 0, {"ids": []}
        # Use the first detected marker for summary center.
        try:
            c0 = np.asarray(corners[0]).reshape(-1, 2).astype(float)
            cx = float(c0[:, 0].mean())
            cy = float(c0[:, 1].mean())
            # Approx area via polygon area (shoelace).
            x = c0[:, 0]
            y = c0[:, 1]
            area = float(0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))))
        except Exception:  # noqa: BLE001
            cx, cy, area = None, None, None

        info = {"ids": list(ids)}
        if cx is not None and cy is not None:
            info["center_px"] = [round(cx, 3), round(cy, 3)]
        if area is not None:
            info["area_px2"] = round(area, 3)
        return 1, info

    def _calculate_distance(self, a, b):
        return np.sqrt(np.square(a[0] - b[0]) + np.square(a[1] - b[1]))

    def check_head_motion(self):
        if cv2 is None or np is None:
            raise RuntimeError("Missing deps: opencv/numpy")

        dictionary = self._get_aruco_dict()
        if dictionary is None:
            raise RuntimeError("OpenCV ArUco not available (cv2.aruco missing or dictionary invalid).")

        aruco_center_list = []
        image_pixels_list = []
        for frame in os.listdir(self.images_path):
            input_path = os.path.join(self.images_path, frame)
            image_to_check = cv2.imread(input_path)
            try:
                gray = cv2.cvtColor(image_to_check, cv2.COLOR_BGR2GRAY) if image_to_check.ndim == 3 else image_to_check
            except Exception:  # noqa: BLE001
                gray = image_to_check

            corners, ids = self._detect_aruco(gray, dictionary)
            detected, info = self._marker_info(corners, ids)
            if detected:
                aruco_center_list.append(info["center_px"])
                # print("aruco center = ", info["center_px"])
            else:
                image_pixels_list.append(gray.astype(np.int16))

        for i in range(1, len(aruco_center_list)):
            distance = self._calculate_distance(aruco_center_list[0], aruco_center_list[i])
            # print("ArUco moved for:", distance)
            if distance >= self.min_motion_distance:
                return True

        for i in range(4, len(image_pixels_list)):
            diff = np.abs(image_pixels_list[3] - image_pixels_list[i]).astype(np.uint8)
            changed_pixels = diff > self.pixel_difference_threshold
            changed_fraction = float(changed_pixels.mean())
            if changed_fraction > self.changed_fraction_threshold:
                return True

        return False

    def sound_filament_alarm(self):
        if self.runout_detected:
            print("ATTENTION, the filament is about to run out, you have a short time to pause the printer")
        if self.stall_detected and self.printer_is_printing:
            print("ATTENTION, the filament is not moving, you have a short time to pause the printer")
        if self.tangle_detected:
            print("ATTENTION, the filament is tangeled, you have a short time to pause the printer")


if __name__ == "__main__":
    from pathlib import Path
    CAPTURE_DIRECTORY = Path(__file__).parent / "captures"
    fill1 = filament_detector("1", CAPTURE_DIRECTORY)
    # self.allowed_runout_states = ["unknown", "present", "absent"]
    # self.allowed_motion_states = ["unknown", "moving", "stall"]
    fill1.get_filament_status("unknown", "unknown", "unknown", "1")
