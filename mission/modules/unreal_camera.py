# Παίρνει εικόνα από την κάμερα του drone μέσα στο Unreal (Project AirSim)
# και τη δίνει με τον ίδιο τρόπο που έδινε το cv2.VideoCapture: ok, frame.
# Η σκηνή πρέπει να έχει ήδη φορτωθεί από το ardupilot_test.py.
import os
import time
from projectairsim import ProjectAirSimClient, Drone, World
from projectairsim.utils import unpack_image, load_scene_config_as_dict

# ο φάκελος με τις ρυθμίσεις της σκηνής (ίδιος με αυτόν που φόρτωσε το ardupilot_test.py)
SIM_CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'set', 'sim_config')

latest_frame = None  # το πιο πρόσφατο καρέ που ήρθε από την κάμερα


# Καλείται μόνη της κάθε φορά που έρχεται νέο καρέ από το Unreal
def on_image(_, image):
    global latest_frame
    if image is not None:
        latest_frame = unpack_image(image)


client = ProjectAirSimClient()
client.connect()
world = World(client)  # χωρίς όνομα σκηνής: ΔΕΝ ξαναφορτώνει τη σκηνή
world.sim_config, _ = load_scene_config_as_dict("scene_ardu_quadrotor.jsonc", SIM_CONFIG)  # μόνο για να ξέρει ποιες κάμερες υπάρχουν
client.get_topic_info()
drone = Drone(client, world, "Drone1")
client.subscribe(drone.sensors["DownCamera"]["scene_camera"], on_image)


# Ίδια χρήση με το capture.read(): επιστρέφει (True, καρέ) ή (False, None)
def get_frame():
    for _ in range(50):  # περιμένει μέχρι 5 δευτ. για το πρώτο καρέ
        if latest_frame is not None:
            return True, latest_frame.copy()
        time.sleep(0.1)
    return False, None


# Αντί για capture.release(): κλείνει τη σύνδεση με το Unreal
def close():
    client.disconnect()
