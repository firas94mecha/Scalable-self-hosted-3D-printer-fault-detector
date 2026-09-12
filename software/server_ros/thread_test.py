import threading
import time

def worker():
  while True:
    print("worker is running")
    time.sleep(2)

thread = threading.Thread(target=worker)
thread.start()

while True:
  print("Main is running")
  time.sleep(1)
