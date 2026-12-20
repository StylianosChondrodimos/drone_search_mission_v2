# HUD (Head-Up Display) για την αποστολή αναζήτησης και διάσωσης.
# Τρέχει σε δικό του thread, ~25 φορές το δευτ., ανεξάρτητα από την πτήση,
# γι' αυτό η εικόνα είναι ομαλή ακόμα κι όταν το pilot.py περιμένει μηνύματα ή το YOLO δουλεύει.
# Παίρνει:
#   - την εικόνα από το unreal_camera.py
#   - τα πλαίσια του YOLO από το camera.py (set_detections)
#   - τα δεδομένα πτήσης από δική του σύνδεση στο ArduPilot (θύρα 5763),
#     ώστε να μην "κλέβει" μηνύματα από τη σύνδεση του pilot.py (5762)
import math
import threading
import time
import cv2
from pymavlink import mavutil
import unreal_camera

WIDTH, HEIGHT = 800, 450          # μέγεθος παραθύρου
GREEN = (0, 255, 0)
YELLOW = (0, 255, 255)
RED = (0, 0, 255)
WHITE = (255, 255, 255)
CYAN = (255, 255, 0)
FONT = cv2.FONT_HERSHEY_SIMPLEX

status = 'TRANSIT'                # TRANSIT / SEARCHING / TARGET LOCKED / TARGET LOST (το αλλάζει το camera.py)
boxes = []                        # [(x1, y1, x2, y2, id), ...] σε pixel της εικόνας 1280x720
target = None                     # ID του στόχου (κόκκινο πλαίσιο)
boxes_time = 0                    # πότε ήρθαν τα πλαίσια
data = {}                         # δεδομένα πτήσης
running = True
start_time = time.time()


# Το camera.py στέλνει εδώ τα αποτελέσματα του YOLO
def set_detections(result, target_id):
    global boxes, target, boxes_time
    new_boxes = []
    for box in result.boxes:
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        box_id = int(box.id) if box.id is not None else None
        new_boxes.append((x1, y1, x2, y2, box_id, float(box.conf)))
    boxes = new_boxes
    target = target_id
    boxes_time = time.time()


# Διαβάζει ό,τι νέο μήνυμα έχει έρθει από το ArduPilot, χωρίς να περιμένει
def read_telemetry(link):
    while True:
        msg = link.recv_match(blocking=False)
        if msg is None:
            return
        kind = msg.get_type()
        if kind == 'VFR_HUD':
            data['alt'] = msg.alt
            data['speed'] = msg.groundspeed
            data['heading'] = msg.heading
        elif kind == 'ATTITUDE':
            data['roll'] = math.degrees(msg.roll)
            data['pitch'] = math.degrees(msg.pitch)
            data['yaw'] = math.degrees(msg.yaw)
        elif kind == 'GPS_RAW_INT':
            data['sats'] = msg.satellites_visible
        elif kind == 'GLOBAL_POSITION_INT':
            data['rel_alt'] = msg.relative_alt / 1000
            data['lat'] = msg.lat / 1e7
            data['lon'] = msg.lon / 1e7
        elif kind == 'SYS_STATUS':
            data['battery'] = msg.battery_remaining
        elif kind == 'HEARTBEAT':
            data['mode'] = link.flightmode


def text(img, s, x, y, color=GREEN, size=0.5, thick=1):
    cv2.putText(img, s, (x, y), FONT, size, color, thick, cv2.LINE_AA)


