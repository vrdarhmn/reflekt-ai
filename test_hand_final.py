import cv2
import subprocess
import numpy as np
import mediapipe as mp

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

mp_hands = mp.solutions.hands

hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.6,
    model_complexity=0
)

mp_draw = mp.solutions.drawing_utils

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

            # Rotate upside-down camera
            frame = cv2.rotate(frame, cv2.ROTATE_180)

            # Mirror effect
            frame = cv2.flip(frame, 1)

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            results = hands.process(rgb)

            if results.multi_hand_landmarks:

                for hand_landmarks in results.multi_hand_landmarks:

                    mp_draw.draw_landmarks(
                        frame,
                        hand_landmarks,
                        mp_hands.HAND_CONNECTIONS
                    )

            cv2.imshow("MediaPipe Hand Tracking", frame)

    if cv2.waitKey(1) == 27:
        break

process.terminate()
cv2.destroyAllWindows()