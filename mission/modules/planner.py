from geopy.distance import geodesic
import folium

# Σημεία GPS (lat, lon). Το πρώτο είναι το home.
points = [
    (40.58300, 23.03300),
    (40.58350, 23.03300),
    (40.58350, 23.03370),
    (40.58300, 23.03370),
    (40.58275, 23.03335),
]
speed = 10            # m/s
battery_minutes = 20  # διάρκεια μπαταρίας σε λεπτά


# True αν η πτήση χρειάζεται έως το 75% της μπαταρίας (περιθώριο ασφαλείας)
def battery_ok(minutes_needed, battery_minutes):
    return minutes_needed <= battery_minutes * 0.75


# Τρέχει μόνο όταν ανοίγεις το planner.py απευθείας.
# Όταν άλλο αρχείο κάνει "from planner import points", αυτό το κομμάτι δεν τρέχει.
if __name__ == "__main__":
    total_distance = 0
    for i in range(len(points) - 1):
        total_distance += geodesic(points[i], points[i + 1]).meters
    return_distance = geodesic(points[-1], points[0]).meters
    minutes_needed = (total_distance + return_distance) / speed / 60

    print(f"Route distance: {total_distance:.2f} m")
    print(f"Return to home: {return_distance:.2f} m")
    print(f"Total distance: {total_distance + return_distance:.2f} m")
    print(f"Flight time: {minutes_needed:.2f} min")

    if battery_ok(minutes_needed, battery_minutes):
        print("Battery is enough for the flight.")
    else:
        print("Battery is NOT enough for the flight.")

    drone_map = folium.Map(location=points[0], zoom_start=16)
    for point in points:
        folium.Marker(point).add_to(drone_map)
    folium.PolyLine(points + [points[0]]).add_to(drone_map)
    drone_map.save("other/map.html")
    print("Map saved to other/map.html")
