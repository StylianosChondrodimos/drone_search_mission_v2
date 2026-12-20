# Drone Αναζήτησης & Διάσωσης στο Unreal Engine (Python, ArduPilot, YOLO)

[English](README.md)

Αυτόνομο drone αναζήτησης και διάσωσης σε ρεαλιστικό 3D κόσμο. Το drone το πετάει το
**ArduPilot** (το ίδιο autopilot που χρησιμοποιείται σε πραγματικά drones), ο κόσμος και η κάμερα
έρχονται από το **Project AirSim** στο **Unreal Engine 5**, και η αποστολή είναι γραμμένη σε **Python**.

Το drone ελέγχει τον καιρό, πετάει μια σχεδιασμένη διαδρομή πάνω από μια γειτονιά, ψάχνει ανθρώπους
με την κάμερα (**YOLO** στην κάρτα γραφικών), κλειδώνει στον άνθρωπο για τον οποίο είναι πιο σίγουρο,
κατεβαίνει ομαλά στα **5 μ.** μπροστά του και τον παρακολουθεί, με ζωντανό **HUD**.
Στο τέλος σώζει χάρτη με τη διαδρομή και το σημείο όπου βρέθηκε ο άνθρωπος.

Είναι το δεύτερο βήμα του προηγούμενου project μου
[drone-search-mission](https://github.com/StylianosChondrodimos/drone-search-mission),
όπου η ίδια αποστολή έτρεχε στο Mission Planner με ένα βίντεο για κάμερα.

![Το ArduPilot στο Mission Planner, πάνω από το Πανόραμα Θεσσαλονίκης](mission/other/docs/Screenshot%202026-12-20%20225702.png)

![Η έξοδος του pilot.py: καιρός, διαδρομή, εντοπισμός και προσέγγιση του ανθρώπου](mission/other/docs/Screenshot%202026-12-20%20230003.png)

![Ο χάρτης της αποστολής: σχεδιασμένη διαδρομή (μπλε), πραγματική διαδρομή (πράσινη), άνθρωπος (κόκκινο)](mission/other/docs/Screenshot%202026-12-20%20230158.png)

**▶ Δες το βίντεο στο YouTube:**

[![Δες το βίντεο στο YouTube](https://img.youtube.com/vi/d0fMcp5RxJA/hqdefault.jpg)](https://www.youtube.com/watch?v=d0fMcp5RxJA)

## Τι κάνει

1. **Έλεγχος καιρού:** ζωντανά άνεμος, ριπές, βροχή, ορατότητα (Open-Meteo API).
   Δεν απογειώνεται αν ο καιρός δεν είναι ασφαλής.
2. **Αυτόνομη πτήση:** απογείωση στα 30 μ. και διαδρομή σημείων μέσω MAVLink (pymavlink).
3. **Ασφάλεια σε κάθε βήμα:** φράχτης (geofence) και χαμηλή μπαταρία → επιστροφή στη βάση (RTL).
4. **Αναζήτηση:** μετά το πρώτο σημείο ξεκινάει η αναζήτηση. Το YOLO (`yolo26s`) τρέχει σε όλη την
   εικόνα 1280×720, και ο άνθρωπος πρέπει να φανεί σε 2 συνεχόμενα καρέ (όχι στιγμιαίες λάθος ανιχνεύσεις).
5. **Κλείδωμα μία φορά:** κλειδώνει στον πιο σίγουρο άνθρωπο (≥ 0.5) και δεν αλλάζει στόχο.
6. **Εντοπισμός & προσέγγιση:** από τη θέση του ανθρώπου στην εικόνα, το ύψος, την κατεύθυνση και την
   κλίση του drone, υπολογίζει πού είναι ο άνθρωπος στο έδαφος (~1 μ. λάθος στις δοκιμές) και το ArduPilot
   πετάει ομαλά στα 5 μ. ύψος, 5 μ. μπροστά του, με τον άνθρωπο στο κέντρο της κάμερας.
7. **HUD:** χρόνος αποστολής, κατάσταση (TRANSIT / SEARCHING / TARGET LOCKED), δεδομένα πτήσης,
   σκόπευτρο, πλαίσια ανίχνευσης με ποσοστό σιγουριάς, τεχνητός ορίζοντας και πυξίδα.
   Τρέχει σε δικό του thread, οπότε η εικόνα μένει ομαλή.
8. **Χάρτης αποστολής:** σχεδιασμένη διαδρομή (μπλε), πραγματική διαδρομή (πράσινη) και ο άνθρωπος (κόκκινο).

## Πώς συνδέονται τα κομμάτια

```
Unreal Engine (Project AirSim, Neighborhood)  ── φυσική, αισθητήρες, κάμερα
        │  UDP 9002/9003 (αισθητήρες ⇄ κινητήρες)
ArduPilot SITL (ArduCopter.exe σε Windows)    ── το autopilot
        │  MAVLink TCP 5760 → Mission Planner (χάρτης, προαιρετικά)
        │  MAVLink TCP 5762 → pilot.py (η αποστολή)
        │  MAVLink TCP 5763 → hud.py (δεδομένα πτήσης)
pilot.py ── camera.py (YOLO) ── unreal_camera.py (εικόνα από το Unreal) ── hud.py (παράθυρο)
```

## Δομή

```
├── mission/
│   ├── modules/
│   │   ├── pilot.py          # όλη η αποστολή (αυτό τρέχεις)
│   │   ├── camera.py         # YOLO: αναζήτηση, κλείδωμα, πλαίσια για το HUD
│   │   ├── unreal_camera.py  # παίρνει την εικόνα της κάμερας από το Unreal
│   │   ├── hud.py            # παράθυρο HUD (δικό του thread)
│   │   ├── planner.py        # σημεία διαδρομής
│   │   └── checkweather.py   # έλεγχος καιρού (Open-Meteo)
│   ├── other/yolo26s.pt      # μοντέλο YOLO
│   └── requirements.txt
└── set/
    ├── 0_kill_all.bat        # κλείνει ό,τι έμεινε από προηγούμενη πτήση
    ├── 1_start_airsim.bat    # ανοίγει τον κόσμο του Unreal (σε παράθυρο)
    ├── 2_start_ardupilot.bat # ξεκινάει το ArduPilot SITL
    ├── 3_ardupilot_scene.bat # φορτώνει τη σκηνή και βάζει τους ανθρώπους
    ├── ardupilot_test.py     # φόρτωμα σκηνής + άνθρωποι
    ├── ardupilot/            # αρχεία ρυθμίσεων του ArduPilot
    └── sim_config/           # ρυθμίσεις σκηνής και drone (αισθητήρες, κάμερα)
```

## Τι χρειάζεται

- Windows, Python 3.14, κάρτα γραφικών NVIDIA (δοκιμασμένο σε GTX 1660, 16 GB RAM)
- Το **Neighborhood** του Project AirSim v1.1.0 από τα
  [releases του Project AirSim](https://github.com/iamaisim/ProjectAirSim/releases), αποσυμπιεσμένο δίπλα
  στο `set/` σε φάκελο `Neighborhood/` (ώστε να υπάρχει το `Neighborhood/AirSimNH.exe`)
- **Mission Planner** (για το ArduPilot SITL και, προαιρετικά, τον χάρτη)

## Στήσιμο

1. **ArduPilot:** τρέξε μία φορά προσομοίωση στο Mission Planner, για να κατεβάσει το SITL.
   Μετά αντίγραψε το `ArduCopter.exe` και όλα τα `cyg*.dll` από το `Έγγραφα\Mission Planner\sitl\`
   στο `set/ardupilot/`. (Δεν υπάρχουν σε αυτό το repo.)
2. **Python:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   python -m pip install -r mission/requirements.txt
   ```
3. **YOLO στην κάρτα γραφικών** (αλλιώς τρέχει στον επεξεργαστή και είναι πολύ αργό για να προλάβει):
   ```powershell
   python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu132
   python -c "import torch; print(torch.cuda.is_available())"   # πρέπει να γράψει True
   ```
   Το `3_ardupilot_scene.bat` χρησιμοποιεί το `set\.venv` αν υπάρχει, αλλιώς την ενεργή Python.

## Εκτέλεση

> **Σημείωση:** Τα αρχεία `.bat` στον φάκελο `set/` δεν τα έγραψα εγώ. Τα έφτιαξε ένας AI βοηθός (Claude) για να ξεκινούν τα εργαλεία με τη σωστή σειρά.

Πάντα με αυτή τη σειρά:

1. `set/0_kill_all.bat`
2. `set/1_start_airsim.bat`: περίμενε να φανεί ο κόσμος
3. `set/2_start_ardupilot.bat`: γράφει `No sensor message...` μέχρι να φορτώσει η σκηνή (φυσιολογικό)
4. `set/3_ardupilot_scene.bat`: πρέπει να γράψει `Spawned Manuel1/2/3`
5. (προαιρετικά) Mission Planner → TCP → Connect, θύρα `5760`, περίμενε ~30 δευτ.
6. Από τον φάκελο `mission/`:
   ```powershell
   python modules\pilot.py
   ```
   Ctrl+C για τέλος, όταν το drone παρακολουθεί τον άνθρωπο.

   Παράδειγμα εξόδου (πραγματική πτήση):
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

## Ρυθμίσεις

| Τι | Πού |
|---|---|
| Σημεία διαδρομής | `mission/modules/planner.py` → `points` |
| Ύψος πτήσης (30 μ.) | `mission/modules/pilot.py` → `go_to(..., 30)` και απογείωση |
| Η αναζήτηση ξεκινάει μετά το σημείο 1 | `mission/modules/pilot.py` → `camera_on` |
| Ταχύτητα (5 m/s) | `set/ardupilot/project-airsim-quad.param` → `WP_SPD` |
| Σημείο εκκίνησης (Πανόραμα Θεσσαλονίκης) | `set/sim_config/scene_ardu_quadrotor.jsonc` και `--home` στο `2_start_ardupilot.bat` |
| Θέσεις ανθρώπων | `set/ardupilot_test.py` → `PEOPLE` |
| Κάμερα (1280×720, 60°, 45° κάτω) | `set/sim_config/robot_ardu_quadrotor.jsonc` → `DownCamera` |

## Τι έλυσα στην πορεία

- ArduPilot SITL **σε Windows χωρίς Linux/WSL**, με το ίδιο το εκτελέσιμο του Mission Planner.
- Ρυθμίσεις του ArduPilot για τον προσομοιωτή: ρυθμός βρόχου, GPS, terrain, ταχύτητα.
- Το YOLO έχανε τους μικρούς ανθρώπους από 30–40 μ.: ανίχνευση σε πλήρη ανάλυση (`imgsz=1280`),
  μεγαλύτερο μοντέλο (`yolo26s`) και κάρτα γραφικών.
- Ο προεπιλεγμένος tracker πετούσε τους ανθρώπους με χαμηλή σιγουριά: αλλαγή σε ByteTrack.
- Λάθος μάσκα MAVLink έκανε το drone να γυρίζει γύρω από τον εαυτό του όταν πήγαινε στο πλάι.
- Αντί για διόρθωση καρέ-καρέ, υπολογίζεται μία φορά η θέση του ανθρώπου, οπότε η προσέγγιση είναι ομαλή.

## Άδειες

- [Project AirSim](https://github.com/iamaisim/ProjectAirSim) (MIT): προσομοιωτής, οι ρυθμίσεις σκηνής/drone και τα αρχεία παραμέτρων βασίζονται στα παραδείγματά του
- [ArduPilot](https://ardupilot.org/) (GPL-3.0): autopilot, τα εκτελέσιμα δεν περιλαμβάνονται
- [Ultralytics YOLO](https://github.com/ultralytics/ultralytics) (AGPL-3.0)
- [Open-Meteo](https://open-meteo.com/): δεδομένα καιρού

Άδεια: **AGPL-3.0** (επειδή χρησιμοποιεί το Ultralytics YOLO).
