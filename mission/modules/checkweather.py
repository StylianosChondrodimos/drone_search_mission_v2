import requests

min_visibility = 800  # μέτρα (για πραγματική πτήση, ασφαλέστερο το 3000)
max_wind = 20         # km/h
max_gusts = 30        # km/h


# True αν ο καιρός επιτρέπει πτήση
def drone_weather_check():
    url = ('https://api.open-meteo.com/v1/forecast?latitude=40.58&longitude=23.03'
           '&current=wind_speed_10m,wind_gusts_10m,precipitation,visibility'
           '&timezone=Europe%2FAthens')
    data = requests.get(url, timeout=10).json()  # timeout: δεν περιμένει για πάντα αν δεν απαντήσει
    current = data['current']
    wind = current['wind_speed_10m']
    gusts = current['wind_gusts_10m']
    rain = current['precipitation']
    visibility = current['visibility']
    print(f'Wind: {wind} km/h, gusts: {gusts} km/h, rain: {rain} mm, visibility: {visibility} m')

    if wind > max_wind or gusts > max_gusts:
        print('Wind is too strong for a safe flight.')
        return False
    elif rain > 0:
        print('It is raining, flight is not safe.')
        return False
    elif visibility < min_visibility:
        print('Visibility is too low for a safe flight.')
        return False
    print('Weather is safe for flight.')
    return True


if __name__ == "__main__":
    drone_weather_check()
