from ultralytics import YOLO
from pathlib import Path

class spaghetti_detector:
    def __init__(self, path_to_image_directory: str):
        self.path_to_image_directory = path_to_image_directory
        self.model = YOLO(Path(__file__).parent / 'best.pt')
        self.JPEG_START = b"\xFF\xD8"
        self.JPEG_END = b"\xFF\xD9"
        self.jpeg_viable = False
        self.confidence = 0.8
        self.result = {
            "device_id": None,
            "boot_id": None,
            "frame_id": None,
            "spaghetti_detected": None,
            "spaghetti_confidence": None
        }

    def check_jpg(self, path_to_image: str):
        with open(path_to_image, "rb") as image_:
            image_bytes = image_.read()

        if not (image_bytes.startswith(self.JPEG_START) or image_bytes.endswith(self.JPEG_END)):
            print("The image file is not JPG format!")
            self.jpeg_viable = True
        else:
            print("The image file is JPG format!")
            self.jpeg_viable = False

    def predict(self, image: str, device_id, boot_id, frame_id):
        path_to_image = self.path_to_image_directory / image
        self.check_jpg(path_to_image)
        results = self.model.predict(path_to_image)
        spaghetti_confidence = results[0].probs.data[1]
        self.result['device_id'] = device_id
        self.result['boot_id'] = boot_id
        self.result['frame_id'] = frame_id
        self.result['spaghetti_confidence'] = spaghetti_confidence
        if spaghetti_confidence < self.confidence:
            self.result['spaghetti_detected'] = False
            print("No spaghetti detected")
        else:
            self.result['spaghetti_detected'] = True
            print("Spaghetti detected!")


if __name__ == "__main__":
    CAPTURE_DIRECTORY = Path(__file__).parent / "captures"
    detector = spaghetti_detector(CAPTURE_DIRECTORY)
    detector.predict(r'\vision_module\test.jpg')
    print(detector.result)
