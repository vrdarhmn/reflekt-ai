import cv2
import subprocess
import numpy as np

WIDTH = 640
HEIGHT = 480

command = [
    "rpicam-vid",
    "-t", "0",
    "--nopreview",
    "--inline",
    "--width", str(WIDTH),
    "--height", str(HEIGHT),
    "--codec", "mjpeg",
    "-o", "-"
]

print("Starting camera process...")

process = subprocess.Popen(
    command,
    stdout=subprocess.PIPE,
    bufsize=10**8
)

buffer = b""

while True:
    buffer += process.stdout.read(4096)

    start = buffer.find(b'\xff\xd8')
    end = buffer.find(b'\xff\xd9')

    if start != -1 and end != -1:
        jpg = buffer[start:end + 2]
        buffer = buffer[end + 2:]

        frame = cv2.imdecode(
            np.frombuffer(jpg, dtype=np.uint8),
            cv2.IMREAD_COLOR
        )

        if frame is not None:
            cv2.imshow("Pi Camera Stream", frame)

    if cv2.waitKey(1) == 27:
        break

process.terminate()
cv2.destroyAllWindows()