# Drone Search & Rescue in Unreal Engine (Python, ArduPilot, YOLO)

[Ελληνικά](README.el.md)

An autonomous search-and-rescue drone in a realistic 3D world. The drone is flown by
**ArduPilot** (the same autopilot used on real drones), the world and the camera come from
**Project AirSim** on **Unreal Engine 5**, and the mission is written in **Python**.

The drone checks the weather, flies a planned route over a neighborhood, looks for people with
its camera (**YOLO** on the GPU), locks onto the person it is most confident about, flies down
smoothly to **5 m** in front of them and keeps watching, with a live **HUD**.
At the end it saves a map with the route and the place where the person was found.

This is the second step of my earlier project
[drone-search-mission](https://github.com/StylianosChondrodimos/drone-search-mission),
where the same mission ran in Mission Planner with a recorded video as the camera.

![ArduPilot in Mission Planner over Panorama, Thessaloniki](mission/other/docs/Screenshot%202026-12-20%20225702.png)

![pilot.py output: weather, route, person found, approach](mission/other/docs/Screenshot%202026-12-20%20230003.png)

![Mission map: planned route (blue), real route (green), person (red)](mission/other/docs/Screenshot%202026-12-20%20230158.png)

**▶ Watch the video on YouTube:**

[![Watch the video on YouTube](https://img.youtube.com/vi/d0fMcp5RxJA/hqdefault.jpg)](https://www.youtube.com/watch?v=d0fMcp5RxJA)

## What it does

1. **Weather check:** live wind, gusts, rain and visibility (Open-Meteo API).
   No take-off if the weather is unsafe.
2. **Autonomous flight:** take-off to 30 m and a route of waypoints over MAVLink (pymavlink).
3. **Safety on every step:** geofence and low battery → return to launch (RTL).
4. **Search:** after the first waypoint the camera starts searching. YOLO (`yolo26s`) runs on
   the full 1280×720 image, and a person must be seen in 2 frames in a row (no single-frame false alarms).
5. **Lock once:** the drone locks onto the most confident person (≥ 0.5) and does not switch target.
6. **Locate & approach:** from the person's position in the image, the drone's height, heading and
   pitch, it computes where the person is on the ground (≈1 m error in tests) and lets ArduPilot fly
   smoothly to 5 m height, 5 m in front of them, with the person in the center of the camera.
7. **HUD:** mission time, status (TRANSIT / SEARCHING / TARGET LOCKED), flight data, crosshair,
   detection boxes with confidence, artificial horizon and compass. It runs in its own thread,
   so the video stays smooth while the mission waits for the drone.
8. **Mission map:** planned route (blue), real flown route (green) and the person (red).

## How the parts connect

```
Unreal Engine (Project AirSim, Neighborhood)  ── physics, sensors, camera
        │  UDP 9002/9003 (sensors ⇄ motors)
ArduPilot SITL (ArduCopter.exe on Windows)    ── the autopilot
        │  MAVLink TCP 5760 → Mission Planner (map, optional)
        │  MAVLink TCP 5762 → pilot.py (the mission)
        │  MAVLink TCP 5763 → hud.py (flight data)
pilot.py ── camera.py (YOLO) ── unreal_camera.py (images from Unreal) ── hud.py (window)
```

## Project structure

```
├── mission/
│   ├── modules/
│   │   ├── pilot.py          # the full mission (run this)
│   │   ├── camera.py         # YOLO: search, lock, boxes for the HUD
│   │   ├── unreal_camera.py  # gets the drone camera images from Unreal
│   │   ├── hud.py            # HUD window (own thread)
│   │   ├── planner.py        # route waypoints
│   │   └── checkweather.py   # weather check (Open-Meteo)
│   ├── other/yolo26s.pt      # YOLO model
│   └── requirements.txt
└── set/
    ├── 0_kill_all.bat        # closes everything left from a previous run
    ├── 1_start_airsim.bat    # opens the Unreal world (windowed)
    ├── 2_start_ardupilot.bat # starts ArduPilot SITL
    ├── 3_ardupilot_scene.bat # loads the scene and places the people
    ├── ardupilot_test.py     # scene loader + people
    ├── ardupilot/            # ArduPilot parameter files
    └── sim_config/           # scene and drone (sensors, camera) settings
```

## Requirements

- Windows, Python 3.14, an NVIDIA GPU (tested on GTX 1660, 16 GB RAM)
- **Project AirSim Neighborhood environment** v1.1.0 from the
  [Project AirSim releases](https://github.com/iamaisim/ProjectAirSim/releases), extracted next to
  `set/` as a folder named `Neighborhood/` (so `Neighborhood/AirSimNH.exe` exists)
- **Mission Planner** (for the ArduPilot SITL binary and, optionally, the map)

## Setup

1. **ArduPilot:** run one simulation in Mission Planner once, so it downloads the SITL binary.
   Then copy `ArduCopter.exe` and all `cyg*.dll` from `Documents\Mission Planner\sitl\`
   into `set/ardupilot/`. (They are not in this repo.)
2. **Python:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   python -m pip install -r mission/requirements.txt
   ```
3. **YOLO on the GPU** (otherwise it runs on the CPU and is too slow to catch people):
   ```powershell
   python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu132
   python -c "import torch; print(torch.cuda.is_available())"   # must print True
   ```
   The scene script (`3_ardupilot_scene.bat`) uses `set\.venv` if it exists, otherwise the active Python.

## Run

> **Note:** I did not write the `.bat` files in `set/`. They were made by an AI assistant (Claude) to start the tools in the right order.

Always in this order:

1. `set/0_kill_all.bat`
2. `set/1_start_airsim.bat`: wait until the world appears
3. `set/2_start_ardupilot.bat`: it prints `No sensor message...` until the scene loads (normal)
4. `set/3_ardupilot_scene.bat`: must print `Spawned Manuel1/2/3`
5. (optional) Mission Planner → TCP → Connect, port `5760`; wait ~30 s
6. From `mission/`:
   ```powershell
   python modules\pilot.py
   ```
   Press Ctrl+C to end after the drone is watching the person.

   Example output (real flight):
   ```
   Connected to the drone.
   Checking the weather...
   Wind: 6.5 km/h, gusts: 12.6 km/h, rain: 0.0 mm, visibility: 20360.0 m
   Weather is safe for flight.
   Drone is armed, taking off.
   Flying to (40.583, 23.033), battery: 100%
   Flying to (40.5835, 23.033), battery: 100%
   Flying to (40.5835, 23.0337), battery: 100%
   Flying to (40.583, 23.0337), battery: 100%
   Person found at (40.58301185407702, 23.03373054286658)
   Start locking on the person.
   Mission map saved to other/mission_map.html
   Approaching the person (40 m away)...
   In position: 5 m high, watching the person. Press Ctrl+C to end.
   ```

## Settings you can change

| What | Where |
|---|---|
| Route waypoints | `mission/modules/planner.py` → `points` |
| Flight height (30 m) | `mission/modules/pilot.py` → `go_to(..., 30)` and take-off |
| Search starts after waypoint 1 | `mission/modules/pilot.py` → `camera_on` |
| Speed (5 m/s) | `set/ardupilot/project-airsim-quad.param` → `WP_SPD` |
| Home location (Panorama, Thessaloniki) | `set/sim_config/scene_ardu_quadrotor.jsonc` and `--home` in `2_start_ardupilot.bat` |
| People positions | `set/ardupilot_test.py` → `PEOPLE` |
| Camera (1280×720, 60°, 45° down) | `set/sim_config/robot_ardu_quadrotor.jsonc` → `DownCamera` |

## What I solved along the way

- Running ArduPilot SITL **on Windows without Linux/WSL**, using Mission Planner's own binary.
- Tuning ArduPilot for the simulator: loop rate, GPS rate, terrain off, speed.
- YOLO missed small people seen from 30–40 m: full-resolution inference (`imgsz=1280`),
  a bigger model (`yolo26s`) and the GPU.
- The default tracker dropped low-confidence people; switched to ByteTrack.
- A wrong MAVLink type mask made the drone spin while moving sideways.
- Replaced frame-by-frame steering with one computed target position, so the approach is smooth.

## Licenses

- [Project AirSim](https://github.com/iamaisim/ProjectAirSim) (MIT): simulator, scene/drone configs and parameter files are based on its examples
- [ArduPilot](https://ardupilot.org/) (GPL-3.0): autopilot; binaries are not included here
- [Ultralytics YOLO](https://github.com/ultralytics/ultralytics) (AGPL-3.0)
- [Open-Meteo](https://open-meteo.com/): weather data

This project is licensed under **AGPL-3.0** (because it uses Ultralytics YOLO).
