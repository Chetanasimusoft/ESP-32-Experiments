# -- coding: utf-8 --
import sys
sys.path.append('/home/SimuSoft/robodk/robodk-api/Python')  # RoboDK API path

from robolink import *     # RoboDK API
from robodk import *       # RoboDK utilities
import cv2
import time

# ============== RoboDK Setup =================
ROBOTDK_IP = '192.168.0.216'  # Your RoboDK IP
ROBOTDK_PORT = 30001

RDK = Robolink(robodk_ip=ROBOTDK_IP, port=ROBOTDK_PORT)
robot = RDK.Item('', ITEM_TYPE_ROBOT)

if not robot.Valid():
    print("[ERROR] No robot found in RoboDK station.")
    exit()

print(f"[SUCCESS] Connected to robot: {robot.Name()}")

def suction_on():
    RDK.setRunMode(RUNMODE_RUN_ROBOT)
    robot.setDO(16, 1)
    print("[SUCTION] Vacuum ON")

def suction_off():
    RDK.setRunMode(RUNMODE_RUN_ROBOT)
    robot.setDO(16, 0)
    print("[SUCTION] Vacuum OFF")

# ================== OpenCV Setup ==================
cap = cv2.VideoCapture(0)

def detect_color(frame):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Red
    red_lower1 = (0, 100, 100)
    red_upper1 = (10, 255, 255)
    red_lower2 = (160, 100, 100)
    red_upper2 = (180, 255, 255)
    red_mask = cv2.inRange(hsv, red_lower1, red_upper1) | cv2.inRange(hsv, red_lower2, red_upper2)

    # Blue
    blue_lower = (100, 150, 0)
    blue_upper = (140, 255, 255)
    blue_mask = cv2.inRange(hsv, blue_lower, blue_upper)

    # Green
    green_lower = (40, 50, 50)
    green_upper = (80, 255, 255)
    green_mask = cv2.inRange(hsv, green_lower, green_upper)

    if cv2.countNonZero(red_mask) > 1000:
        return "Red"
    elif cv2.countNonZero(blue_mask) > 1000:
        return "Blue"
    elif cv2.countNonZero(green_mask) > 1000:
        return "Green"
    else:
        return "Unknown"

# ================== Sorting Action ==================

def sort_by_color(color):
    pick = RDK.Item("PickTarget", ITEM_TYPE_TARGET)
    red = RDK.Item("RedTarget", ITEM_TYPE_TARGET)
    blue = RDK.Item("BlueTarget", ITEM_TYPE_TARGET)
    green = RDK.Item("GreenTarget", ITEM_TYPE_TARGET)
    picksafe = RDK.Item("PickSafe", ITEM_TYPE_TARGET)

    if not pick.Valid() or not red.Valid() or not blue.Valid() or not green.Valid() or not picksafe.Valid():
        print("[ERROR] One or more targets not found.")
        return

    if color not in ["Red", "Blue", "Green"]:
        print(f"[INFO] Unknown or no object detected. Robot will wait.")
        return

    print(f"[ACTION] Sorting {color} object...")

    target_map = {
        "Red": red,
        "Blue": blue,
        "Green": green
    }

    place_target = target_map[color]

    # Pick operation
    robot.MoveJ(picksafe)
    robot.MoveJ(pick)
    suction_on()
    time.sleep(1)

    # Place operation
    robot.MoveJ(place_target)
    suction_off()
    time.sleep(1)

    # Return to PickSafe
    robot.MoveJ(picksafe)

# ================== Main Loop ==================

print("[START] AI Color Sorting Robot System")
try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Camera not available.")
            break

        color = detect_color(frame)
        cv2.putText(frame, f"Detected: {color}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 2)
        cv2.imshow("Color Detection", frame)

        if color in ["Red", "Blue", "Green"]:
            sort_by_color(color)
            time.sleep(2)
        else:
            print("[WAIT] No valid color detected. Robot is idle.")

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("[STOP] Interrupted by user.")

finally:
    cap.release()
    cv2.destroyAllWindows()
    print("[EXIT] Shutdown complete.")
