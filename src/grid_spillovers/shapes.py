"""Country shapes for the maps, one row per country of the model, in EPSG:3035 (metres).

Source: Natural Earth 1:50m map units (public domain). Only for drawing: the model does not use them.
"""
import geopandas as gpd
from shapely.geometry import box

from .inputs import RAW

FILE = "ne_50m_admin_0_map_units.zip"
WINDOW = (2.55e6, 1.38e6, 5.85e6, 5.32e6)
COUNTRIES = ("AL AT BA BE BG CH CZ DE_LU DK EE ES FI FR GB GR HR HU IE_SEM IT LT LV ME MK NL NO PL PT RO RS SE SI SK XK").split()
JOINED = {"DE": "DE_LU", "LU": "DE_LU", "IE": "IE_SEM", "AX": "FI"}  # Aland is part of the Finnish price zone


def countries():
    x = gpd.read_file(RAW / FILE)
    x["country"] = x.ISO_A2_EH.replace(JOINED)
    x.loc[x.GU_A3 == "NIR", "country"] = "IE_SEM"  # one power market for the whole island
    x = x[x.country.isin(COUNTRIES) & (x.TYPE != "Dependency")]
    return x[["country", "geometry"]].dissolve("country").to_crs(3035).clip(box(2.5e6, 1.35e6, 6.0e6, 5.4e6)).loc[COUNTRIES]
