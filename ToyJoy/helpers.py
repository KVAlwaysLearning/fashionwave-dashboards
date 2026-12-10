"""Shared helpers for the ToyJoy pages."""
from common.ui import xchart
from ToyJoy.data import filtered, apply_xf

CAT_COLORS = {"Action Figures": "#00D1FF", "Puzzles": "#F5E50A", "Dolls": "#FF4FD8", "Board Games": "#39FF14"}
STATUS_COLORS = {"Overstocked": "#FF8A3D", "Stockout-prone": "#FF4F6D", "Balanced": "#39FF14"}
SEASON_COLORS = {"Diwali": "#FF8A3D", "Christmas & New Year": "#FF4F6D", "Children's Day": "#FF4FD8",
                 "Summer Holidays": "#F5E50A", "Back to School": "#7FA889", "Regular": "#00D1FF"}
MONTHS = ["Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]


def tj(fig, spec, idx, xf, width="half", height=340, legend=True):
    return xchart(fig, spec, idx, xf, width, height, legend, ftype="tjf")


def data(start, end, cats, stores, xf):
    base = filtered(start, end, cats, stores)
    return base, apply_xf(base, xf), (lambda *dims: apply_xf(base, xf, exclude=dims))
