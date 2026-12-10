# Simple DWD weather forecast

[![BuyMeCoffee][buymecoffeebadge]][buymecoffee]

DISCLAIMER: This project is a private open source project and doesn't have any connection with Deutscher Wetterdienst.

**If you like my work, I would be really happy if you buy me some coffee: [Buy Me A Coffee][buymecoffee]**

## Weather data

This is a python package for simple access to hourly forecast data for the next 10 days. The data is updated every six hours and updated when needed. Some stations also have actual reported weather, which you can also retrieve.

Available station-IDs can be found [here](simple_dwd_weatherforecast/stations.json) or you can use the method `dwdforecast.get_nearest_station_id(latitude, longitude)` which tries to find it for you.

Forecasted weather conditions are evaluated using this [table](https://www.dwd.de/DE/leistungen/opendata/help/schluessel_datenformate/kml/mosmix_element_weather_xls.xlsx?__blob=publicationFile&v=4) and then converted into these possible weather conditions:

- cloudy
- fog
- lightning-rainy
- partlycloudy
- pouring
- rainy
- snowy
- snowy-rainy
- sunny

The reported weather is delayed (roughly one hour), so have a close look at the time within the presented data.

The weather report for the region which is available on the DWD homepage (see an example [here](https://www.dwd.de/DWD/wetter/wv_allg/deutschland/text/vhdl13_dwoh.html)) can also be retrieved via a method which maps the station to the relevant region.

## Weather maps

You can also retrieve weather maps from the DWD GeoServer with this package.

## Airquality data

Airquality stations are also available. Values are reported for Stickstoffdioxid', 'Ozon', 'PM10', 'PM2_5' if available.

## Installation

```python
python3 -m pip install simple_dwd_weatherforecast
```

This installs the portable core features and works on platforms where native
ecCodes libraries are not available (for example many Home Assistant OS setups).

If you also need apparent/perceived temperature parsing from GRIB2 files, install
the optional extra:

```python
python3 -m pip install "simple_dwd_weatherforecast[apparent-temperature]"
```

If the platform does not provide a compatible ecCodes runtime, the core package
still works and apparent temperature methods will return no value.

## Usage

### Weather data

#### Usage example
```python
from simple_dwd_weatherforecast import dwdforecast
from datetime import datetime, timedelta, timezone

#Find nearest Station-ID automatically
#id = dwdforecast.get_nearest_station_id(50.1109221, 8.6821267)

dwd_weather = dwdforecast.Weather("10385") # Station-ID For BERLIN-SCHOENEFELD
time_now = datetime.now(timezone.utc)
temperature_now = dwd_weather.get_forecast_data(dwdforecast.WeatherDataType.TEMPERATURE, time_now)
apparent_temperature_now = dwd_weather.get_apparent_temperature()
apparent_temperature_hourly = dwd_weather.get_apparent_temperature_forecast()
# Example format:
# {
#   "2026-04-04T15:00:00.000Z": 16.5,
#   "2026-04-04T16:00:00.000Z": 16.5,
# }
time_tomorrow = datetime.now(timezone.utc)+timedelta(days=1)
temperature_tomorrow = dwd_weather.get_forecast_data(dwdforecast.WeatherDataType.TEMPERATURE, time_tomorrow)
```

#### Available methods

All methods return their values as string. The datetime value has to be in UTC. If no data is available for this datetime, None will be returned. With the optional boolean `shouldUpdate` an automated check for new updates can be prevented by setting this parameter to `False`. Otherwise data is updated if new data is available with every function call.

There is also data available which is updated every hour by DWD. Be careful though, as this will download each time roughly 37MB of data. Furthermore, some elements are missing from this data:
- PRECIPITATION_PROBABILITY
- PRECIPITATION_DURATION
- PRECIPITATION_MIN
- PRECIPITATION_MAX

You can use this data by using the optional parameter `force_hourly=True`.

`PRECIPITATION_MIN` and `PRECIPITATION_MAX` are a likely range for the
precipitation of one hour, comparable to met.no's
`precipitation_amount_min`/`precipitation_amount_max`. DWD does not publish
such a range. It is derived from the probabilities of more than 0.1 to 25 mm of
precipitation per hour (`R101` to `RR1u1`) as their 10 % and 90 % quantiles.
`PRECIPITATION_MIN` is `0.0` unless rain is near-certain. `PRECIPITATION_MAX`
is `None` if the 90 % quantile lies above 25 mm, where DWD gives no further
probabilities. Quantiles cannot be added up, so `get_timeframe_sum()` and
`get_daily_sum()` do not give a meaningful range for them.

```python
is_valid_station_id(station_id) #Checks if given station_id is valid

get_nearest_station_id(latitude, longitude) #Returns nearest Station-ID for the coordinates. latitude and longitude expect float values.

update(optional bool force_hourly) #Force fetch of new data from the DWD server. With this parameter set to True, there will be missing the precipitation forecast. See above.

class WeatherDataType(Enum):
    CONDITION = "condition"
    TEMPERATURE = "TTT" # Unit: K
    DEWPOINT = "Td" # Unit: K
    PRESSURE = "PPPP" # Unit: Pa
    WIND_SPEED = "FF" # Unit: m/s
    WIND_DIRECTION = "DD" # Unit: Degrees
    WIND_GUSTS = "FX1" # Unit: m/s
    PRECIPITATION = "RR1c" # Unit: kg/m2
    PRECIPITATION_MIN = "precipitation_min" # Unit: kg/m2, see above
    PRECIPITATION_MAX = "precipitation_max" # Unit: kg/m2, see above
    PRECIPITATION_PROBABILITY = "wwP" # Unit: % (0..100)
    PRECIPITATION_DURATION = "DRR1" # Unit: s
    CLOUD_COVERAGE = "N" # Unit: % (0..100)
    VISIBILITY = "VV" # Unit: m
    SUN_DURATION = "SunD1" # Unit: s
    SUN_IRRADIANCE = "Rad1h" # Unit: W/m2
    FOG_PROBABILITY = "wwM" # Unit: % (0..100)
    HUMIDITY = "humidity"  # Unit: %
    EVAPORATION = ("PEvap", "evaporation")  # In the last 24h Unit: kg/m2

class Weather:

    get_station_name(optional bool shouldUpdate) # Return Station name

    get_forecast_data(weatherDataType: see WeatherDataType, datetime, optional bool shouldUpdate) # Returns the requested weather data

    get_get_reported_weather(weatherDataType: see WeatherDataType, optional bool shouldUpdate) # Returns the latest actual reported value if available for this station

    get_daily_max(weatherDataType: see WeatherDataType, datetime, optional bool shouldUpdate) # Returns the maximum daily value

    get_timeframe_max(weatherDataType: see WeatherDataType, datetime, timeframe: hours after datetime as int, optional bool shouldUpdate) # Returns the maximum of that value within the time frame

    get_daily_min(weatherDataType: see WeatherDataType, datetime, optional bool shouldUpdate) # Returns the minimum daily value

    get_timeframe_min(weatherDataType: see WeatherDataType, datetime, timeframe: hours after datetime as int, optional bool shouldUpdate) # Returns the minimum of that value within the time frame

    get_daily_sum(weatherDataType: see WeatherDataType, datetime, optional bool shouldUpdate) # Returns the daily sum of that value

    get_timeframe_sum(weatherDataType: see WeatherDataType, datetime, timeframe: hours after datetime as int, optional bool shouldUpdate) # Returns the sum of that value within the time frame

    get_daily_avg(weatherDataType: see WeatherDataType, datetime, optional bool shouldUpdate) # Returns the daily average of that value

    get_timeframe_avg(weatherDataType: see WeatherDataType, datetime, timeframe: hours after datetime as int, optional bool shouldUpdate) # Returns the average of that value within the time frame

    get_forecast_condition(datetime, optional bool shouldUpdate) # Result is condition as text

    get_daily_condition(datetime, optional bool shouldUpdate) # Result is an approximate "feeled" condition at this day

    get_timeframe_condition(datetime, timeframe: hours after datetime as int, optional bool shouldUpdate) # Result is an approximate "feeled" condition at this time frame

    get_weather_report(optional bool shouldUpdate) # Returns the weather report for the geographical region of the station as HTML

    get_fire_index(int days_from_today (values: 0-6), optional str kind ("woodland" = WBI (default) or "grassland" = GLFI)) # Returns the fire danger level 1-5 (very low - very high) of the nearest DWD fire index station
    get_fire_index_station_name() # Name of the nearest fire index station
    get_uv_index(int day_from_today (values: 0-2)) # Returns the UV index for the nearest station available for today, tomorrow or the day after tomorrow

    supports_apparent_temperature() # Returns True if GRIB/eccodes backend is available

    get_apparent_temperature_unavailable_reason() # Returns None when available, otherwise a human-readable reason

    get_apparent_temperature(optional bool shouldUpdate) # Returns current apparent/perceived temperature (gefuehlte Temperatur) in °C

    get_apparent_temperature_forecast(optional bool shouldUpdate) # Returns hourly apparent/perceived temperature forecast as dict[{timestamp_utc: value_celsius}] starting from current UTC hour

    update(self, optional bool force_hourly (default: False), optional bool with_forecast (default: True), optional bool with_measurements (default: False), optional bool with_report (default: False), optional bool with_uv (default: True), optional bool with_apparent_temperature (default: False), optional bool with_fire_index (default: False)) # Updates the weather data

    # {datetime(2025,4,1,12,0,UTC): 3.6, datetime(2025,4,1,12,5,UTC): 0.0, ...}
    get_radar_precipitation_forecast()

    # {'start': datetime(...), 'end': datetime(...), 'length': timedelta(minutes=25),
    #  'max': 7.2, 'sum': 1.4}
    get_radar_next_precipitation()

    # Precipitation of the next 5-minute radar step (intensity in mm/h, amount in mm)
    # {'time': datetime(2025,4,1,12,5,UTC), 'intensity': 3.6, 'amount': 0.3}
    get_radar_precipitation_next_5_minutes()

    # Override coordinates to any German location
    get_radar_precipitation_forecast(lat=52.52, lon=13.41)
```

Radar precipitation values include a built-in local noise suppression that filters
small isolated echoes.

#### Home Assistant style capability check

Use the capability helpers to expose apparent temperature only when the optional
GRIB backend is available on the target platform.

```python
from simple_dwd_weatherforecast import dwdforecast

weather = dwdforecast.Weather("10385")

if weather.supports_apparent_temperature():
    value = weather.get_apparent_temperature()
    # publish apparent temperature sensor state
else:
    reason = weather.get_apparent_temperature_unavailable_reason()
    # skip creating the sensor or mark it unavailable with `reason`
```

#### Advanced Usage

If you want to access the forecast data for the next 10 days directly for further processing, you can do so. All data is stored in dictonary and can be accessed like this:

```python
from simple_dwd_weatherforecast import dwdforecast

dwd_weather​ ​=​ ​dwdforecast​.​Weather​(​"10385"​) # Station-ID For BERLIN-SCHOENEFELD​
dwd_weather.update() # This has to be done manually to fetch the data from the DWD server
access_forecast_dict = dwd_weather.forecast_data # dwd_weather.forecast_data contains the forecast as a dict
```

Keep in mind that the weather condition is stored as the original digit value as provided by DWD. So if you want to use them, you have to convert these yourself. You can use my simplified conversion from the source code in the variable `weather_codes` or the original conversion available [here](https://www.dwd.de/DE/leistungen/opendata/help/schluessel_datenformate/kml/mosmix_element_weather_xls.xlsx?__blob=publicationFile&v=4).

### Weather maps

You can download weather maps from the DWD GeoServer with this package. There are different options for the displayed foreground and background data. See below for further information.

![example picture of a map produced with this package](/map_example.png?raw=true "Example picture of a map produced with this package")

#### Usage example
```python
from simple_dwd_weatherforecast import dwdmap

image = dwdmap.get_from_location(51.272, 8.84, radius_km=100, map_type=dwdmap.WeatherMapType.NIEDERSCHLAGSRADAR, background_type=dwdmap.WeatherBackgroundMapType.BUNDESLAENDER)

image.save("niederschlag.png")

image = dwdmap.get_germany(map_type=dwdmap.WeatherMapType.UVINDEX, image_width=520, image_height=580)

image.save("uvindex.png")
```

#### Available methods

```python

class WeatherMapType(Enum):
    NIEDERSCHLAGSRADAR = "dwd:Niederschlagsradar"
    MAXTEMP = "dwd:GefuehlteTempMax"
    UVINDEX = "dwd:UVI_CS"
    POLLENFLUG = "dwd:Pollenflug"
    SATELLITE_RGB = "dwd:Satellite_meteosat_1km_euat_rgb_day_hrv_and_night_ir108_3h"
    SATELLITE_IR = "dwd:Satellite_worldmosaic_3km_world_ir108_3h"
    WARNUNGEN_GEMEINDEN = "dwd:Warnungen_Gemeinden"
    WARNUNGEN_KREISE = "dwd:Warnungen_Landkreise"

class WeatherBackgroundMapType(Enum):
    LAENDER = "dwd:Laender"
    BUNDESLAENDER = "dwd:Warngebiete_Bundeslaender"
    KREISE = "dwd:Warngebiete_Kreise"
    GEMEINDEN = "dwd:Warngebiete_Gemeinden"
    SATELLIT = "dwd:bluemarble"
    TOPPLUS_LIGHT = "bkg:topplus_light" # Map by BKG, see "Base map"
    TOPPLUS_DARK = "bkg:topplus_dark"

class MarkerShape(Enum):
    CIRCLE = "circle"
    SQUARE = "square"
    CROSS = "cross"

class Marker(
        latitude: float,
        longitude: float,
        shape: MarkerShape,
        size: int,
        colorRGB: tuple[int, int, int],
        width: int = 0,
    )

get_from_location(longitude, latitude, radius_km, map_type: [WeatherMapType], background_type: [WeatherBackgroundMapType], optional integer image_width, optional integer image_height, optional markers: list[Marker], optional bool dark_mode, optional string basemap_cache_dir, optional bool basemap_blend) #Returns map as pillow image with given radius from coordinates

get_germany(map_type: [WeatherMapType], optional [WeatherBackgroundMapType] background_type, optional integer image_width, optional integer image_height, optional markers: list[Marker], optional bool dark_mode, optional string basemap_cache_dir, optional bool basemap_blend) #Returns map as pillow image of whole germany

get_map(minx,miny,maxx,maxy, map_type: [WeatherMapType], background_type: [WeatherBackgroundMapType], optional integer image_width, optional integer image_height, optional markers: list[Marker], optional bool dark_mode, optional string basemap_cache_dir, optional bool basemap_blend) #Returns map as pillow image
```

#### Base map

The background layers of the DWD show areas only. With `TOPPLUS_LIGHT` or `TOPPLUS_DARK` as background type the weather is drawn onto a map with towns, roads and rivers instead, the [TopPlusOpen](https://gdz.bkg.bund.de/index.php/default/wms-topplusopen-wms-topplus-open.html) web map by the German Federal Agency for Cartography and Geodesy (BKG).

```python
image = dwdmap.get_germany(
    [dwdmap.WeatherMapType.NIEDERSCHLAGSRADAR],
    [dwdmap.WeatherBackgroundMapType.TOPPLUS_LIGHT],
    basemap_cache_dir="/tmp/basemap",
)
```

- The map is requested from a server of the BKG (sgx.geodatenzentrum.de). It is kept in memory and, if `basemap_cache_dir` is given, on disk. After 90 days it is downloaded again. Without a connection the old map stays in use; without any map the weather is drawn on a blank background.
- Other background types can be added, they are drawn on top of the base map. It is not visible below layers which cover the whole area, e.g. `UVINDEX` and the satellite images.
- `TOPPLUS_DARK` is the same map with inverted lightness.
- With `basemap_blend=True` the names and roads stay readable below the weather, while its colors stay the same on the plain background of the map. The images become larger, by about a quarter if it rains in a large part of the section.
- The map is licensed under [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0). The short source note is drawn onto the image. If you publish the images, also show the complete source note, which is available as `basemap.get_basemap(...).attribution`.


#### Requests to the DWD map server

All map images are requested through `fetch_wms_image(url)`, which you can also use for your own WMS requests to `dwdmap.WMS_URL`. It shares one HTTP session (with the User-Agent `dwdmap.USER_AGENT`) and has a timeout of `dwdmap.WMS_TIMEOUT` seconds.

- Redirects are not followed. maps.dwd.de sometimes redirects requests to brz-maps.dwd.de, which offers fewer layers and a TLS setup that Python rejects. The request is repeated against maps.dwd.de instead; if the redirects persist, `WMSRedirectError` (a `ConnectionError`) is raised.
- If the server answers with a WMS error, `WMSServiceException` (a `TypeError`) is raised. Its `code` tells the cause, e.g. `WMSServiceException.INVALID_DIMENSION_VALUE` if the requested time is not published (yet) and `WMSServiceException.LAYER_NOT_DEFINED` if the server does not know a layer.

### Image loop

There is also the possibility to retrieve multiple images as a loop. This can be done by the class ImageLoop. This however only works for the precipitation radar.


#### Usage example
```python
from simple_dwd_weatherforecast import dwdmap

maploop = dwdmap.ImageLoop(
    dwdmap.germany_boundaries.minx,
    dwdmap.germany_boundaries.miny,
    dwdmap.germany_boundaries.maxx,
    dwdmap.germany_boundaries.maxy,
    [dwdmap.WeatherMapType.NIEDERSCHLAGSRADAR],
    [dwdmap.WeatherBackgroundMapType.BUNDESLAENDER],
    steps=5,
)

for image in enumerate(maploop._images):
    image[1].save(f"image{image[0]}.png")

```

#### Available methods

```python
ImageLoop(minx: float, miny: float, maxx: float, maxy: float, map_type: [WeatherMapType], background_type: [WeatherBackgroundMapType],
        steps: int = 6, image_width: int = 520,image_height: int = 580, markers: list[Marker] = [], optional bool dark_mode, optional string basemap_cache_dir, optional bool basemap_blend) -> ImageLoop

get_images() -> Iterable[ImageFile.ImageFile] # Returns the image loop

update() # Updates the loop to the most recent files

```


### Airquality stations

You can download airquality measurements and forecasts with this package. You can get daily and hourly forecast data.

#### Usage example
```python
import asyncio

from simple_dwd_weatherforecast.dwdairquality import AirQuality

station = asyncio.run(
    AirQuality.get_station_from_location(53.092022, 8.127382, "hourly")
)

station.update()

print(station.get_current(AirQualityDataType.OZON))
print(station.get_forecast(AirQualityDataType.PM10))
```

```python
class AirQualityDataType(Enum):
    STICKSTOFFDIOXID = "Stickstoffdioxid"
    OZON = "Ozon"
    PM10 = "PM10"
    PM2_5 = "PM2_5"

```

## AI usage
LLM-assisted coding tools are used across parts of this codebase. Nothing ships, that me, the maintainer, has not read and understood: every change is reviewed and tested. "The AI wrote that" is not an answer which is an acceptable answer regarding code changes.

## Help and Contribution

Feel free to open an issue if you find one and I will do my best to help you. If you want to contribute, your help is appreciated! If you want to add a new feature, add a pull request first so we can chat about the details.

Before pushing changes, tests must pass locally.

1. Enable the repository hooks once:

    ```bash
    git config core.hooksPath .githooks
    ```

2. Push as usual. The pre-push hook runs:

    ```bash
    python -m unittest discover -q -f tests
    ```

If tests fail, the push is blocked.

## Licenses

This package uses public data from [DWD OpenData](https://www.dwd.de/DE/leistungen/opendata/opendata.html). The Copyright can be viewed [here](https://www.dwd.de/DE/service/copyright/copyright_node.html).

[buymecoffee]: https://www.buymeacoffee.com/FL550
[buymecoffeebadge]: https://img.shields.io/badge/buy%20me%20a%20coffee-donate-yellow?style=for-the-badge
