from ultralytics import YOLO

JPEG_START = b"\xFF\xD8"
JPEG_END = b"\xFF\xD9"

# load yolo model
model = YOLO('best.pt')

# prepare image for the the model
with open("test.jpg", "rb") as image_:
    image_bytes = image_.read()

if not (image_bytes.startswith(JPEG_START) or image_bytes.endswith(JPEG_END)):
    print("The image file is not JPG format!")
else: print("The image file is JPG format!")

# run inference
results = model.predict("test.jpg")
# report results
if results[0].probs.top1 == 0:
    print("No spaghetti detected")
else :
    print("Spaghetti detected!") 
