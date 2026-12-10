"""Shared helpers for the GlowUp pages."""
from common.ui import xchart
from GlowUp.data import filtered, apply_xf

CH_COLORS = {"Social Media": "#00D1FF", "Influencer": "#FF4FD8", "Email": "#39FF14", "Event": "#F5E50A"}
BAND_COLORS = {"Loss (<0%)": "#FF4F6D", "0–100%": "#FF8A3D", "100–300%": "#00FFA3", "300%+": "#39FF14"}
ACTION_COLORS = {"Scale up": "#39FF14", "Keep": "#00D1FF", "Cut back": "#FF4F6D"}


def gu(fig, spec, idx, xf, width="half", height=340, legend=True):
    return xchart(fig, spec, idx, xf, width, height, legend, ftype="guf")


def data(start, end, chans, prods, xf):
    base = filtered(start, end, chans, prods)
    return base, apply_xf(base, xf), (lambda *dims: apply_xf(base, xf, exclude=dims))


def pct(v, d=0):
    return f"{v:,.{d}f}%"
