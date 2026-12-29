# Sri Lanka Rain Risk Map

A live map that shows recent rain and the 24-hour forecast for all 25 districts of Sri Lanka.

**This is a student project. It is not an official warning.** Please follow the Department of Meteorology, NBRO and the Disaster Management Centre.

![The Power BI map page](images/rain-map.png)

## What it does

Every hour, a Python program on my laptop:

1. Gets the rain data for 25 districts from Open-Meteo
2. Checks it and saves it in a SQLite database
3. Gives each district a risk level
4. Updates the files that Power BI reads
5. Sends an alert if a district reaches a new risk level

## Risk levels

I used the rain amounts from the landslide warnings of the National Building Research Organisation (NBRO).

| Rain in 24 hours | Level |
|---|---|
| 75 mm or less | Low |
| More than 75 mm | Medium |
| More than 100 mm | High |
| More than 150 mm | Very high |

The program looks at past and coming rain together. For example, if 66 mm fell this morning and 50 mm is coming, each part looks low. But together it is 116 mm in one day, which is high.

## Why I keep every forecast

Most weather pages only show the newest forecast. I save all of them with the time they were made, so I can check later if they were right. That part is not finished yet.

## Files

| File | What it does |
|---|---|
| `get_weather.py` | Gets the data and keeps the original answer |
| `save_weather.py` | Checks the data and saves it in the database |
| `risk_levels.py` | Works out the risk level for each district |
| `export_for_powerbi.py` | Makes the files for Power BI |
| `send_alert.py` | Sends a phone message for a new risk |
| `run_all.py` | Runs everything, tries again if the internet fails, and writes a log |
| `sri_lanka_districts.json` | The district map for the Power BI Shape map |

## How to run it

```
python -m pip install -r requirements.txt
python run_all.py
```

I use Windows Task Scheduler to run it every hour.

## Limits

- Each district uses one point, its main town. Heavy rain in another part can be missed.
- The rain comes from a weather model, not from rain gauges.
- "Low" does not mean safe. Landslides also depend on the hill, the soil and earlier rain.
- It only runs when my laptop is on.
- I tested the alerts with made-up storms, not with a real one.

## Next steps

- [ ] Check how often the forecast was right
- [ ] Compare it with real rain gauge reports
- [ ] Move it to the cloud, so it doesn't need my laptop

## Credits

- Weather data: [Open-Meteo.com](https://open-meteo.com/), CC BY 4.0
- District map: Abiseban Pirapaharan, [svg-maps](https://github.com/VictorCazanave/svg-maps), CC BY 4.0. I use a version converted to TopoJSON.

## Author

Thakshila Kumari
[Portfolio](https://thakshi20010921.github.io) | [LinkedIn](https://www.linkedin.com/in/thakshila-kumari-06aa68294)
