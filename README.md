# How much of India’s land is road?

In the median Indian subdistrict, I estimate that roads account for 1.6% of the area. Within Bengaluru Urban district alone, the estimates range from 4.5% in Anekal to 11.2% in Bengaluru North.

There’s a catch. The narrowest road in the Microsoft data tagged to India is about seven metres wide. Think of how many streets in your neighbourhood are narrower than that. Some of them may be missing altogether. Others may have been assigned too much width.

[Download the interactive map](https://raw.githubusercontent.com/skthewimp/india-road-area/main/road-area.html) and open the saved HTML file in a browser. You can zoom in, search by subdistrict or district, sort the table and download the selection. The [full CSV](subdistricts.csv) has 6,430 named areas, of which 6,425 have estimates.

![Estimated road area by subdistrict in India. Red shows lower shares, yellow marks the median and green shows higher shares.](road-area.png)

The PNG uses continuous shading with a log(1 + percentage) scale. The interactive map groups the same estimates into fixed percentage ranges.

## What did I count?

[CitySemantics](https://citysemantics.com/roads-follow-people-not-money/) compared road length per square kilometre across states. A kilometre of an eight-lane highway counts as much as a kilometre of a village road in that calculation.

[WRI India’s Urban-NetFlow](https://github.com/wri-india/Urban-NetFlow) pointed me to Microsoft’s road width estimates. WRI matches them to OpenStreetMap. I used Microsoft’s own centre lines and widths together.

I clipped each road to the subdistrict boundary, measured its length on the WGS84 ellipsoid and multiplied by its estimated width. Ten kilometres of road eight metres wide works out to 0.08 km². I added these areas and divided by the area of the entire subdistrict, including water, measured in EPSG:6933.

This gives gross road area. Intersections and overlapping detections can count twice. Imagery dates vary. The release date tells you when Microsoft published the file, not when each road was photographed.

## Using the data

`road_share` is a fraction. Multiply by 100 for a percentage. `road_km2` and `area_km2` are the numerator and denominator. `road_km` is detected length, `width_known_km` is the length with a positive width and `km_per_km2` is road length per square kilometre. Blank estimates mean no qualifying roads were detected.

Use `key` as the unique identifier. I combined boundary pieces with a common positive LGD code after checking that the state and name agreed. Some span multiple districts. Named features without a positive code retain a source feature ID. Twelve unnamed or placeholder areas appear in grey and are excluded from the CSV. Boundary dates are unverified.

## Reproducing the estimates

I used Python 3.13 with the packages in [requirements.txt](requirements.txt). The map build also needs Mapshaper 0.8.23 on PATH. The PNG export uses Playwright with Google Chrome installed.

Run these commands from the repository root with your Python environment active. The two downloads total about 1.6 GB.

```sh
python -m pip install -r requirements.txt
mkdir -p raw
curl -fL --retry 3 'https://usaminedroads.z19.web.core.windows.net/drops/2025.04.28/Southern_Asia.zip' -o raw/roads.zip
curl -fL --retry 3 'https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/cleaned-LGD_Subdistricts.parquet' -o raw/lgd.parquet
python estimate.py
python build_map.py
python export_map.py
```

To reproduce just the PNG, run the last command with the checked-in HTML. Only the display boundaries are simplified.

## Sources and licences

- The original code is available under the [MIT licence](LICENSE).
- The CSV and the database embedded in the HTML are available under the [Open Database Licence 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Both maps contain information from [Microsoft Road Detections](https://github.com/microsoft/RoadDetections), Southern Asia, April 2025, made available under the same licence.
- Subdistrict boundaries come from the Ministry of Panchayati Raj’s [Local Government Directory](https://lgdirectory.gov.in/) via [India Geodata](https://github.com/yashveeeeeeer/india-geodata/tree/main/data/administrative/subdistricts), which lists the layer as CC0.
