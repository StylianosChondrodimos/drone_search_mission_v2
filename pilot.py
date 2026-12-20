# Σκαλιά 4 και 6: αποστολή αναζήτησης με έλεγχο καιρού, μπαταρίας, φράχτη και κάμερα
from pymavlink import mavutil
import time
from planner import points
from geopy.distance import geodesic
from checkweather import drone_weather_check
from camera import see_person, close_camera, show_camera
import camera  # για τα camera.target_u / camera.target_v (πού είναι ο στόχος στην εικόνα)
import math
import folium


# Στέλνει το drone σε σημείο GPS, σε ύψος height μέτρων
def go_to(lat, lon, height):
    drone.mav.set_position_target_global_int_send(
        0, drone.target_system, drone.target_component,
        mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT,
        0b110111111000,  # μάσκα: χρησιμοποίησε μόνο τη θέση
        int(lat * 1e7), int(lon * 1e7), height,
        0, 0, 0, 0, 0, 0, 0, 0)


# Κινεί το drone με ταχύτητα (m/s) σε σχέση με το πού κοιτάει.
# forward: μπροστά(+)/πίσω(-), right: δεξιά(+)/αριστερά(-), down: κάτω(+)/πάνω(-)
# Αν δεν ξανασταλεί σε λίγα δευτερόλεπτα, το drone σταματάει μόνο του.
def set_velocity(forward, right, down):
    drone.mav.set_position_target_local_ned_send(
        0, drone.target_system, drone.target_component,
        mavutil.mavlink.MAV_FRAME_BODY_OFFSET_NED,  # κατευθύνσεις σε σχέση με το drone
        0b010111000111,                             # μάσκα: ταχύτητα + yaw rate 0 (δεν γυρίζει)
        0, 0, 0,
        forward, right, down,
        0, 0, 0, 0, 0)


def get_battery():
    msg = drone.recv_match(type='SYS_STATUS', blocking=True)
    return msg.battery_remaining


# Πετάει προς το σημείο και ελέγχει φράχτη, μπαταρία και κάμερα σε κάθε γύρο.
# Επιστρέφει 'arrived', 'person' ή 'abort'.
def wait_arrival(point,camera_on):
    while True:
        msg = drone.recv_match(type='GLOBAL_POSITION_INT', blocking=True)
        here = (msg.lat / 1e7, msg.lon / 1e7)
        route.append(here)  # κρατάει τη θέση για τον χάρτη

        # πρώτα η ασφάλεια
        if geodesic(here, points[0]).meters > max_distance:
            print('Outside the fence, returning to home.')
            drone.set_mode('RTL')
            return 'abort'

        battery = get_battery()
        if battery < min_battery:
            print(f'Low battery ({battery}%), returning to home.')
            drone.set_mode('RTL')
            return 'abort'


        # εδώ τα features
        if camera_on==True and see_person():
            global person
            person = person_location(msg)  # πού είναι ο άνθρωπος στο έδαφος (από την εικόνα)
            print(f'Person found at {person}')
            return 'person'
        elif camera_on==False:
            show_camera()  # δείχνει την κάμερα, αλλά δεν ψάχνει ακόμα
        if geodesic(here, point).meters <= 2:
            return 'arrived'


# Από το pixel του ανθρώπου στην εικόνα βρίσκει πού είναι στο έδαφος (lat, lon).
# Η κάμερα: 1280x720, 60° οριζόντια, γυρισμένη 45° προς τα κάτω.
def person_location(msg):
    att = drone.recv_match(type='ATTITUDE', blocking=True, timeout=1)  # κλίση και κατεύθυνση του drone τώρα
    pitch = math.degrees(att.pitch) if att else 0
    heading = math.radians(msg.hdg / 100)
    height = msg.relative_alt / 1000

    f = 640 / math.tan(math.radians(30))           # "focal length" σε pixel
    tilt = math.radians(45 - pitch)                # πόσο κάτω κοιτάει η κάμερα αυτή τη στιγμή
    a = (camera.target_u - 640) / f                # πόσο δεξιά του κέντρου
    b = (camera.target_v - 360) / f                # πόσο κάτω από το κέντρο
    forward = math.cos(tilt) - b * math.sin(tilt)
    down = math.sin(tilt) + b * math.cos(tilt)
    t = height / down                              # πόσο μακριά "χτυπάει" η γραμμή το έδαφος
    ahead, right = t * forward, t * a              # μέτρα μπροστά / δεξιά από το drone

    north = ahead * math.cos(heading) - right * math.sin(heading)
    east = ahead * math.sin(heading) + right * math.cos(heading)
    lat = msg.lat / 1e7 + north / 111320
    lon = msg.lon / 1e7 + east / (111320 * math.cos(math.radians(msg.lat / 1e7)))
    return (lat, lon)


