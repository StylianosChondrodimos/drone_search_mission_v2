from ultralytics import YOLO
import cv2
from unreal_camera import get_frame, close
import hud


# Έξω από τις συναρτήσεις: φορτώνονται μία φορά,
# και το βίντεο συνεχίζει από εκεί που έμεινε σε κάθε κλήση.
model = YOLO('other/yolo26s.pt')
hud.start()  # ανοίγει το παράθυρο "camera" με το HUD, σε δικό του thread

target = None  # το ID του ανθρώπου που ακολουθεί το drone (το παίρνει από τον πρώτο που βλέπει)
seen = 0       # σε πόσα συνεχόμενα καρέ βλέπει άνθρωπο
target_x = 0.0  # πού είναι ο στόχος στην εικόνα: -1 αριστερά ... 0 κέντρο ... +1 δεξιά
target_y = 0.0  # -1 πάνω (μακριά) ... 0 κέντρο ... +1 κάτω (κοντά)
target_u = 0    # pixel (οριζόντια) στο κέντρο των ποδιών του στόχου
target_v = 0    # pixel (κάθετα) στα πόδια του στόχου


# Κοιτάει ένα καρέ. Επιστρέφει 'right', 'left', 'None' (δεν βλέπει τον στόχο) ή 'end' (κανένα καρέ)
def target_side():
    global target, target_x, target_y
    ok, frame = get_frame()
    if not ok:
        return 'end'
    # conf 0.3 (όχι 0.5): εδώ ξέρουμε ήδη ότι υπάρχει άνθρωπος, και από κοντά/από πάνω η βεβαιότητα πέφτει
    results = model.track(frame, persist=True, classes=[0], verbose=False, tracker='bytetrack.yaml', imgsz=1280, conf=0.3)
    hud.set_detections(results[0], target)  # τα πλαίσια στο HUD
    for box in results[0].boxes:
        if box.id is not None:           # έχει πάρει αριθμό;
            if int(box.id) == target:    # είναι ο στόχος;
                hud.status = 'TARGET LOCKED'
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                target_x = ((x1 + x2) / 2 - frame.shape[1] / 2) / (frame.shape[1] / 2)
                target_y = ((y1 + y2) / 2 - frame.shape[0] / 2) / (frame.shape[0] / 2)
                if (x1 + x2) // 2 > frame.shape[1] // 2:
                    return 'right'
                else:
                    return 'left'
    # Ο στόχος δεν βρέθηκε με τον ίδιο αριθμό. Αν το drone κουνηθεί απότομα (π.χ. φρενάρισμα),
    # ο tracker του δίνει καινούργιο αριθμό. Ξανακλειδώνει στον άνθρωπο που είναι
    # πιο κοντά στο σημείο της εικόνας όπου ήταν ο στόχος (για να μείνει στον ίδιο).
    best = None
    for box in results[0].boxes:
        if box.id is not None:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            bx = ((x1 + x2) / 2 - frame.shape[1] / 2) / (frame.shape[1] / 2)
            by = ((y1 + y2) / 2 - frame.shape[0] / 2) / (frame.shape[0] / 2)
            distance = (bx - target_x) ** 2 + (by - target_y) ** 2
            if best is None or distance < best[0]:
                best = (distance, int(box.id), bx, by)
    if best is not None:
        target, target_x, target_y = best[1], best[2], best[3]
        hud.status = 'TARGET LOCKED'
        if target_x > 0:
            return 'right'
        else:
            return 'left'
    hud.status = 'TARGET LOST'
    return 'None'


# True αν βλέπει άνθρωπο σε αυτό το καρέ
def see_person():
    global target, seen, target_u, target_v
    ok,frame=get_frame()
    if not ok:
        return False
    results=model.track(frame,persist=True,classes=[0],verbose=False,tracker='bytetrack.yaml',imgsz=1280,conf=0.5)  # imgsz: όλη η ανάλυση, conf: μόνο σίγουροι άνθρωποι
    hud.status = 'SEARCHING'
    hud.set_detections(results[0], target)  # τα πλαίσια στο HUD
    if len(results[0].boxes)>0:
        seen += 1
        # ο πιο σίγουρος άνθρωπος σε αυτό το καρέ
        best = max(results[0].boxes, key=lambda box: float(box.conf))
        if seen >= 2 and float(best.conf) >= 0.5:  # 2 συνεχόμενα καρέ και πάνω από 50% σίγουρος
            x1, y1, x2, y2 = best.xyxy[0].tolist()
            target_u, target_v = (x1 + x2) / 2, y2          # τα πόδια του (εκεί που ακουμπάει στο έδαφος)
            target = int(best.id) if best.id is not None else None
            hud.status = 'TARGET LOCKED'
            hud.set_detections(results[0], target)        # κόκκινο πλαίσιο στον στόχο
            return True
        return False
    else:
        seen = 0
        return False


# Μετά το κλείδωμα: τρέχει το YOLO μόνο για να δείχνει τα πλαίσια και τη σιγουριά στο HUD.
# Δεν αλλάζει την πτήση. Αν ο tracker δώσει νέο αριθμό στον στόχο, κόκκινο γίνεται
# αυτός που είναι πιο κοντά στο κέντρο της εικόνας (εκεί που κοιτάει το drone).
def watch():
    global target
    ok, frame = get_frame()
    if not ok:
        return
    results = model.track(frame, persist=True, classes=[0], verbose=False, tracker='bytetrack.yaml', imgsz=1280, conf=0.3)
    boxes = [box for box in results[0].boxes if box.id is not None]
    if boxes and target not in [int(box.id) for box in boxes]:
        h, w = frame.shape[:2]
        def from_center(box):
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            return ((x1 + x2) / 2 - w / 2) ** 2 + ((y1 + y2) / 2 - h / 2) ** 2
        target = int(min(boxes, key=from_center).id)
    hud.status = 'TARGET LOCKED'
    hud.set_detections(results[0], target)


# Δείχνει την εικόνα της κάμερας χωρίς ανίχνευση (πριν ξεκινήσει η αναζήτηση)
# (την εικόνα τη δείχνει πλέον το HUD συνέχεια, εδώ αλλάζει μόνο η κατάσταση)
def show_camera():
    hud.status = 'TRANSIT'


# Κλείνει το βίντεο και το παράθυρο της κάμερας
def close_camera():
    hud.stop()
    close()
