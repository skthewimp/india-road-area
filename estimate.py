"""From india-road-area, run with the central datascience Python.

raw/roads.zip: https://usaminedroads.z19.web.core.windows.net/drops/2025.04.28/Southern_Asia.zip
raw/lgd.parquet: https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/subdistricts/cleaned-LGD_Subdistricts.parquet
"""
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from zipfile import ZipFile

import geopandas as gpd
import numpy as np

import shapely as sh
from pyproj import Geod

# Preserve named areas without codes as individual source features. A repeated
# positive LGD code identifies pieces of the same named unit across districts.
def boundaries():
    raw = gpd.read_parquet('raw/lgd.parquet')
    raw['state'] = raw.stname.str.title()
    raw['name'] = raw.sdtname.str.strip()
    raw['code'] = raw.subdt_lgd.astype(str)
    raw['key'] = 'lgd-' + raw.code
    uncoded = raw.code.eq('0')
    raw.loc[uncoded, 'key'] = 'feature-' + raw.OBJECTID[uncoded].astype(str)
    raw.loc[uncoded, 'code'] = ''
    conflicts = raw.groupby('key')[['state', 'name']].nunique().max(axis=1).gt(1)
    if conflicts.any():
        raise ValueError(raw[raw.key.isin(conflicts[conflicts].index)])
    raw['district'] = raw.dtname.str.strip()
    units = raw.dissolve(
        by=['key', 'state', 'name', 'code'],
        aggfunc={'district': lambda parts: ' / '.join(sorted(set(parts)))}
    ).reset_index()
    units['identified'] = ~units.name.str.fullmatch(r'|Level \d+', case=False)
    units['area_km2'] = units.to_crs(6933).area / 1e6
    return units


def batches(stream):
    # Use geometry for membership even near the border. Microsoft's country
    # field is approximate. The entire Southern Asia archive is spatially clipped.
    while rows := list(islice(stream, 30000)):
        yield rows


def lengths_km(lines):
    # Geodesic distances between successive vertices, excluding jumps between lines.
    xy, owner = sh.get_coordinates(lines, return_index=True)
    edges = np.flatnonzero(owner[1:] == owner[:-1])
    start, end = xy[edges], xy[edges + 1]
    _, _, metres = earth.inv(start[:, 0], start[:, 1], end[:, 0], end[:, 1])
    return np.bincount(owner[edges], weights=metres, minlength=len(lines)) / 1000


def measure(rows):
    widths = np.array([float(row.split(b'"WidthMeters":')[1].split(b',')[0].strip(b' "'))
                       for row in rows])
    lines = sh.from_geojson([row.split(b'"geometry":', 1)[1].split(b',"properties"')[0]
                             for row in rows])
    # Prepared polygon predicates spare most lines an expensive overlay.
    road, unit = tree.query(lines)
    inside = sh.contains_properly(polygons[unit], lines[road])
    cross = ~inside & sh.intersects(polygons[unit], lines[road])
    fragments = sh.intersection(polygons[unit[cross]], lines[road[cross]])
    pieces, parent = sh.get_parts(fragments, return_index=True)
    straight = sh.get_type_id(pieces) == 1
    indices = parent[straight]
    clipped = np.concatenate([lines[road[inside]], pieces[straight]])
    ids = np.concatenate([unit[inside], unit[cross][indices]])
    width = np.concatenate([widths[road[inside]], widths[road[cross][indices]]])
    length = lengths_km(clipped)
    valid = np.isfinite(width) & (width > 0)
    sums = np.zeros((len(polygons), 3))
    for col, values in enumerate([length, length * valid, length * np.where(valid, width, 0) / 1000]):
        sums[:, col] = np.bincount(ids, weights=values, minlength=len(polygons))
    return sums, len(rows), widths.min(), widths.max()


def prepare_index(wkb):
    # Each GEOS worker needs its own prepared spatial index.
    global polygons, tree, earth
    polygons = sh.from_wkb(wkb)
    sh.prepare(polygons)
    tree = sh.STRtree(polygons)
    earth = Geod(ellps='WGS84')


if __name__ == '__main__':
    units = boundaries()
    print(len(units), units.area_km2.sum(), units.identified.sum(), flush=True)
    polygons = units.geometry.to_numpy()
    totals = np.zeros((len(units), 3))
    count = 0
    with ZipFile('raw/roads.zip') as archive, archive.open('Southern_Asia.tsv') as source:
        chunks = batches(source)
        with ProcessPoolExecutor(4, initializer=prepare_index, initargs=(sh.to_wkb(polygons),)) as pool:
            while group := list(islice(chunks, 8)):
                for values, n, low, high in pool.map(measure, group):
                    totals += values
                    count += n
                print(count, totals.sum(axis=0).round(), low, high, flush=True)

    units[['road_km', 'width_known_km', 'road_km2']] = totals
    # This is gross area. Crossing roads contribute once for each centre line.
    missing = ~units.identified | units.width_known_km.eq(0)
    units.loc[missing, ['road_km', 'width_known_km', 'road_km2']] = np.nan
    units['road_share'] = units.road_km2 / units.area_km2
    units['km_per_km2'] = units.road_km / units.area_km2
    print(units.road_share.describe(), units.nlargest(10, 'road_share')[['name','state','road_share']])
    output = units.loc[units.identified].drop(columns=['geometry', 'identified'])
    if not output.key.is_unique:
        raise ValueError(output[output.key.duplicated(False)])
    output.to_csv('subdistricts.csv', index=False, float_format='%.10g')