# Πάει ομαλά σε ύψος 5 μ., 5 μ. πριν από τον άνθρωπο (στην ίδια ευθεία), ώστε η κάμερα (45° κάτω)
# να τον έχει στο κέντρο. Την κίνηση την κάνει το ArduPilot (go_to), γι' αυτό είναι ομαλή.
# Κλειδώνει μία φορά: δεν ξαναψάχνει, δεν αλλάζει στόχο.
def lock_on_person():
    msg = drone.recv_match(type='GLOBAL_POSITION_INT', blocking=True)
    here = (msg.lat / 1e7, msg.lon / 1e7)
    north = (person[0] - here[0]) * 111320
    east = (person[1] - here[1]) * 111320 * math.cos(math.radians(here[0]))
    distance = math.hypot(north, east)
    stop = (person[0] - 5 * (north / distance) / 111320,
            person[1] - 5 * (east / distance) / (111320 * math.cos(math.radians(here[0]))))
    go_to(stop[0], stop[1], 5)
    print(f'Approaching the person ({distance:.0f} m away)...')

    while True:
        msg = drone.recv_match(type='GLOBAL_POSITION_INT', blocking=True)
        here = (msg.lat / 1e7, msg.lon / 1e7)
        camera.watch()  # πλαίσια και σιγουριά στο HUD όσο πλησιάζει
        if geodesic(here, stop).meters <= 1 and abs(msg.relative_alt / 1000 - 5) <= 0.5:
            break
    print('In position: 5 m high, watching the person. Press Ctrl+C to end.')
    while True:
        camera.watch()    # μένει εκεί, το HUD δείχνει τον στόχο με πλαίσιο και σιγουριά
        time.sleep(0.05)


def mission_map(person_location):
    drone_map = folium.Map(location=points[0], zoom_start=18)   # 1. φτιάχνει τον χάρτη
    for point in points:                                        # 2. ένα σημάδι για κάθε σημείο
        folium.Marker(point).add_to(drone_map)

    folium.PolyLine(points + [points[0]]).add_to(drone_map)     # 3. η διαδρομή που σχεδίασες (μπλε)
    if len(route) > 1:
        folium.PolyLine(route, color='green').add_to(drone_map) # 4. η διαδρομή που έκανε πραγματικά (πράσινη)
    if person_location is not None:                             # 5. ο άνθρωπος, μόνο αν βρέθηκε
        folium.Marker(person_location, popup='Person found',icon=folium.Icon(color='red')).add_to(drone_map)
    drone_map.save("other/mission_map.html")                    # 6. αποθήκευση, πάντα τελευταία


min_battery = 30    # %
max_distance = 600  # μέτρα από το home (φράχτης)
camera_on=False     # η κάμερα ανοίγει μετά το points[1], το χρησημοποιω στην wait_arrival    
route = []          # οι θέσεις που πέρασε το drone, για τον χάρτη
person = None       # πού βρέθηκε ο άνθρωπος (lat, lon)

drone = mavutil.mavlink_connection('tcp:127.0.0.1:5762')
drone.wait_heartbeat()
print('Connected to the drone.')
drone.set_mode('GUIDED')
print('Checking the weather...')
if not drone_weather_check():
    print('Cannot take off because of the weather.')
    exit()

drone.arducopter_arm()
drone.motors_armed_wait()
print('Drone is armed, taking off.')

# ζητάει από το drone να στέλνει θέση και μπαταρία 4 φορές το δευτερόλεπτο
drone.mav.request_data_stream_send(
    drone.target_system, drone.target_component,
    mavutil.mavlink.MAV_DATA_STREAM_POSITION, 4, 1)
drone.mav.request_data_stream_send(
    drone.target_system, drone.target_component,
    mavutil.mavlink.MAV_DATA_STREAM_EXTENDED_STATUS, 4, 1)

drone.mav.command_long_send(
    drone.target_system, drone.target_component,
    mavutil.mavlink.MAV_CMD_NAV_TAKEOFF,
    0, 0, 0, 0, 0, 0, 0, 30)
drone.mav.request_data_stream_send(     # και κλίση/κατεύθυνση (ATTITUDE), για να βρίσκει πού είναι ο άνθρωπος
    drone.target_system, drone.target_component,
    mavutil.mavlink.MAV_DATA_STREAM_EXTRA1, 4, 1)
time.sleep(20)  # χρόνος να φτάσει στα 30 μέτρα

answer = ''
for point in points + [points[0]]:
    print(f'Flying to {point}, battery: {get_battery()}%')
    go_to(point[0], point[1], 30)
    answer = wait_arrival(point,camera_on)
    if point==points[1]:
        camera_on=True
    if answer != 'arrived':  # 'person' ή 'abort': σταματάει η διαδρομή
        break

if answer == 'arrived':
    print('Route completed, no person found. Landing.')
    drone.set_mode('LAND')
    mission_map(None)
    print('Mission map saved to other/mission_map.html')
    close_camera()  # κλείνει τη σύνδεση με το Unreal, για να τερματίσει το πρόγραμμα
elif answer == 'abort':
    mission_map(None)
    print('Mission map saved to other/mission_map.html')
    close_camera()
elif answer == 'person':
    print('Start locking on the person.')
    mission_map(person)  # το κόκκινο σημάδι εκεί που είναι ο άνθρωπος
    print('Mission map saved to other/mission_map.html')
    lock_on_person()
   
