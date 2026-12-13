import cv2
from camera_utils import get_camera, get_frame

# start camera
picam2 = get_camera()

print("Press SPACE to capture image")
print("Press Q to quit")

count = 0

while True:
    frame = get_frame(picam2)

    if frame is None:
        continue

    cv2.imshow("Capture Face", frame)

    key = cv2.waitKey(1) & 0xFF

    # SPACE = capture
    if key == 32:
        filename = f"capture_{count}.jpg"

        cv2.imwrite(filename, frame)

        print(f"Saved: {filename}")

        count += 1

    # Q = quit
    elif key == ord('q'):
        break

cv2.destroyAllWindows()