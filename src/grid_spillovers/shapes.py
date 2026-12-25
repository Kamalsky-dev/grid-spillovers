"""Country shapes for the maps, one row per country of the model, in EPSG:3035 (metres)."""
import geopandas as gpd
from shapely.geometry import box

from .inputs import RAW, bus_area
from .policy import country

WINDOW = (2.55e6, 1.38e6, 5.85e6, 5.32e6)


def countries():
    x = gpd.read_file(RAW / "backcast" / "backcast-2022" / "regions.geojson")
    x["country"] = x.name.map(bus_area()).map(country)
    return x.dissolve("country").to_crs(3035).clip(box(2.5e6, 1.35e6, 6.0e6, 5.4e6))
