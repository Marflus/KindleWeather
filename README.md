# KindleWeather

Turns a jailbroken Kindle into a weather station. Every hour the Kindle wakes up,
gets the forecast from [Open-Meteo](https://open-meteo.com/), draws it on the
screen and goes back to sleep. Everything runs on the Kindle: no server, no
account, no API key.

On the screen: the weather now with the day's min and max, sunrise and sunset,
wind, humidity, feels-like temperature, UV index, air quality, moon phase, the
next 7 days, a 24-hour temperature chart with rain, snow and storms, and the
Kindle's battery.

## What you need

- A jailbroken Kindle with KUAL and MRPI, see [Kindle Modding](https://kindlemodding.org/)
- Python 3 on the Kindle: install NiLuJe's package with MRPI, see
  [Python on Kindle](https://wiki.mobileread.com/wiki/Python_on_Kindle)
- Wi-Fi

I use it on a Paperwhite 3. Kindles with the same 1072×1448 screen (Voyage,
Oasis 1, Paperwhite 4, Kindle 2022) should work as is. For another screen size,
set `display.width` and `display.height` in `config.json`. If the Kindle doesn't
wake up, check `RTC` at the top of `bin/station.sh`.

## Install

1. Download the repository and copy the `kindleweather` folder into the
   `extensions` folder of the Kindle.
2. Open `extensions/kindleweather/config.json` and put your coordinates in
   `location` (see below).
3. Unplug the Kindle, then **KUAL > KindleWeather > Start weather station**.

To stop the station, restart the Kindle (hold the power button about 15 seconds).

## Configuration

`config.json`:

```json
{
  "language": "en",
  "location": { "latitude": 48.8566, "longitude": 2.3522, "name": "Paris" },
  "display": { "width": 1072, "height": 1448, "orientation": "portrait", "icons": "classic", "theme": "light" },
  "units": "metric",
  "clock": "24h",
  "refresh_minutes": 60,
  "night_pause": { "enabled": false, "from": 23, "to": 6 }
}
```

- `location`: the coordinates of the place. To find them, right-click the place
  on [OpenStreetMap](https://www.openstreetmap.org/) or Google Maps. `name` is
  optional: without it, the name is looked up once on OpenStreetMap.
- `language`: `en` or `fr`
- `display.orientation`: `portrait` or `landscape`
- `display.icons`: `classic`, `weather-icons` or `material`
- `display.theme`: `light` or `dark`
- `units`: `metric` (°C, km/h) or `imperial` (°F, mph)
- `clock`: `24h` or `12h`
- `refresh_minutes`: from 5 to 1440
- `night_pause`: no refresh between these hours

Everything but the location can also be changed in **KUAL > KindleWeather >
Settings**. Changes apply at the next refresh.

## Update

**KUAL > KindleWeather > Update KindleWeather** downloads the latest version and
keeps your `config.json`. You can also replace the folder by hand and put your
`config.json` back.

## When something goes wrong

**KUAL > KindleWeather > Diagnostic** checks Python, drawing and Wi-Fi, and
writes `diagnostic.txt` in the `kindleweather` folder. The station writes its
log to `station.log`.

| Code | Meaning |
|---|---|
| E1 | Open-Meteo can't be reached, usually temporary |
| E2 | Open-Meteo refused the request, the reason is in the log |
| E3 | Open-Meteo's answer can't be read, such as a Wi-Fi login page |
| E4 | `config.json` is wrong, the log says which key |
| E5 | The dashboard couldn't be drawn, the details are in the log |
| E6 | No Wi-Fi after a minute |
| E7 | Python 3 is not installed |

## Development

The code runs with Python 3.8+ and nothing else. On a computer with cairo and FreeType:

```sh
PYTHONPATH=kindleweather/lib python3 -m kindle_weather --output dashboard.png
```

## Credits

- The station loop comes from
  [kindle-weatherstation](https://github.com/mattzzw/kindle-weatherstation) by mattzzw.
- Weather and air quality: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).
- Place names: © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, through Nominatim.
- Fonts: [Roboto](https://github.com/googlefonts/roboto) (Apache 2.0),
  [Weather Icons](https://github.com/erikflowers/weather-icons) (SIL OFL 1.1),
  [Material Design Icons](https://github.com/Templarian/MaterialDesign) (Apache 2.0).