def draw_hud(img):
    h, w = img.shape[:2]
    cx, cy = w // 2, h // 2

    # πάνω μπάρα
    cv2.rectangle(img, (0, 0), (w, 28), (0, 0, 0), -1)
    t = int(time.time() - start_time)
    text(img, f'MISSION TIME: {t // 60:02d}:{t % 60:02d}', 8, 19, YELLOW, 0.5, 1)
    text(img, 'SEARCH & RESCUE', cx - 80, 19, CYAN, 0.55, 1)
    color = RED if status == 'TARGET LOST' else GREEN if status == 'TARGET LOCKED' else YELLOW
    text(img, status, w - 175, 19, color, 0.5, 1)

    # αριστερό πάνελ με τα δεδομένα πτήσης (ημιδιάφανο)
    panel = img.copy()
    cv2.rectangle(panel, (8, 38), (205, 225), (0, 0, 0), -1)
    cv2.addWeighted(panel, 0.45, img, 0.55, 0, img)
    text(img, 'FLIGHT DATA', 16, 58, YELLOW, 0.55, 1)
    lines = [
        f"MODE: {data.get('mode', '-')}",
        f"ALT: {data.get('rel_alt', 0):.1f} m",
        f"SPEED: {data.get('speed', 0):.1f} m/s",
        f"HDG: {data.get('heading', 0)}",
        f"PITCH: {data.get('pitch', 0):.1f}",
        f"ROLL: {data.get('roll', 0):.1f}",
        f"GPS: {data.get('sats', 0)} SAT",
        f"BATTERY: {data.get('battery', 0)}%",
    ]
    for i, s in enumerate(lines):
        text(img, s, 16, 80 + i * 18, GREEN, 0.45, 1)

    # σκόπευτρο στο κέντρο
    cv2.line(img, (cx - 25, cy), (cx - 8, cy), RED, 1)
    cv2.line(img, (cx + 8, cy), (cx + 25, cy), RED, 1)
    cv2.line(img, (cx, cy - 25), (cx, cy - 8), RED, 1)
    cv2.line(img, (cx, cy + 8), (cx, cy + 25), RED, 1)
    cv2.circle(img, (cx, cy), 3, YELLOW, -1)

    # πλαίσια του YOLO (μόνο αν είναι πρόσφατα, < 1 δευτ.)
    if time.time() - boxes_time < 1:
        scale = w / 1280
        for x1, y1, x2, y2, box_id, conf in boxes:
            p1 = (int(x1 * scale), int(y1 * scale))
            p2 = (int(x2 * scale), int(y2 * scale))
            is_target = box_id is not None and box_id == target
            c = RED if is_target else GREEN
            cv2.rectangle(img, p1, p2, c, 2)
            label = f'TARGET {conf:.2f}' if is_target else f'{conf:.2f}'  # πόσο σίγουρο είναι το YOLO
            text(img, label, p1[0], p1[1] - 5, c, 0.45, 1)

    # τεχνητός ορίζοντας (κάτω δεξιά): η γραμμή γέρνει με το roll και ανεβοκατεβαίνει με το pitch
    hx, hy, r = w - 60, h - 70, 45
    cv2.circle(img, (hx, hy), r, WHITE, 1)
    roll = math.radians(data.get('roll', 0))
    offset = int(data.get('pitch', 0) * 1.5)
    dx, dy = int(r * math.cos(roll)), int(r * math.sin(roll))
    cv2.line(img, (hx - dx, hy + dy + offset), (hx + dx, hy - dy + offset), CYAN, 2)
    cv2.line(img, (hx - 12, hy), (hx + 12, hy), YELLOW, 2)
    text(img, 'HORIZON', hx - 32, hy - r - 6, WHITE, 0.4, 1)

    # πυξίδα (κάτω αριστερά): δείχνει πού κοιτάει το drone
    px, py = 55, h - 70
    cv2.circle(img, (px, py), r, WHITE, 1)
    text(img, 'N', px - 5, py - r + 14, WHITE, 0.4, 1)
    hdg = math.radians(data.get('heading', 0))
    cv2.line(img, (px, py), (px + int((r - 8) * math.sin(hdg)), py - int((r - 8) * math.cos(hdg))), RED, 2)

    # κάτω μπάρα με τη θέση GPS
    cv2.rectangle(img, (0, h - 20), (w, h), (0, 0, 0), -1)
    text(img, f"LAT {data.get('lat', 0):.6f}  LON {data.get('lon', 0):.6f}", 110, h - 6, GREEN, 0.45, 1)


def loop():
    link = None
    try:
        link = mavutil.mavlink_connection('tcp:127.0.0.1:5763')
        link.wait_heartbeat(timeout=10)
        link.mav.request_data_stream_send(link.target_system, link.target_component,
                                          mavutil.mavlink.MAV_DATA_STREAM_ALL, 10, 1)
    except Exception:
        link = None  # χωρίς δεδομένα πτήσης, η εικόνα δείχνεται κανονικά

    cv2.namedWindow('camera', cv2.WINDOW_NORMAL)
    cv2.resizeWindow('camera', WIDTH, HEIGHT)
    while running:
        if link is not None:
            read_telemetry(link)
        frame = unreal_camera.latest_frame
        if frame is not None:
            img = cv2.resize(frame, (WIDTH, HEIGHT))
            draw_hud(img)
            cv2.imshow('camera', img)
        cv2.waitKey(40)  # ~25 καρέ το δευτ.
    cv2.destroyAllWindows()


def start():
    threading.Thread(target=loop, daemon=True).start()


def stop():
    global running
    running = False
    time.sleep(0.2)
