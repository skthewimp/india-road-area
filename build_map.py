"""Run after estimate.py, with Mapshaper on PATH. Only display geometry is simplified."""
import json
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

import pandas as pd

from estimate import boundaries


def display_geometry(folder):
    units = boundaries()[['key', 'geometry']]
    projected = units.to_crs('+proj=aea +lat_1=12 +lat_2=30 +lat_0=22 +lon_0=82 +datum=WGS84')
    projected.to_file(folder / 'india.shp')
    run([
        'mapshaper', str(folder / 'india.shp'), '-simplify', '6%', 'keep-shapes', 'planar',
        '-o', 'format=topojson', 'quantization=200000', str(folder / 'india.json')
    ], check=True)
    topo = json.loads((folder / 'india.json').read_text())
    regions = topo['objects']['india']['geometries']
    keys = [region['properties']['key'] for region in regions if region['type']]
    if set(keys) != set(units.key) or len(keys) != len(units):
        raise ValueError('Display geometry lost or repeated a feature')
    return topo


def publish(topo):
    data = pd.read_csv('subdistricts.csv', dtype={'code': str})
    values = data.set_index('key').to_json(orient='index', double_precision=10)
    html = Path('map.template.html').read_text()
    html = html.replace('__SHAPES__', json.dumps(topo, separators=(',', ':')))
    html = html.replace('__DATA__', values.replace('</', '<\\/'))
    Path('road-area.html').write_text(html)


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        publish(display_geometry(Path(tmp)))
