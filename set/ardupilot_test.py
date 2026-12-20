"""
Φορτώνει τη σκηνή όπου το drone το οδηγεί το ArduPilot (ArduCopter.exe)
και βάζει ανθρώπους πάνω στη διαδρομή του pilot.py.
Μετά αποσυνδέεται, για να μπορεί το pilot.py να συνδεθεί στην κάμερα
(το Project AirSim δέχεται μόνο έναν client κάθε φορά για τις κάμερες).
Η σκηνή συνεχίζει να τρέχει στο Unreal και μετά την αποσύνδεση.
"""

import math

from projectairsim import ProjectAirSimClient, Drone, World
from projectairsim.utils import projectairsim_log, rpy_to_quaternion
from projectairsim.types import Vector3, Pose, Quaternion

# Άνθρωποι στη μέση του δρόμου, στο κομμάτι points[2] -> points[3] (ευθεία νότια, 56 μ.).
# x = μέτρα βόρεια, y = μέτρα ανατολικά από το home. points[2] ~ (56, 59), points[3] ~ (0, 59).
# Η κάμερα (30 μ. ύψος, 45° κάτω) βλέπει από 16 έως 56 μ. μπροστά, άρα τους βλέπει
# από τη στιγμή που ξεκινάει από το points[2] μέχρι να απέχει 16 μ. (~7 δευτ. με 5 m/s).
# Μετά το points[3] το drone ΣΥΝΕΧΙΖΕΙ (δεν προσγειώνεται), άρα η κάμερα μένει ανοιχτή.
ASSET = "rp_manuel_rigged_001_ue4"
PEOPLE = [
    ("Manuel1", 2.0, 56.0, 0),
    ("Manuel2", 2.0, 59.0, 120),
    ("Manuel3", 2.0, 62.0, 220),
]


def spawn_people(world):
    for name, x, y, yaw_deg in PEOPLE:
        ground = world.get_surface_elevation_at_point(x, y)  # ύψος εδάφους σε εκείνο το σημείο
        w, qx, qy, qz = rpy_to_quaternion(0, 0, math.radians(yaw_deg))
        rotation = Quaternion({"w": w, "x": qx, "y": qy, "z": qz})
        pose = Pose({"translation": Vector3({"x": x, "y": y, "z": ground}),
                     "rotation": rotation, "frame_id": "DEFAULT_ID"})
        world.spawn_object(name, ASSET, pose, [1.0, 1.0, 1.0], False)
        projectairsim_log().info(f"Spawned {name} at x={x}, y={y}, ground z={ground:.2f}")


def main():
    client = ProjectAirSimClient()
    try:
        client.connect()
        # σκηνή όπου ο ελεγκτής του drone είναι το ArduPilot (ardupilot-api)
        world = World(client, "scene_ardu_quadrotor.jsonc", delay_after_load_sec=2)
        Drone(client, world, "Drone1")
        spawn_people(world)
        projectairsim_log().info("Scene loaded. Now connect Mission Planner and run pilot.py.")
    except Exception as err:
        projectairsim_log().error(f"Exception occurred: {err}", exc_info=True)
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()
