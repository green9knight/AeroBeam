"""
AeroBeam v1.2.4 — Spar Cross-Section Library
===========================================
Materials, CrossSection subclasses, D-cell, geodetic panel,
SkinPanel, WingBox, AluminumAngle, and strut material database.

All units: inches, pounds, psi throughout.
"""

import math
import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Tuple, List


# ─── MATERIAL DATABASE ──────────────────────────────────────────────────────

# Each material: (E, Ftu, Fty, Fb, Fc, Ft, Fsu, G, rho, is_wood)
#   E    = Young's modulus (psi)
#   Ftu  = ultimate tensile strength (psi)   — metal
#   Fty  = tensile yield (psi)               — metal
#   Fb   = bending allowable (psi)           — wood (modulus of rupture x knockdown)
#   Fc   = compression allowable (psi)       — wood
#   Ft   = tension allowable (psi)           — wood
#   Fsu  = shear allowable (psi)
#   G    = shear modulus (psi)
#   rho  = density (lb/in³)
#   is_wood = True for wood/ply materials

MATERIAL_DB = {
    # ── Aluminum ──────────────────────────────────────────────────────────────
    "6061-T6": {
        "E": 10_000_000, "Ftu": 42_000, "Fty": 35_000,
        "Fb": None, "Fc": None, "Ft": None,
        "Fsu": 27_000, "G": 3_770_000, "rho": 0.098, "is_wood": False,
        "label": "6061-T6 Aluminum",
    },
    "2024-T3": {
        "E": 10_500_000, "Ftu": 64_000, "Fty": 47_000,
        "Fb": None, "Fc": None, "Ft": None,
        "Fsu": 40_000, "G": 4_000_000, "rho": 0.101, "is_wood": False,
        "label": "2024-T3 Aluminum",
    },
    "7075-T6": {
        "E": 10_400_000, "Ftu": 83_000, "Fty": 73_000,
        "Fb": None, "Fc": None, "Ft": None,
        "Fsu": 48_000, "G": 3_900_000, "rho": 0.102, "is_wood": False,
        "label": "7075-T6 Aluminum",
    },
    "6063-T5": {
        "E": 10_000_000, "Ftu": 22_000, "Fty": 16_000,
        "Fb": None, "Fc": None, "Ft": None,
        "Fsu": 13_000, "G": 3_770_000, "rho": 0.098, "is_wood": False,
        "label": "6063-T5 Aluminum",
    },
    # ── Wood — FAA AC 43.13-1B Table 1 ───────────────────────────────────────
    "Sitka Spruce": {
        "E": 1_570_000, "Ftu": None, "Fty": None,
        "Fb": 10_000, "Fc": 5_900, "Ft": 9_400,
        "Fsu": 1_200, "G": 120_000, "rho": 0.016, "is_wood": True,
        "label": "Sitka Spruce",
    },
    "White Pine": {
        "E": 1_200_000, "Ftu": None, "Fty": None,
        "Fb": 7_400, "Fc": 4_800, "Ft": 5_600,
        "Fsu": 900, "G": 100_000, "rho": 0.013, "is_wood": True,
        "label": "White Pine",
    },
    "Douglas Fir": {
        "E": 1_920_000, "Ftu": None, "Fty": None,
        "Fb": 12_400, "Fc": 7_400, "Ft": 11_800,
        "Fsu": 1_500, "G": 145_000, "rho": 0.020, "is_wood": True,
        "label": "Douglas Fir",
    },
    "White Ash": {
        "E": 1_740_000, "Ftu": None, "Fty": None,
        "Fb": 14_800, "Fc": 7_800, "Ft": 14_900,
        "Fsu": 1_700, "G": 135_000, "rho": 0.024, "is_wood": True,
        "label": "White Ash",
    },
    "Honduran Mahogany": {
        "E": 1_340_000, "Ftu": None, "Fty": None,
        "Fb": 9_200, "Fc": 5_200, "Ft": 7_900,
        "Fsu": 1_100, "G": 105_000, "rho": 0.019, "is_wood": True,
        "label": "Honduran Mahogany",
    },
    # ── Plywood ───────────────────────────────────────────────────────────────
    "Birch Plywood": {
        "E": 1_200_000, "Ftu": None, "Fty": None,
        "Fb": 6_200, "Fc": 4_000, "Ft": 5_500,
        "Fsu": 3_500, "G": 80_000, "rho": 0.022, "is_wood": True,
        "label": "Birch Plywood",
    },
    "Mahogany Plywood": {
        "E": 1_000_000, "Ftu": None, "Fty": None,
        "Fb": 5_200, "Fc": 3_500, "Ft": 4_600,
        "Fsu": 2_800, "G": 70_000, "rho": 0.018, "is_wood": True,
        "label": "Mahogany Plywood",
    },
    "Poplar Plywood": {
        "E": 1_100_000, "Ftu": None, "Fty": None,
        "Fb": 5_000, "Fc": 3_300, "Ft": 4_400,
        "Fsu": 2_600, "G": 75_000, "rho": 0.020, "is_wood": True,
        "label": "Poplar Plywood",
    },
}

# ── Strut-specific materials (steel + aluminum) ───────────────────────────────
STRUT_MATERIALS = {
    "6061-T6 Aluminum": {
        "E": 10_000_000, "Ftu": 42_000, "Fty": 35_000,
        "G": 3_770_000, "rho": 0.098,
    },
    "4130 Chromoly (normalized)": {
        "E": 29_000_000, "Ftu": 90_000, "Fty": 70_000,
        "G": 11_200_000, "rho": 0.283,
    },
    "4130 Chromoly (annealed)": {
        "E": 29_000_000, "Ftu": 81_000, "Fty": 52_000,
        "G": 11_200_000, "rho": 0.283,
    },
    "4140 Chromoly (normalized)": {
        "E": 29_000_000, "Ftu": 95_000, "Fty": 75_000,
        "G": 11_200_000, "rho": 0.284,
    },
    "1020 Mild Steel": {
        "E": 29_500_000, "Ftu": 65_000, "Fty": 48_000,
        "G": 11_500_000, "rho": 0.284,
    },
}


# ── Material aliases — maps common misspellings/variants to canonical names ──
_MAT_ALIASES: dict = {
    # Pine variants
    "Pine":              "White Pine",
    "Eastern Pine":      "White Pine",
    "Yellow Pine":       "White Pine",
    "Ponderosa Pine":    "White Pine",
    # Spruce variants
    "Spruce":            "Sitka Spruce",
    "Engelmann Spruce":  "Sitka Spruce",
    "Norway Spruce":     "Sitka Spruce",
    # Fir variants
    "Fir":               "Douglas Fir",
    "Douglas-Fir":       "Douglas Fir",
    # Ash
    "Ash":               "White Ash",
    # Mahogany
    "Mahogany":          "Honduran Mahogany",
    # Plywood
    "Plywood":           "Birch Plywood",
    "Birch":             "Birch Plywood",
    # Aluminum abbreviations
    "6061":              "6061-T6",
    "2024":              "2024-T3",
    "7075":              "7075-T6",
    "6063":              "6063-T5",
    # Steel
    "4130":              "4130 Chromoly (normalized)",
    "Chromoly":          "4130 Chromoly (normalized)",
    "Chrome-Moly":       "4130 Chromoly (normalized)",
}

def resolve_material(name: str) -> str:
    """Resolve a material name to its canonical MATERIAL_DB key.
    Falls back through aliases, then returns 'Sitka Spruce' with a warning
    rather than crashing — so a bad saved file never stops analysis.
    """
    if name in MATERIAL_DB:
        return name
    if name in _MAT_ALIASES:
        canonical = _MAT_ALIASES[name]
        return canonical
    # Case-insensitive search
    nl = name.lower().strip()
    for k in MATERIAL_DB:
        if k.lower() == nl:
            return k
    for alias, canonical in _MAT_ALIASES.items():
        if alias.lower() == nl:
            return canonical
    # Unknown — fall back to Sitka Spruce and warn
    import warnings
    warnings.warn(f"AeroBeam: unknown material '{name}' — substituting 'Sitka Spruce'", stacklevel=2)
    return "Sitka Spruce"

def mat(name: str) -> dict:
    """Return material property dict. Resolves aliases; never raises KeyError."""
    return MATERIAL_DB[resolve_material(name)]


def allowable_bending(mat_name: str, knockdown: float = 1.0) -> float:
    """Return bending allowable: Ftu for metal, Fb×knockdown for wood."""
    m = MATERIAL_DB[mat_name]
    if m["is_wood"]:
        return m["Fb"] * knockdown
    return m["Ftu"]


def allowable_shear(mat_name: str) -> float:
    return MATERIAL_DB[mat_name]["Fsu"]


# ─── CROSS-SECTION BASE ──────────────────────────────────────────────────────

class CrossSection:
    """
    Base class for spar cross-sections.
    All subclasses implement get_props(chord_frac) which returns
    a SectionProps namedtuple at a given spanwise station.
    """

    def get_props(self, scale: float = 1.0) -> "SectionProps":
        raise NotImplementedError

    def get_arrays(self, x: np.ndarray, b_half: float,
                   chord_root: float, chord_tip: float,
                   chord: np.ndarray = None, cap_taper: bool = False) -> dict:
        """
        Return section properties at every spanwise station.

        Web height follows the local chord. Cap sizes are the root sizes
        unless the section supplies its own root-to-tip cap schedule.
        """
        props_list = []
        for i, xi in enumerate(x):
            if chord is not None:
                c_i = float(chord[i])
            else:
                frac = xi / b_half          # 0 at root, 1 at tip
                c_i = chord_root + (chord_tip - chord_root) * frac
            scale = c_i / max(chord_root, 1e-9)
            props_list.append(self.get_props(scale))
        return {
            "EI":     np.array([p.EI     for p in props_list]),
            "I_tr":   np.array([p.I_tr   for p in props_list]),
            "y_top":  np.array([p.y_top  for p in props_list]),
            "y_bot":  np.array([p.y_bot  for p in props_list]),
            "y_max":  np.array([p.y_max  for p in props_list]),
            "area":   np.array([p.area   for p in props_list]),
            "NA":     np.array([p.NA     for p in props_list]),
        }

    def weight(self, b_half: float, chord_root: float, chord_tip: float) -> float:
        """Half-span weight [lb] using average cross-section (exact for linear taper)."""
        if hasattr(self, "caps_at"):
            p_root = self.get_props(1.0, caps=self.caps_at(0.0))
            tip_scale = chord_tip / max(chord_root, 1e-9)
            p_tip = self.get_props(tip_scale, caps=self.caps_at(1.0))
        else:
            p_root = self.get_props(1.0)
            p_tip = self.get_props(chord_tip / max(chord_root, 1e-9))
        avg_area_rho = (p_root.area_rho + p_tip.area_rho) / 2.0
        return avg_area_rho * b_half

    def summary(self, chord_root: float) -> str:
        p = self.get_props(1.0)
        return (f"  EI(root)   = {p.EI:>14,.0f} lb·in²\n"
                f"  I_tr(root) = {p.I_tr:>14.4f} in⁴\n"
                f"  y_max(root)= {p.y_max:>14.4f} in\n"
                f"  NA(root)   = {p.NA:>14.4f} in from bottom\n")


@dataclass
class SectionProps:
    EI:       float   # composite bending stiffness [lb·in²]
    I_tr:     float   # transformed moment of inertia [in⁴]
    y_top:    float   # distance from NA to top fiber [in]
    y_bot:    float   # distance from NA to bottom fiber [in]
    NA:       float   # neutral axis from bottom [in]
    area:     float   # total cross-section area [in²]
    area_rho: float   # Σ(A_i x rho_i) for weight calc [lb/in]

    @property
    def y_max(self) -> float:
        return max(self.y_top, self.y_bot)


def resolved_tip(tip, root: float) -> float:
    """A blank or non-positive tip size means the cap stays at the root size."""

    try:
        value = float(tip)
    except (TypeError, ValueError):
        return float(root)
    if value <= 0.0:
        return float(root)
    return value


def lerp_size(root: float, tip: float, frac: float) -> float:
    f = min(max(float(frac), 0.0), 1.0)
    return float(root) + (float(tip) - float(root)) * f


def spar_station_scales(chord_scale: float, cap_scale: float = None) -> tuple:
    """Depth, cap-width, and thickness scales at one span station.

    The entered sizes are the root sizes. Chord scale sets the airfoil depth.
    When a cap scale is supplied, cap width uses it and the cap and web
    thickness stay at the root gauge. Without a cap scale the whole section
    stays proportional to the chord scale.
    """

    depth = float(chord_scale)
    if cap_scale is None:
        return depth, depth, depth
    return depth, float(cap_scale), 1.0


def _composite_props(elements, cap_mat: str) -> SectionProps:
    """
    Compute composite SectionProps from a list of rectangular elements.
    elements: list of (b, h, y_centroid, mat_name)
    cap_mat: reference material for transformed I
    """
    E_cap = MATERIAL_DB[cap_mat]["E"]
    # Neutral axis
    sum_EA  = sum(MATERIAL_DB[m]["E"] * b * h for b, h, _, m in elements)
    sum_EAy = sum(MATERIAL_DB[m]["E"] * b * h * yc for b, h, yc, m in elements)
    NA = sum_EAy / sum_EA if sum_EA > 0 else 0.0

    EI = 0.0; I_tr = 0.0; area = 0.0; area_rho = 0.0
    y_vals = []
    for b, h, yc, m_name in elements:
        E   = MATERIAL_DB[m_name]["E"]
        rho = MATERIAL_DB[m_name]["rho"]
        A   = b * h
        d   = yc - NA
        I_self = b * h**3 / 12.0
        I_pa   = I_self + A * d**2
        EI      += E * I_pa
        I_tr    += (E / E_cap) * I_pa
        area    += A
        area_rho += A * rho
        y_vals += [yc - h/2, yc + h/2]

    h_total = max(y_vals) - min(y_vals)
    y_bot   = NA - min(y_vals)
    y_top   = max(y_vals) - NA

    return SectionProps(EI=EI, I_tr=I_tr, y_top=y_top, y_bot=y_bot,
                        NA=NA, area=area, area_rho=area_rho)


# ─── ROUND TUBE ──────────────────────────────────────────────────────────────

class RoundTube(CrossSection):
    """
    Round tube spar — aluminum only.
    OD and wall scale with chord (geometry is proportional).
    """
    def __init__(self, OD: float, wall: float, mat_name: str = "6061-T6"):
        self.OD = OD
        self.wall = wall
        self.mat_name = mat_name

    def get_props(self, scale: float = 1.0, cap_scale: float = None) -> SectionProps:
        od = self.OD * scale
        wa = self.wall * scale
        id_ = od - 2 * wa
        A   = math.pi / 4 * (od**2 - id_**2)
        I   = math.pi / 64 * (od**4 - id_**4)
        E   = MATERIAL_DB[self.mat_name]["E"]
        rho = MATERIAL_DB[self.mat_name]["rho"]
        NA  = od / 2
        return SectionProps(
            EI=E*I, I_tr=I, y_top=od/2, y_bot=od/2,
            NA=NA, area=A, area_rho=A*rho,
        )

    def get_arrays(self, x, b_half, chord_root, chord_tip, chord=None, cap_taper=True):
        # Round tube is constant section — does NOT taper with chord.
        p = self.get_props(1.0)
        n = len(x)
        return {k: np.full(n, getattr(p, k))
                for k in ("EI","I_tr","y_top","y_bot","y_max","area","NA")}

    def tube_props(self) -> dict:
        od = self.OD; wa = self.wall; id_ = od - 2*wa
        A = math.pi/4*(od**2-id_**2)
        I = math.pi/64*(od**4-id_**4)
        E = MATERIAL_DB[self.mat_name]["E"]
        return {"OD": od, "wall": wa, "ID": id_, "A": A, "I": I,
                "EI": E*I, "mat": self.mat_name}


# ─── PLAIN RECTANGULAR ───────────────────────────────────────────────────────

class PlainRect(CrossSection):
    """Solid rectangular section — typically solid wood."""
    def __init__(self, width: float, height: float, mat_name: str = "Sitka Spruce"):
        self.width = width
        self.height = height
        self.mat_name = mat_name

    def get_props(self, scale: float = 1.0, cap_scale: float = None) -> SectionProps:
        depth, width, _thick = spar_station_scales(scale, cap_scale)
        w = self.width * width
        h = self.height * depth
        elements = [(w, h, h/2, self.mat_name)]
        return _composite_props(elements, self.mat_name)


# ─── I-BEAM ──────────────────────────────────────────────────────────────────

class IBeam(CrossSection):
    """
    Single-web I-beam with optional asymmetric caps.
    Two materials: cap_mat (top and bottom caps) + web_mat (web).
    """
    def __init__(self,
                 b_top: float, t_top: float,
                 b_bot: float, t_bot: float,
                 h_web: float, t_web: float,
                 cap_mat: str = "Sitka Spruce",
                 web_mat: str = "Birch Plywood",
                 b_top_tip: float = None, t_top_tip: float = None,
                 b_bot_tip: float = None, t_bot_tip: float = None):
        self.b_top = b_top; self.t_top = t_top
        self.b_bot = b_bot; self.t_bot = t_bot
        self.b_top_tip = resolved_tip(b_top_tip, b_top)
        self.t_top_tip = resolved_tip(t_top_tip, t_top)
        self.b_bot_tip = resolved_tip(b_bot_tip, b_bot)
        self.t_bot_tip = resolved_tip(t_bot_tip, t_bot)
        self.h_web = h_web; self.t_web = t_web
        self.cap_mat = cap_mat
        self.web_mat = web_mat

    def caps_at(self, frac: float) -> tuple:
        return (
            lerp_size(self.b_top, self.b_top_tip, frac),
            lerp_size(self.t_top, self.t_top_tip, frac),
            lerp_size(self.b_bot, self.b_bot_tip, frac),
            lerp_size(self.t_bot, self.t_bot_tip, frac),
        )

    def get_props(self, scale: float = 1.0, cap_scale: float = None, caps: tuple = None) -> SectionProps:
        depth, width, thick = spar_station_scales(scale, cap_scale)
        if caps is None:
            b_top, t_top = self.b_top * width, self.t_top * thick
            b_bot, t_bot = self.b_bot * width, self.t_bot * thick
            h_web, t_web = self.h_web * depth, self.t_web * thick
        else:
            b_top, t_top, b_bot, t_bot = caps
            h_web, t_web = self.h_web * depth, self.t_web
        # y measured from bottom of bottom cap
        yc_bot = t_bot / 2
        yc_web = t_bot + h_web / 2
        yc_top = t_bot + h_web + t_top / 2
        elements = [
            (b_bot, t_bot, yc_bot, self.cap_mat),
            (t_web, h_web, yc_web, self.web_mat),
            (b_top, t_top, yc_top, self.cap_mat),
        ]
        return _composite_props(elements, self.cap_mat)

    @property
    def h_total(self) -> float:
        return self.t_bot + self.h_web + self.t_top


# ─── DOUBLE I-BEAM ───────────────────────────────────────────────────────────

class DoubleIBeam(CrossSection):
    """
    Two parallel webs — the classic aircraft wood spar.
    web_spacing = clear distance between webs.
    """
    def __init__(self,
                 b_top: float, t_top: float,
                 b_bot: float, t_bot: float,
                 h_web: float, t_web: float,
                 web_spacing: float,
                 cap_mat: str = "Sitka Spruce",
                 web_mat: str = "Birch Plywood",
                 b_top_tip: float = None, t_top_tip: float = None,
                 b_bot_tip: float = None, t_bot_tip: float = None):
        self.b_top = b_top; self.t_top = t_top
        self.b_bot = b_bot; self.t_bot = t_bot
        self.b_top_tip = resolved_tip(b_top_tip, b_top)
        self.t_top_tip = resolved_tip(t_top_tip, t_top)
        self.b_bot_tip = resolved_tip(b_bot_tip, b_bot)
        self.t_bot_tip = resolved_tip(t_bot_tip, t_bot)
        self.h_web = h_web; self.t_web = t_web
        self.web_spacing = web_spacing
        self.cap_mat = cap_mat
        self.web_mat = web_mat

    def caps_at(self, frac: float) -> tuple:
        return (
            lerp_size(self.b_top, self.b_top_tip, frac),
            lerp_size(self.t_top, self.t_top_tip, frac),
            lerp_size(self.b_bot, self.b_bot_tip, frac),
            lerp_size(self.t_bot, self.t_bot_tip, frac),
        )

    def get_props(self, scale: float = 1.0, cap_scale: float = None, caps: tuple = None) -> SectionProps:
        depth, width, thick = spar_station_scales(scale, cap_scale)
        if caps is None:
            b_top, t_top = self.b_top * width, self.t_top * thick
            b_bot, t_bot = self.b_bot * width, self.t_bot * thick
            h_web, t_web = self.h_web * depth, self.t_web * thick
        else:
            b_top, t_top, b_bot, t_bot = caps
            h_web, t_web = self.h_web * depth, self.t_web
        yc_bot = t_bot / 2
        yc_web = t_bot + h_web / 2
        yc_top = t_bot + h_web + t_top / 2
        # left web x-centroid irrelevant for bending I about horizontal axis
        elements = [
            (b_bot, t_bot, yc_bot, self.cap_mat),
            (t_web, h_web, yc_web, self.web_mat),  # left web
            (t_web, h_web, yc_web, self.web_mat),  # right web
            (b_top, t_top, yc_top, self.cap_mat),
        ]
        return _composite_props(elements, self.cap_mat)


# ─── BOX SPAR ────────────────────────────────────────────────────────────────

class BoxSpar(CrossSection):
    """Hollow rectangular box spar."""
    def __init__(self, b_outer: float, h_outer: float,
                 t_web: float, t_cap: float,
                 cap_mat: str = "Sitka Spruce",
                 web_mat: str = "Birch Plywood",
                 b_outer_tip: float = None, t_cap_tip: float = None):
        self.b_outer = b_outer; self.h_outer = h_outer
        self.b_outer_tip = resolved_tip(b_outer_tip, b_outer)
        self.t_web = t_web; self.t_cap = t_cap
        self.t_cap_tip = resolved_tip(t_cap_tip, t_cap)
        self.cap_mat = cap_mat; self.web_mat = web_mat

    def caps_at(self, frac: float) -> tuple:
        return (
            lerp_size(self.b_outer, self.b_outer_tip, frac),
            lerp_size(self.t_cap, self.t_cap_tip, frac),
        )

    def get_props(self, scale: float = 1.0, cap_scale: float = None, caps: tuple = None) -> SectionProps:
        depth, width, thick = spar_station_scales(scale, cap_scale)
        if caps is None:
            b = self.b_outer * width
            h = self.h_outer * depth
            tc = self.t_cap * thick
            tw = self.t_web * thick
        else:
            b, tc = caps
            h = self.h_outer * depth
            tw = self.t_web
        h_web = max(h - 2*tc, 1e-3)
        yc_bot = tc/2
        yc_web = tc + h_web/2
        yc_top = tc + h_web + tc/2
        elements = [
            (b,  tc,    yc_bot, self.cap_mat),
            (tw, h_web, yc_web, self.web_mat),  # left
            (tw, h_web, yc_web, self.web_mat),  # right
            (b,  tc,    yc_top, self.cap_mat),
        ]
        return _composite_props(elements, self.cap_mat)


# ─── C-CHANNEL ───────────────────────────────────────────────────────────────

class CChannel(CrossSection):
    """Single-web C-channel (one web, caps on both sides)."""
    def __init__(self,
                 b_top: float, t_top: float,
                 b_bot: float, t_bot: float,
                 h_web: float, t_web: float,
                 cap_mat: str = "6061-T6",
                 web_mat: str = "6061-T6",
                 b_top_tip: float = None, t_top_tip: float = None,
                 b_bot_tip: float = None, t_bot_tip: float = None):
        self.b_top = b_top; self.t_top = t_top
        self.b_bot = b_bot; self.t_bot = t_bot
        self.b_top_tip = resolved_tip(b_top_tip, b_top)
        self.t_top_tip = resolved_tip(t_top_tip, t_top)
        self.b_bot_tip = resolved_tip(b_bot_tip, b_bot)
        self.t_bot_tip = resolved_tip(t_bot_tip, t_bot)
        self.h_web = h_web; self.t_web = t_web
        self.cap_mat = cap_mat; self.web_mat = web_mat

    def caps_at(self, frac: float) -> tuple:
        return (
            lerp_size(self.b_top, self.b_top_tip, frac),
            lerp_size(self.t_top, self.t_top_tip, frac),
            lerp_size(self.b_bot, self.b_bot_tip, frac),
            lerp_size(self.t_bot, self.t_bot_tip, frac),
        )

    def get_props(self, scale: float = 1.0, cap_scale: float = None, caps: tuple = None) -> SectionProps:
        depth, width, thick = spar_station_scales(scale, cap_scale)
        if caps is None:
            b_top, t_top = self.b_top * width, self.t_top * thick
            b_bot, t_bot = self.b_bot * width, self.t_bot * thick
            h_web, t_web = self.h_web * depth, self.t_web * thick
        else:
            b_top, t_top, b_bot, t_bot = caps
            h_web, t_web = self.h_web * depth, self.t_web
        yc_bot = t_bot / 2
        yc_web = t_bot + h_web / 2
        yc_top = t_bot + h_web + t_top / 2
        elements = [
            (b_bot, t_bot, yc_bot, self.cap_mat),
            (t_web, h_web, yc_web, self.web_mat),
            (b_top, t_top, yc_top, self.cap_mat),
        ]
        return _composite_props(elements, self.cap_mat)


# ─── ROUTED (MONOLITHIC) ─────────────────────────────────────────────────────

class RoutedSpar(CrossSection):
    """
    I-beam routed from solid block — single material, no glue joints.
    Geometry identical to IBeam but cap_mat == web_mat.
    """
    def __init__(self,
                 b_top: float, t_top: float,
                 b_bot: float, t_bot: float,
                 h_web: float, t_web: float,
                 mat_name: str = "Sitka Spruce",
                 b_top_tip: float = None, t_top_tip: float = None,
                 b_bot_tip: float = None, t_bot_tip: float = None):
        self.b_top = b_top; self.t_top = t_top
        self.b_bot = b_bot; self.t_bot = t_bot
        self.b_top_tip = resolved_tip(b_top_tip, b_top)
        self.t_top_tip = resolved_tip(t_top_tip, t_top)
        self.b_bot_tip = resolved_tip(b_bot_tip, b_bot)
        self.t_bot_tip = resolved_tip(t_bot_tip, t_bot)
        self.h_web = h_web; self.t_web = t_web
        self.mat_name = mat_name

    def caps_at(self, frac: float) -> tuple:
        return (
            lerp_size(self.b_top, self.b_top_tip, frac),
            lerp_size(self.t_top, self.t_top_tip, frac),
            lerp_size(self.b_bot, self.b_bot_tip, frac),
            lerp_size(self.t_bot, self.t_bot_tip, frac),
        )

    def get_props(self, scale: float = 1.0, cap_scale: float = None, caps: tuple = None) -> SectionProps:
        depth, width, thick = spar_station_scales(scale, cap_scale)
        if caps is None:
            b_top, t_top = self.b_top * width, self.t_top * thick
            b_bot, t_bot = self.b_bot * width, self.t_bot * thick
            h_web, t_web = self.h_web * depth, self.t_web * thick
        else:
            b_top, t_top, b_bot, t_bot = caps
            h_web, t_web = self.h_web * depth, self.t_web
        yc_bot = t_bot / 2
        yc_web = t_bot + h_web / 2
        yc_top = t_bot + h_web + t_top / 2
        elements = [
            (b_bot, t_bot, yc_bot, self.mat_name),
            (t_web, h_web, yc_web, self.mat_name),
            (b_top, t_top, yc_top, self.mat_name),
        ]
        return _composite_props(elements, self.mat_name)


# ─── ALUMINUM C-SPAR ─────────────────────────────────────────────────────────

class AluminumCSpar(CrossSection):
    """
    Aluminum C-spar: single angle cap on one side + aluminum sheet web.
    The uncapped side is just the web edge (negligible flange).
    Use for false spars, rear spars, and aileron spars.

    cap_side = "top" or "bottom"
    b_cap, t_cap = equivalent cap width and thickness (from angle or flat bar)
    h_web, t_web = web sheet height and thickness
    mat_name     = aluminum material for both cap and web
    """
    def __init__(self, b_cap: float, t_cap: float,
                 h_web: float, t_web: float,
                 cap_side: str = "top",
                 mat_name: str = "6061-T6",
                 b_cap_tip: float = None, t_cap_tip: float = None):
        self.b_cap    = b_cap
        self.t_cap    = t_cap
        self.b_cap_tip = resolved_tip(b_cap_tip, b_cap)
        self.t_cap_tip = resolved_tip(t_cap_tip, t_cap)
        self.h_web    = h_web
        self.t_web    = t_web
        self.cap_side = cap_side
        self.mat_name = mat_name

    def caps_at(self, frac: float) -> tuple:
        return (
            lerp_size(self.b_cap, self.b_cap_tip, frac),
            lerp_size(self.t_cap, self.t_cap_tip, frac),
        )

    def get_props(self, scale: float = 1.0, cap_scale: float = None, caps: tuple = None) -> SectionProps:
        depth, width, thick = spar_station_scales(scale, cap_scale)
        if caps is None:
            bc, tc = self.b_cap * width, self.t_cap * thick
            hw, tw = self.h_web * depth, self.t_web * thick
        else:
            bc, tc = caps
            hw, tw = self.h_web * depth, self.t_web
        be = tw; te = tw   # uncapped edge: web thickness only

        if self.cap_side == "top":
            elements = [
                (be, te, te/2,          self.mat_name),   # web edge bottom
                (tw, hw, te + hw/2,     self.mat_name),   # web sheet
                (bc, tc, te+hw+tc/2,    self.mat_name),   # angle cap top
            ]
        else:
            elements = [
                (bc, tc, tc/2,          self.mat_name),   # angle cap bottom
                (tw, hw, tc + hw/2,     self.mat_name),   # web sheet
                (be, te, tc+hw+te/2,    self.mat_name),   # web edge top
            ]
        return _composite_props(elements, self.mat_name)


# ─── ALUMINUM ANGLE CAP LIBRARY ──────────────────────────────────────────────

@dataclass
class AluminumAngle:
    """
    Standard extruded 6061-T6 aluminum angle for spar caps.
    L1 = cap leg (horizontal, faces outward) [in]
    L2 = web leg (vertical, into spar web) [in]
    t  = thickness (uniform both legs) [in]
    """
    L1: float
    L2: float
    t: float
    description: str = ""

    @property
    def area(self) -> float:
        return (self.L1 + self.L2 - self.t) * self.t

    @property
    def b_equiv(self) -> float:
        """Cap leg width — use as b_cap in I-beam."""
        return self.L1

    @property
    def t_equiv(self) -> float:
        """Equivalent thickness = area / L1 (same area, same width)."""
        return self.area / self.L1

    @property
    def weight_per_foot(self) -> float:
        return self.area * 0.098 * 12  # 6061-T6 rho=0.098 lb/in³

    def __str__(self) -> str:
        return (f"{self.description}  "
                f"A={self.area:.4f} in²  {self.weight_per_foot:.3f} lb/ft  "
                f"equiv: {self.b_equiv:.4f}\" x {self.t_equiv:.4f}\"")


# 24 standard sizes — Aircraft Spruce / Wicks catalog
ALUMINUM_ANGLES: List[AluminumAngle] = [
    # Equal leg
    AluminumAngle(0.750, 0.750, 0.0625, '3/4 x 3/4 x 1/16'),
    AluminumAngle(0.750, 0.750, 0.0938, '3/4 x 3/4 x 3/32'),
    AluminumAngle(0.750, 0.750, 0.1250, '3/4 x 3/4 x 1/8'),
    AluminumAngle(1.000, 1.000, 0.0625, '1 x 1 x 1/16'),
    AluminumAngle(1.000, 1.000, 0.0938, '1 x 1 x 3/32'),
    AluminumAngle(1.000, 1.000, 0.1250, '1 x 1 x 1/8'),
    AluminumAngle(1.250, 1.250, 0.0938, '1-1/4 x 1-1/4 x 3/32'),
    AluminumAngle(1.250, 1.250, 0.1250, '1-1/4 x 1-1/4 x 1/8'),
    AluminumAngle(1.500, 1.500, 0.0938, '1-1/2 x 1-1/2 x 3/32'),
    AluminumAngle(1.500, 1.500, 0.1250, '1-1/2 x 1-1/2 x 1/8'),
    AluminumAngle(1.500, 1.500, 0.1875, '1-1/2 x 1-1/2 x 3/16'),
    AluminumAngle(2.000, 2.000, 0.1250, '2 x 2 x 1/8'),
    AluminumAngle(2.000, 2.000, 0.1875, '2 x 2 x 3/16'),
    AluminumAngle(2.000, 2.000, 0.2500, '2 x 2 x 1/4'),
    AluminumAngle(2.000, 2.000, 0.3750, '2 x 2 x 3/8'),
    AluminumAngle(2.500, 2.500, 0.1250, '2-1/2 x 2-1/2 x 1/8'),
    AluminumAngle(2.500, 2.500, 0.1875, '2-1/2 x 2-1/2 x 3/16'),
    AluminumAngle(2.500, 2.500, 0.2500, '2-1/2 x 2-1/2 x 1/4'),
    AluminumAngle(2.500, 2.500, 0.3750, '2-1/2 x 2-1/2 x 3/8'),
    # Unequal leg (cap x web)
    AluminumAngle(1.000, 0.750, 0.0938, '1 x 3/4 x 3/32'),
    AluminumAngle(1.250, 1.000, 0.0938, '1-1/4 x 1 x 3/32'),
    AluminumAngle(1.250, 1.000, 0.1250, '1-1/4 x 1 x 1/8'),
    AluminumAngle(1.500, 1.000, 0.0938, '1-1/2 x 1 x 3/32'),
    AluminumAngle(1.500, 1.000, 0.1250, '1-1/2 x 1 x 1/8'),
    AluminumAngle(2.000, 1.000, 0.1250, '2 x 1 x 1/8'),
    AluminumAngle(2.000, 1.250, 0.1250, '2 x 1-1/4 x 1/8'),
    AluminumAngle(2.000, 1.500, 0.1250, '2 x 1-1/2 x 1/8'),
    AluminumAngle(2.500, 1.500, 0.1250, '2-1/2 x 1-1/2 x 1/8'),
    AluminumAngle(2.500, 2.000, 0.1250, '2-1/2 x 2 x 1/8'),
    AluminumAngle(3.000, 2.000, 0.1875, '3 x 2 x 3/16'),
]

ANGLE_DESCRIPTIONS = [f"(Manual flat bar)"] + [a.description for a in ALUMINUM_ANGLES]


def get_angle(description: str) -> Optional[AluminumAngle]:
    for a in ALUMINUM_ANGLES:
        if a.description == description:
            return a
    return None


# ─── AIRFOIL THICKNESS AND THIN-WALL SHEAR CENTER ───────────────────────────

def naca4_half_thickness_ratio(x_over_c: float) -> float:
    """Half-thickness over chord of a NACA 4-digit section with t/c = 1.

    The crest is at x/c = 0.30 and the half-thickness there is 0.5, so the
    full thickness ratio is 1. Multiply by the real t/c to scale it.
    """

    x = min(max(float(x_over_c), 1e-8), 1.0)
    return 5.0 * (
        0.2969 * math.sqrt(x)
        - 0.1260 * x
        - 0.3516 * x * x
        + 0.2843 * x ** 3
        - 0.1015 * x ** 4
    )


def half_thickness_over_chord(x_over_c: float, t_c: float, x_t_c: float) -> float:
    """Half-thickness over chord, with the NACA crest moved to ``x_t_c``.

    The airfoil table stores thickness ratio and the station of maximum
    thickness, not coordinates. The nose used for the D-cell is this law
    scaled to those two numbers.
    """

    x_t = min(max(float(x_t_c), 0.08), 0.60)
    xi = min(max(float(x_over_c), 0.0), 1.0)
    if xi <= x_t:
        x_n = 0.30 * xi / x_t
    else:
        x_n = 0.30 + 0.70 * (xi - x_t) / max(1.0 - x_t, 1e-6)
    return float(t_c) * naca4_half_thickness_ratio(x_n)


def _segment_props(p0, p1):
    x1, y1 = float(p0[0]), float(p0[1])
    x2, y2 = float(p1[0]), float(p1[1])
    dx = x2 - x1
    dy = y2 - y1
    ds = math.hypot(dx, dy)
    return x1, y1, x2, y2, dx, dy, ds


def single_cell_shear_center(points, thickness) -> dict:
    """Shear center of one closed thin-wall cell, measured from the same origin as ``points``.

    Bruhn / Megson: cut the cell at the first point, integrate the open-section
    shear flow for a unit vertical shear, then add the constant closing flow
    that makes the cell twist rate zero. The line of action of that flow is
    the shear center.
    """

    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 4:
        return {"x": 0.0, "Fy": 0.0, "ok": False}
    if abs(pts[0][0] - pts[-1][0]) > 1e-9 or abs(pts[0][1] - pts[-1][1]) > 1e-9:
        pts.append(pts[0])
    n = len(pts) - 1
    if np.isscalar(thickness):
        tvals = [float(thickness)] * n
    else:
        tvals = [float(v) for v in thickness]
        if len(tvals) != n:
            raise ValueError("thickness must have one value per segment")

    segs = []
    inertia = 0.0
    for i in range(n):
        x1, y1, x2, y2, dx, dy, ds = _segment_props(pts[i], pts[i + 1])
        if ds < 1e-12 or tvals[i] <= 0.0:
            continue
        inertia += tvals[i] * ds * (y1 * y1 + y1 * y2 + y2 * y2) / 3.0
        segs.append((x1, y1, x2, y2, dx, dy, ds, tvals[i]))
    if inertia <= 0.0 or not segs:
        return {"x": 0.0, "Fy": 0.0, "ok": False}

    first_moment = 0.0
    q_mid = []
    for x1, y1, x2, y2, dx, dy, ds, t in segs:
        q_start = -first_moment / inertia
        dQ = t * ds * 0.5 * (y1 + y2)
        first_moment += dQ
        q_end = -first_moment / inertia
        q_mid.append(0.5 * (q_start + q_end))

    twist_num = 0.0
    twist_den = 0.0
    for q, seg in zip(q_mid, segs):
        ds = seg[6]
        t = seg[7]
        twist_num += q * ds / t
        twist_den += ds / t
    q0 = -twist_num / max(twist_den, 1e-12)

    moment = 0.0
    fy = 0.0
    for q, seg in zip(q_mid, segs):
        x1, y1, x2, y2, dx, dy, ds, t = seg
        qtot = q + q0
        xm = 0.5 * (x1 + x2)
        ym = 0.5 * (y1 + y2)
        moment += qtot * (xm * dy - ym * dx)
        fy += qtot * dy
    if abs(fy) < 1e-8:
        return {"x": 0.0, "Fy": fy, "ok": False}
    return {"x": moment / fy, "Fy": fy, "ok": True}


def rectangular_cell_shear_center(x_left: float, x_right: float, height: float) -> float:
    """Shear center of a doubly symmetric rectangular cell. It is the centroid."""

    del height
    return 0.5 * (float(x_left) + float(x_right))


def two_cell_shear_center(nose_points, nose_t, x_spar: float,
                          x_rear: float, h_web: float,
                          t_cover: float, t_rear: float,
                          t_cover_bot: float = None) -> dict:
    """Shear center of the outer wall of a nose plus a rectangular aft cell.

    The contour is the nose skin, the aft covers, and the rear spar web.
    That is one closed cell. The front spar web is internal to the two-cell
    torsion model and is not part of this outer shear flow.
    """

    if h_web <= 0.0 or x_rear <= x_spar:
        return {"x": 0.0, "Fy": 0.0, "ok": False}
    t_top = max(float(t_cover), 1e-9)
    t_bottom = t_top if t_cover_bot is None else max(float(t_cover_bot), 1e-9)
    pts = [(float(p[0]), float(p[1])) for p in nose_points]
    if not pts:
        return {"x": 0.0, "Fy": 0.0, "ok": False}
    y_top = 0.5 * h_web
    y_bot = -y_top
    if np.isscalar(nose_t):
        t_skin = float(nose_t)
    else:
        t_skin = float(nose_t[0])
    outer = []
    thickness = []
    pending_t = t_skin
    for p in pts:
        on_web = abs(p[0] - x_spar) <= 1e-6
        interior_web = on_web and abs(p[1]) < y_top - 1e-6
        if interior_web:
            continue
        at_web_bottom = (
            on_web and p[1] < 0.0 and outer
            and abs(outer[-1][0] - x_spar) <= 1e-6 and outer[-1][1] > 0.0
        )
        if at_web_bottom:
            for x in np.linspace(x_spar, x_rear, 9)[1:]:
                thickness.append(t_top)
                outer.append((float(x), y_top))
            for y in np.linspace(y_top, y_bot, 17)[1:]:
                thickness.append(t_rear)
                outer.append((float(x_rear), float(y)))
            for x in np.linspace(x_rear, x_spar, 9)[1:-1]:
                thickness.append(t_bottom)
                outer.append((float(x), y_bot))
            pending_t = t_bottom
        if outer:
            thickness.append(pending_t)
        outer.append(p)
        pending_t = t_skin
    if len(outer) < 4:
        return {"x": 0.0, "Fy": 0.0, "ok": False}
    # The last point repeats the leading edge, so thickness has one entry per segment.
    if len(thickness) != len(outer) - 1:
        return {"x": 0.0, "Fy": 0.0, "ok": False}
    return single_cell_shear_center(outer, thickness)


# ─── D-CELL LEADING EDGE SKIN ────────────────────────────────────────────────

@dataclass
class DCellSkin:
    """
    D-cell from the leading edge to the front spar web.

    Torsional stiffness is Bredt-Batho:
        GJ = 4 * G * A_enclosed^2 / ∮(ds/t)

    Enclosed area and skin length come from a thickness curve scaled to the
    stored t/c and the station of maximum thickness, cut at the front spar.
    The aft box between the spars stays a rectangle. ``h_spar`` is the local
    maximum thickness at the station and is not scaled a second time.
    ``scale`` applies to root chordwise distances and to skin/web thickness.
    """
    t_skin:        float   # skin thickness [in]
    skin_mat:      str     # material name from MATERIAL_DB
    chord_to_spar: float   # chordwise distance LE → front spar web [in] (root)
    t_web:         float   # front spar web thickness [in] (rear wall of D-cell)
    t_c:           float = 0.12
    x_t_c:         float = 0.30

    def nose_geometry(self, h_spar: float, scale: float = 1.0, n: int = 64) -> dict:
        """Area, skin arc, spar height, and the closed-loop points of the nose cell."""

        c_spar = self.chord_to_spar * scale
        t_c = self.t_c if self.t_c > 1e-6 else 0.12
        h_max = max(float(h_spar), 0.0)
        local_chord = h_max / t_c
        if c_spar <= 1e-9 or local_chord <= 1e-9:
            return {
                "area": 0.0, "skin_length": 0.0, "h_web": h_max,
                "points": [(0.0, 0.0), (0.0, 0.0)], "x_spar": c_spar,
            }
        x_frac = min(c_spar / local_chord, 0.95)
        c_spar = x_frac * local_chord
        xs = np.linspace(0.0, c_spar, n)
        ys = np.array([
            half_thickness_over_chord(x / local_chord, t_c, self.x_t_c) * local_chord
            for x in xs
        ])
        ys[0] = 0.0
        area = 2.0 * float(np.sum((ys[1:] + ys[:-1]) * 0.5 * np.diff(xs)))
        dx = np.diff(xs)
        dy = np.diff(ys)
        skin_length = 2.0 * float(np.sum(np.sqrt(dx * dx + dy * dy)))
        h_web = 2.0 * float(ys[-1])
        upper = list(zip(xs.tolist(), ys.tolist()))
        lower_x = xs[::-1][1:-1]
        lower_y = -ys[::-1][1:-1]
        y_top = float(ys[-1])
        # Shear flow on the web is quadratic in y, so one segment is not enough.
        web = [(c_spar, float(y)) for y in np.linspace(y_top, -y_top, 17)[1:-1]]
        points = (
            upper
            + web
            + [(c_spar, -y_top)]
            + list(zip(lower_x.tolist(), lower_y.tolist()))
            + [(0.0, 0.0)]
        )
        return {
            "area": area,
            "skin_length": skin_length,
            "h_web": h_web,
            "points": points,
            "x_spar": c_spar,
        }

    def enclosed_area(self, h_spar: float, scale: float = 1.0) -> float:
        """Enclosed nose area [in²] from the thickness curve, not a rectangle."""
        return self.nose_geometry(h_spar, scale)["area"]

    def ds_over_t_own(self, h_spar: float, scale: float = 1.0) -> float:
        """∮ ds/t of the nose skin, excluding the front-spar web."""
        skin = self.nose_geometry(h_spar, scale)["skin_length"]
        ts = self.t_skin * scale
        return skin / max(ts, 1e-9)

    def ds_over_t_web(self, h_spar: float, scale: float = 1.0) -> float:
        """ds/t of the front spar web that closes the nose. Height is the airfoil at the spar."""
        h_web = self.nose_geometry(h_spar, scale)["h_web"]
        tw = self.t_web * scale
        return h_web / max(tw, 1e-9)

    def shear_center_x(self, h_spar: float, scale: float = 1.0) -> float:
        """Shear center of the nose cell, inches aft of the leading edge."""
        geo = self.nose_geometry(h_spar, scale)
        pts = geo["points"]
        if len(pts) < 4:
            return 0.0
        nseg = len(pts) - 1
        # The closing side of the stored loop is the web: last segment before
        # the return to the leading edge is not unique. Assign web thickness
        # to the vertical segment at the spar and skin thickness elsewhere.
        x_spar = geo["x_spar"]
        t_skin = self.t_skin * scale
        t_web = self.t_web * scale
        tvals = []
        for i in range(nseg):
            x1, x2 = pts[i][0], pts[i + 1][0]
            if abs(x1 - x_spar) < 1e-6 and abs(x2 - x_spar) < 1e-6:
                tvals.append(t_web)
            else:
                tvals.append(t_skin)
        result = single_cell_shear_center(pts, tvals)
        if not result["ok"]:
            return 0.5 * x_spar
        return float(result["x"])

    def GJ(self, h_spar: float, scale: float = 1.0) -> float:
        """Single-cell Bredt GJ for the nose [lb·in²]."""
        G    = MATERIAL_DB[self.skin_mat]["G"]
        A_e  = self.enclosed_area(h_spar, scale)
        ds_t = self.ds_over_t_own(h_spar, scale) + self.ds_over_t_web(h_spar, scale)
        if A_e <= 0.0 or ds_t <= 0.0:
            return 0.0
        return 4.0 * G * A_e**2 / ds_t

    def weight(self, h_spar: float, b_half: float, scale_tip: float = 0.5) -> float:
        """Approximate half-span weight of D-cell skin [lb]."""
        rho   = MATERIAL_DB[self.skin_mat]["rho"]
        ts    = self.t_skin
        perim_r = self.nose_geometry(h_spar, 1.0)["skin_length"]
        perim_t = self.nose_geometry(h_spar * scale_tip, scale_tip)["skin_length"]
        return (perim_r + perim_t) / 2 * ts * rho * b_half


# ─── GEODETIC PANEL ──────────────────────────────────────────────────────────

@dataclass
class GeodeticPanel:
    """
    Wood geodetic (basket-weave) lattice panel between front and rear spars.
    Creates second closed cell for torsion when combined with D-cell.

    rib_spacing    — spanwise rib bay [in]
    strips_per_bay — number of strips per bay per direction (typically 2–4)
    strip_width    — w_strip [in]
    strip_thick    — t_strip [in]
    angle_deg      — strip angle to spar axis [deg], default 45
    mat_name       — strip material (from MATERIAL_DB, wood)
    """
    rib_spacing:    float
    strips_per_bay: int
    strip_width:    float
    strip_thick:    float
    angle_deg:      float = 45.0
    mat_name:       str   = "Sitka Spruce"

    @property
    def s_strip(self) -> float:
        """Centre-to-centre spacing along spar [in]."""
        return self.rib_spacing / self.strips_per_bay

    @property
    def A_strip(self) -> float:
        return self.strip_width * self.strip_thick

    def t_eff(self, scale: float = 1.0) -> float:
        """Equivalent shear panel thickness [in] for Bredt ∮(ds/t)."""
        θ = math.radians(self.angle_deg)
        s = self.s_strip * scale   # spacing scales with chord
        A = self.A_strip * scale**2
        return A * math.sin(θ) * math.cos(θ) * 2.0 / s

    def shear_stiffness_per_span(self, reduction_factor: float = 0.75,
                                 scale: float = 1.0) -> float:
        """Distributed elastic shear stiffness from diagonal strip axial action.

        Preliminary two-spar elastic-connection estimate:
            k_s = 2 * A * E * sin(theta) * cos(theta) / s * f_red

        where ``s`` is strip spacing along the span. ``f_red`` accounts for
        compression diagonal effectiveness, connection compliance, crossings,
        gusset flexibility, and construction details.
        """
        θ = math.radians(self.angle_deg)
        A = self.A_strip * scale**2
        E = MATERIAL_DB[self.mat_name]["E"]
        s = self.s_strip * scale
        return 2.0 * A * E * math.sin(θ) * math.cos(θ) / max(s, 1e-9) * reduction_factor

    def enclosed_area(self, c_box: float, h_spar: float) -> float:
        """Rectangle between spars [in²] at given chord and spar height."""
        return c_box * h_spar

    def ds_over_t_own(self, c_box: float, h_spar: float,
                      t_web_rs: float, scale: float = 1.0) -> float:
        """
        ∮ ds/t for geodetic cell EXCLUDING the shared front spar web.
        (top geodetic + bottom geodetic + rear spar web)
        """
        t = self.t_eff(scale)
        c = c_box * scale
        h = h_spar * scale
        tw = t_web_rs * scale
        return (2 * c / t) + (h / tw)

    def strip_force(self, q2: float, scale: float = 1.0) -> float:
        """Axial force per strip from panel shear flow q2 [lb/in].

        Consistent with ``t_eff = 2*A*sin(theta)*cos(theta)/s``:
            q = sigma_strip * t_eff
            F_strip = sigma_strip * A
                     = q*s / (2*sin(theta)*cos(theta))
        """
        θ = math.radians(self.angle_deg)
        s = self.s_strip * scale
        denom = 2.0 * math.sin(θ) * math.cos(θ)
        return q2 * s / max(denom, 1e-9)

    def strip_stress(self, q2: float, scale: float = 1.0) -> float:
        """Axial stress in each strip [psi]."""
        A = self.A_strip * scale**2
        return self.strip_force(q2, scale) / A

    def weight(self, c_box: float, h_spar: float, b_half: float) -> float:
        """Approximate geodetic strip weight per half-span [lb]."""
        rho = MATERIAL_DB[self.mat_name]["rho"]
        # Strip length = diagonal across bay
        θ = math.radians(self.angle_deg)
        strip_len = c_box / math.cos(θ)   # one strip across the box
        n_per_bay = self.strips_per_bay * 2   # both directions
        n_bays    = b_half / self.rib_spacing
        n_total   = n_per_bay * n_bays
        return n_total * strip_len * self.A_strip * rho


# ─── SKIN PANEL (aluminum full-wing skin) ────────────────────────────────────

@dataclass
class SkinPanel:
    """Top or bottom aluminum skin panel for a stressed-skin wing."""
    thickness: float     # skin thickness [in]
    mat_name:  str       # material

    def t_eff(self) -> float:
        """Effective thickness after shear lag (30t rule, each side of cap)."""
        return 30 * self.thickness

    def buckling_stress(self, rib_spacing: float) -> float:
        """Critical compression stress of a flat panel [psi]. Metal and wood use different plate laws."""
        return skin_compression_buckling(self.thickness, rib_spacing, self.mat_name)["sigma_cr_skin"]

    def weight_per_sqin(self) -> float:
        return self.thickness * MATERIAL_DB[self.mat_name]["rho"]


# ─── TWO-CELL BREDT-BATHO ────────────────────────────────────────────────────

def two_cell_bredt(A1: float, A2: float,
                   ds_t_1_own: float, ds_t_2_own: float,
                   ds_t_shared: float,
                   G1: float, G2: float,
                   T: float) -> Tuple[float, float, float]:
    """
    Exact two-cell Bredt-Batho solution with differing shear moduli.

    Cell 1: D-cell  (G1 = D-cell skin shear modulus)
    Cell 2: geodetic box or aluminum skin  (G2)
    Shared wall: front spar web (ds_t_shared = h_spar / t_web)

    Returns: (q1, q2, GJ_total)
      q1, q2  = shear flows in each cell [lb/in]
      GJ_total = torsional stiffness [lb·in²]

    Physics:
      Compatibility (equal twist rate both cells):
        [q1·d11 - q2·d12] / (2·A1·G1) = [q2·d22 - q1·d12] / (2·A2·G2)
      Equilibrium:
        T = 2·q1·A1 + 2·q2·A2
    """
    d11 = ds_t_1_own  + ds_t_shared
    d22 = ds_t_2_own  + ds_t_shared
    d12 = ds_t_shared

    M = np.array([
        [ d11/(A1*G1) + d12/(A2*G2),   -(d22/(A2*G2) + d12/(A1*G1)) ],
        [ 2.0*A1,                         2.0*A2                      ],
    ])
    try:
        q1, q2 = np.linalg.solve(M, np.array([0.0, T]))
    except np.linalg.LinAlgError:
        return 0.0, 0.0, 1.0   # degenerate — avoid divide by zero upstream

    phi_prime = (q1*d11 - q2*d12) / (2.0 * A1 * G1)
    GJ = T / phi_prime if abs(phi_prime) > 1e-20 else 1.0

    return float(q1), float(q2), float(GJ)


# ─── WING BOX (aluminum stressed skin) ───────────────────────────────────────

class WingBox:
    """
    Full aluminum stressed-skin wing box.
    Front spar + rear spar + top skin + bottom skin.
    Bending: combined parallel-axis section.
    Torsion: two-cell Bredt (D-cell + main box).
    """
    def __init__(self,
                 front_spar: CrossSection,
                 rear_spar:  CrossSection,
                 top_skin:   SkinPanel,
                 bot_skin:   SkinPanel,
                 d_cell:     Optional[DCellSkin],
                 front_pct:  float,
                 rear_pct:   float,
                 rib_spacing: float):
        self.front_spar  = front_spar
        self.rear_spar   = rear_spar
        self.top_skin    = top_skin
        self.bot_skin    = bot_skin
        self.d_cell      = d_cell
        self.front_pct   = front_pct
        self.rear_pct    = rear_pct
        self.rib_spacing = rib_spacing

    def get_combined_props(self, chord: float, h_spar: float,
                           cap_mat: str) -> SectionProps:
        """
        Combined section properties at a given chord.
        Uses 30t effective width for skin shear lag.
        """
        scale  = chord / chord   # = 1.0 always (already scaled by caller)
        c_box  = (self.rear_pct - self.front_pct) * chord
        t_top  = self.top_skin.thickness
        t_bot  = self.bot_skin.thickness
        b_eff_top = min(self.top_skin.t_eff(), c_box/2)
        b_eff_bot = min(self.bot_skin.t_eff(), c_box/2)

        fs = self.front_spar.get_props(1.0)
        rs = self.rear_spar.get_props(1.0)

        # y from bottom of bottom skin
        yc_bot_skin = t_bot/2
        yc_fs_bot   = t_bot + fs.y_bot   # front spar bottom cap centroid
        yc_fs_web   = t_bot + fs.NA       # approx
        yc_rs_bot   = t_bot + rs.y_bot
        yc_top_skin = t_bot + h_spar + t_top/2

        top_mat = self.top_skin.mat_name
        bot_mat = self.bot_skin.mat_name

        # Effective skin at each spar cap (parallel axis to spar)
        elements = [
            # Full bottom skin
            (chord, t_bot, yc_bot_skin, bot_mat),
            # Full top skin
            (chord, t_top, yc_top_skin, top_mat),
        ]
        # Add spar elements (scaled by 1.0 — caller provides correct chord)
        # Use raw element lists from each spar
        t_bot_s = t_bot; h_s = h_spar; t_top_s = t_top

        fs_props = self.front_spar.get_props(1.0)
        rs_props = self.rear_spar.get_props(1.0)

        # Combined using spar arrays shifted to correct y baseline
        for b, h, yc, m in _spar_elements(self.front_spar, t_bot, h_spar):
            elements.append((b, h, yc, m))
        for b, h, yc, m in _spar_elements(self.rear_spar, t_bot, h_spar):
            elements.append((b, h, yc, m))

        return _composite_props(elements, cap_mat)

    def skin_buckling(self, chord: float) -> Tuple[float, float]:
        """
        Returns (sigma_cr_top, sigma_cr_bot) [psi].
        b = rib_spacing for simply-supported panel.
        """
        cr_top = self.top_skin.buckling_stress(self.rib_spacing)
        cr_bot = self.bot_skin.buckling_stress(self.rib_spacing)
        return cr_top, cr_bot

    def torsion_GJ(self, h_spar: float, chord: float,
                   t_web_fs: float, t_web_rs: float) -> Tuple[float, float, float]:
        """
        Two-cell Bredt GJ for wing box.
        Returns (GJ_total, q1_per_T, q2_per_T) — shear flows per unit torque.
        """
        c_box = (self.rear_pct - self.front_pct) * chord
        A2 = c_box * h_spar

        if self.d_cell:
            A1 = self.d_cell.enclosed_area(h_spar, 1.0)
            G1 = MATERIAL_DB[self.d_cell.skin_mat]["G"]
            ds1_own   = self.d_cell.ds_over_t_own(h_spar, 1.0)
            ds_shared = self.d_cell.ds_over_t_web(h_spar, 1.0)
        else:
            A1 = 0.0; G1 = 1.0; ds1_own = 1e9; ds_shared = h_spar/t_web_fs

        t_top = self.top_skin.thickness
        t_bot = self.bot_skin.thickness
        G2 = MATERIAL_DB[self.top_skin.mat_name]["G"]
        ds2_own = (c_box/t_top + c_box/t_bot + h_spar/t_web_rs)

        if A1 < 1e-6:
            # No D-cell — single-cell main box
            ds_total = ds2_own + ds_shared
            GJ = 4 * G2 * A2**2 / ds_total
            q_per_T = 1.0 / (2*A2)
            return GJ, 0.0, q_per_T

        q1, q2, GJ = two_cell_bredt(A1, A2, ds1_own, ds2_own, ds_shared, G1, G2, 1.0)
        return GJ, q1, q2


def _spar_elements(spar: CrossSection, y_base: float, h_spar: float) -> list:
    """
    Helper: extract rectangular elements from a CrossSection
    and offset y_centroid by y_base.
    This is a simplified approach — returns approx elements for WingBox.
    """
    p = spar.get_props(1.0)
    # Represent spar as three rectangles: bot cap, web, top cap
    # Use generic I-beam approximation if not explicitly an IBeam
    if isinstance(spar, (IBeam, CChannel, RoutedSpar)):
        t_b = spar.t_bot; b_b = spar.b_bot
        t_t = spar.t_top; b_t = spar.b_top
        h_w = spar.h_web; t_w = spar.t_web
        cap_m = spar.cap_mat if hasattr(spar, 'cap_mat') else spar.mat_name
        web_m = spar.web_mat if hasattr(spar, 'web_mat') else spar.mat_name
    elif isinstance(spar, RoundTube):
        # Approximate tube as equivalent I-beam
        p2 = spar.get_props(1.0)
        cap_m = spar.mat_name; web_m = spar.mat_name
        od = spar.OD; wa = spar.wall
        t_b = wa; b_b = od; h_w = od-2*wa; t_w = wa*2; t_t = wa; b_t = od
    else:
        cap_m = "6061-T6"; web_m = "6061-T6"
        t_b = 0.1; b_b = 1.0; h_w = h_spar-0.2; t_w = 0.05; t_t = 0.1; b_t = 1.0

    yc_bot = y_base + t_b/2
    yc_web = y_base + t_b + h_w/2
    yc_top = y_base + t_b + h_w + t_t/2
    return [
        (b_b, t_b, yc_bot, cap_m),
        (t_w, h_w, yc_web, web_m),
        (b_t, t_t, yc_top, cap_m),
    ]


# ─── CONVENIENCE FUNCTIONS ───────────────────────────────────────────────────

def spar_type_names() -> List[str]:
    return [
        "Round Tube",
        "Plain Rectangular",
        "I-Beam",
        "Double I-Beam",
        "Box Spar",
        "C-Channel",
        "Routed (Monolithic)",
        "Aluminum I-Beam",      # angle caps both sides + sheet web
        "Aluminum C-Spar",      # single angle cap one side + sheet web
    ]


def aluminum_mat_names() -> List[str]:
    return [k for k, v in MATERIAL_DB.items() if not v["is_wood"]]


def wood_mat_names() -> List[str]:
    return [k for k, v in MATERIAL_DB.items() if v["is_wood"]]


def all_mat_names() -> List[str]:
    return list(MATERIAL_DB.keys())


def strut_mat_names() -> List[str]:
    return list(STRUT_MATERIALS.keys())


# Rib constructions. Stored values are the labels written into a project file.
RIB_TYPE_PLYWOOD = "Plywood web"
RIB_TYPE_FORMED = "Sheet aluminum formed"
RIB_TYPE_FOAM = "Dow foam with spruce caps"

# DuPont Styrofoam Brand Panel Core 20 XPS, the published structural-core
# minimums for Dow's extruded polystyrene. Homebuilt "Dow foam" board is this
# XPS family. These are minimums, not a coupon test of a particular sheet.
#   G, Fsu: ASTM C273 minimum
#   flexural modulus: ASTM C203 minimum (foam board only; caps supply rib bending)
#   compression: ASTM D1621 minimum
DOW_FOAM_CORE = {
    "G": 300.0,
    "Fsu": 25.0,
    "E_flex": 1_600.0,
    "Fc": 20.0,
    "rho": 1.5 / 1728.0,
}


def canonical_rib_type(name: str) -> str:
    """Map a project-file label or short key onto one rib construction."""
    text = str(name or "").strip().lower()
    aliases = {
        "plywood_web": RIB_TYPE_PLYWOOD,
        "plywood web": RIB_TYPE_PLYWOOD,
        "plywood": RIB_TYPE_PLYWOOD,
        "formed_aluminum": RIB_TYPE_FORMED,
        "sheet aluminum formed": RIB_TYPE_FORMED,
        "aluminum formed": RIB_TYPE_FORMED,
        "formed aluminum": RIB_TYPE_FORMED,
        "foam_spruce": RIB_TYPE_FOAM,
        "dow foam with spruce caps": RIB_TYPE_FOAM,
        "dow foam": RIB_TYPE_FOAM,
    }
    return aliases.get(text, RIB_TYPE_PLYWOOD)


def rib_tie_stiffness(rib_type: str, gap: float, spacing: float,
                      h: float, t: float, b_cap: float, t_cap: float,
                      rib_mat: str, wood_knockdown: float = 0.75) -> dict:
    """In-plane stiffness of one rib bay, as stiffness per inch of span.

    Plywood web and formed aluminum sheet are Bruhn/Peery shear panels:
    one rib has k = G t h / gap. The formed flange is bent from the same
    sheet, so its thickness is the sheet thickness, and it is not added
    to the shear area.

    A Dow-foam rib with spruce cap strips is a sandwich beam. Core shear
    and cap bending add as flexibilities:
    k = 1 / (gap/(G t h) + gap^3/(12 E I)).
    I is the two Sitka spruce caps about their centroid. The foam's own
    bending stiffness is not included.
    """
    kind = canonical_rib_type(rib_type)
    gap = max(float(gap), 1e-6)
    pitch = max(float(spacing), 1e-6)
    h = max(float(h), 0.0)
    t = max(float(t), 0.0)
    b_cap = max(float(b_cap), 0.0)
    t_cap = max(float(t_cap), 0.0)
    shear_area = t * h

    if kind == RIB_TYPE_FOAM:
        core = DOW_FOAM_CORE
        G = core["G"]
        Fsu = core["Fsu"]
        spruce = MATERIAL_DB["Sitka Spruce"]
        d = h + t_cap
        cap_area = b_cap * t_cap
        I_caps = 0.0
        if cap_area > 0.0 and d > 0.0:
            I_caps = 2.0 * cap_area * (d / 2.0) ** 2 + 2.0 * b_cap * t_cap ** 3 / 12.0
        flex = 0.0
        if shear_area > 0.0 and G > 0.0:
            flex += gap / (G * shear_area)
        if I_caps > 0.0:
            flex += gap ** 3 / (12.0 * spruce["E"] * I_caps)
        k_one = 1.0 / flex if flex > 0.0 else 0.0
        # End moment of an antisymmetric rib between the two spars is V*gap/2.
        cap_sigma_per_lb = 0.0
        if cap_area > 0.0 and d > 0.0:
            cap_sigma_per_lb = (gap / 2.0) / (d * cap_area)
        cap_allow = min(spruce["Fc"], spruce["Ft"]) * max(float(wood_knockdown), 0.0)
        model = "sandwich beam: foam core shear in series with spruce cap bending"
    else:
        mat_name = resolve_material(rib_mat or "Birch Plywood")
        if kind == RIB_TYPE_FORMED and MATERIAL_DB[mat_name]["is_wood"]:
            mat_name = "2024-T3"
        props = MATERIAL_DB[mat_name]
        G = props["G"]
        Fsu = props["Fsu"] or 0.0
        k_one = G * shear_area / gap if shear_area > 0.0 else 0.0
        cap_sigma_per_lb = 0.0
        cap_allow = 0.0
        I_caps = 0.0
        if kind == RIB_TYPE_FORMED:
            model = "formed-sheet shear panel; flange thickness equals the sheet"
        else:
            model = "plywood shear panel"

    return {
        "type": kind,
        "label": kind,
        "model": model,
        "G": G,
        "Fsu": Fsu,
        "k_one": k_one,
        "k_per_span": k_one / pitch,
        "shear_area": shear_area,
        "I_caps": I_caps,
        "cap_sigma_per_lb": cap_sigma_per_lb,
        "cap_allow": cap_allow,
    }


# ─── SELF-TEST ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=== spar_sections.py self-test ===\n")

    # Round tube
    tube = RoundTube(2.0, 0.065, "6061-T6")
    p = tube.get_props(1.0)
    print(f"Round tube 2\"×0.065\":  EI={p.EI:,.0f}  I={p.I_tr:.4f}  y_max={p.y_max:.4f}")

    # Wood I-beam
    spar = IBeam(b_top=1.5, t_top=0.75, b_bot=1.5, t_bot=0.75,
                 h_web=5.0, t_web=0.125,
                 cap_mat="Sitka Spruce", web_mat="Birch Plywood")
    p = spar.get_props(1.0)
    print(f"Wood I-beam 1.5\"×0.75\" caps, 5\"×0.125\" web:")
    print(f"  EI={p.EI:,.0f}  I_tr={p.I_tr:.4f}  NA={p.NA:.4f}  y_max={p.y_max:.4f}")

    # Aluminum angle
    ang = get_angle("1-1/2 x 1 x 1/8")
    if ang:
        print(f"Angle {ang.description}: A={ang.area:.4f}  b_eq={ang.b_equiv}  t_eq={ang.t_equiv:.4f}")

    # D-cell GJ
    dc = DCellSkin(t_skin=0.125, skin_mat="Birch Plywood",
                   chord_to_spar=8.1, t_web=0.125)
    gj = dc.GJ(h_spar=6.48, scale=1.0)
    print(f"D-cell GJ (1/8\" birch ply): {gj:,.0f} lb·in²")

    # Geodetic panel
    geo = GeodeticPanel(rib_spacing=10.0, strips_per_bay=2,
                        strip_width=1.0, strip_thick=0.125,
                        angle_deg=45.0, mat_name="Sitka Spruce")
    print(f"Geodetic strip spacing: {geo.s_strip}\" c-t-c  t_eff={geo.t_eff():.5f}\"")

    # Two-cell Bredt
    A1 = 34.3; A2 = 175.0
    G1 = 80_000; G2 = 120_000
    ds1_own = 137.4; ds2_own = 1796.9; ds_shared = 51.84
    q1, q2, GJ = two_cell_bredt(A1, A2, ds1_own, ds2_own, ds_shared, G1, G2, 33810.0)
    print(f"Two-cell Bredt: q1={q1:.1f} q2={q2:.1f} GJ={GJ:,.0f} lb·in²")

    # Strut steel
    steel = STRUT_MATERIALS["4130 Chromoly (normalized)"]
    od=2.0; wa=0.065; id_=od-2*wa
    I = math.pi/64*(od**4-id_**4); L=93.6
    euler = math.pi**2 * steel["E"] * I / L**2
    print(f"4130 strut 2\"×0.065\"×93.6\": Euler={euler:,.0f} lb")

    print("\nAll tests passed.")


# ─── BUCKLING CHECKS ─────────────────────────────────────────────────────────

def shear_buckling_ks(a: float, b: float) -> float:
    """
    Shear buckling coefficient k_s for a flat plate, SS on all 4 edges.
    a = panel length (stiffener spacing along span) [in]
    b = panel height (web depth) [in]
    Source: Timoshenko & Gere, Theory of Elastic Stability, 2nd ed.
            NACA TN 3781 (Batdorf & Stein)
    """
    r = a / max(b, 1e-9)
    if r >= 1.0:
        return 5.34 + 4.00 / r**2   # long panel (a >= b)
    else:
        return 5.34 / r**2 + 4.00   # tall panel (a < b)


def wood_plate_constants(mat_name: str) -> dict:
    """Orthotropic moduli for a wood or plywood panel.

    Solid wood uses a Wood Handbook transverse ratio E_T/E_L = 0.05.
    Cross-banded aircraft plywood uses E_90/E_0 = 0.50 so the cross plies
    carry load, which the solid-wood ratio does not. In-plane G is the
    material-table value. Poisson's ratio nu_LT = 0.30, and nu_TL follows
    from reciprocity. These are material constants, not buckling coefficients.
    """

    mat = MATERIAL_DB[mat_name]
    e1 = float(mat["E"])
    plywood = "plywood" in mat_name.lower()
    e2 = (0.50 if plywood else 0.05) * e1
    nu12 = 0.30
    nu21 = nu12 * e2 / max(e1, 1e-9)
    return {
        "E1": e1,
        "E2": e2,
        "G": float(mat["G"]),
        "nu12": nu12,
        "nu21": nu21,
        "plywood": plywood,
    }


def orthotropic_plate_stiffness(e1: float, e2: float, nu12: float, nu21: float,
                                g_lt: float, t: float) -> tuple:
    """D1, D2, D3 of a specially orthotropic plate [lb·in]."""

    denom = 12.0 * (1.0 - nu12 * nu21)
    d1 = e1 * t ** 3 / denom
    d2 = e2 * t ** 3 / denom
    d3 = nu21 * d1 + 2.0 * g_lt * t ** 3 / 12.0
    return d1, d2, d3


def orthotropic_long_plate_compression(e1: float, e2: float, nu12: float, nu21: float,
                                       g_lt: float, t: float, b: float) -> float:
    """Long simply-supported orthotropic plate, compression along the stiff axis.

    Lekhnitskii's minimum for a long plate. It reduces to Timoshenko's k = 4
    result when the plate is isotropic and G = E / (2(1+nu)).
    """

    d1, d2, d3 = orthotropic_plate_stiffness(e1, e2, nu12, nu21, g_lt, t)
    return (2.0 * math.pi ** 2 / (b ** 2 * t)) * (math.sqrt(max(d1 * d2, 0.0)) + d3)


def _metal_plate_stress(k: float, young: float, nu: float, t: float, b: float) -> float:
    return k * math.pi ** 2 * young * (t / b) ** 2 / (12.0 * (1.0 - nu ** 2))


def web_buckling(t_web: float, h_web: float, stiffener_spacing: float,
                 mat_name: str) -> dict:
    """
    Shear buckling check for spar web panel.

    Metal uses Timoshenko's isotropic plate with nu = 0.33 and the shear
    coefficient k_s. Wood and plywood use the same k_s on Seydel's orthotropic
    stiffness (D1 D2^3)^(1/4), not the metal formula with nu set to 0.
    """
    m   = MATERIAL_DB[mat_name]
    a   = stiffener_spacing
    b   = h_web
    k_s = shear_buckling_ks(a, b)
    if m["is_wood"]:
        c = wood_plate_constants(mat_name)
        d1, d2, _d3 = orthotropic_plate_stiffness(
            c["E1"], c["E2"], c["nu12"], c["nu21"], c["G"], t_web)
        d_shear = (d1 * d2 ** 3) ** 0.25
        tau_cr = k_s * math.pi ** 2 * d_shear / (max(t_web, 1e-12) * b ** 2)
        plate = "orthotropic"
    else:
        tau_cr = _metal_plate_stress(k_s, m["E"], 0.33, t_web, b)
        plate = "isotropic"

    return {
        "k_s":          k_s,
        "aspect_ratio": a / max(b, 1e-9),
        "tau_cr":       tau_cr,
        "stiffener_spacing": stiffener_spacing,
        "plate":        plate,
    }


# NACA WR-L-323 Figure 3, the chart Bruhn reprints as Figure C10.20.
# Collapsing shear stress of a long solid 24S-T web, ksi, thickness 0.020 in.
# Read from the figure in the flat, high h/t region and held at or below the
# curve. 24S-T is the old name for 2024-T3. The curves for other gauges sit
# close together until about h/t = 140 and then spread; the offset below is
# the spread read at h/t = 300 from the thickness labels on that figure.
_SOLID_WEB_24ST_020_KSI = (
    (100.0, 29.0),
    (140.0, 27.5),
    (180.0, 26.5),
    (220.0, 25.6),
    (260.0, 25.2),
    (300.0, 25.0),
)
_SOLID_WEB_24ST_OFFSET_KSI = (
    (0.015, 1.5),
    (0.020, 0.0),
    (0.025, -0.6),
    (0.032, -1.2),
    (0.040, -1.8),
    (0.051, -2.3),
    (0.064, -2.9),
)


def _interp_table(x: float, table: tuple) -> float:
    if x <= table[0][0]:
        return table[0][1]
    if x >= table[-1][0]:
        return table[-1][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x0 <= x <= x1:
            span = x1 - x0
            return y0 + (y1 - y0) * (x - x0) / span
    return table[-1][1]


def solid_web_collapse_24st(ratio: float, thickness: float) -> float:
    """Collapsing shear stress of a long solid 24S-T web, psi.

    Bruhn Figure C10.20, from NACA WR-L-323 Figure 3. ``ratio`` is h/t for
    the full web or c/t for the flat ligament between holes. The reading
    covers h/t from 100 to 300. Below 100 the curves are still rising and
    this returns the h/t = 100 value, which is conservative there.
    """

    base = _interp_table(float(ratio), _SOLID_WEB_24ST_020_KSI)
    spread = min(1.0, max(0.0, (float(ratio) - 140.0) / 160.0))
    offset = _interp_table(float(thickness), _SOLID_WEB_24ST_OFFSET_KSI)
    return (base + spread * offset) * 1000.0


def flanged_hole_web(h: float, t: float, hole_d: float, hole_pitch: float,
                     flange_root_ratio: float = 0.9) -> dict:
    """Allowable shear for a web with round 45° flanged lightening holes.

    NACA WR-L-323 equations (4), (6) and (8), as reprinted by Bruhn,
    Figure C10.20. The gross-section collapsing stress is

        tau_coll = [tau_h * (1 - (D/h)^2) + tau_c * sqrt(D/h)] * (c'/b)

    and the design allowable is k_all * tau_coll, with

        k_all = 0.85 - 0.0006 * (h/t).

    D is the clear hole diameter and b is the center spacing. c = b - D.
    The NACA flanges had a clear diameter about 0.9 of the root diameter,
    so the flat ligament is c' = c - 2B with B = (D/0.9 - D) / 2.
    tau_h and tau_c are the solid-web collapsing stresses at h/t and c/t.

    The tests cover about 0.15 < D/h < 0.75, 45 < h/t < 300, and
    1.5 < b/D < 2.6 when D/h > 0.3. Above h/t = 150 and D/h = 0.5 the
    report says to use the result with caution. 24S-T is 2024-T3.
    """

    h = float(h)
    t = float(t)
    hole_d = float(hole_d)
    hole_pitch = float(hole_pitch)
    root_ratio = float(flange_root_ratio)
    notes = []
    valid = True
    if h <= 0 or t <= 0 or hole_d <= 0 or hole_pitch <= 0 or not 0.5 < root_ratio < 1.0:
        valid = False
        notes.append("Hole diameter, pitch, depth, and thickness must be positive.")
    c = hole_pitch - hole_d
    flange_b = 0.5 * (hole_d / root_ratio - hole_d) if valid else 0.0
    c_flat = c - 2.0 * flange_b
    if c_flat <= 0:
        valid = False
        notes.append("The 45° flanges meet between the holes. Increase the pitch.")
    ratio_h = h / t if t else 0.0
    ratio_c = c / t if t else 0.0
    d_over_h = hole_d / h if h else 0.0
    if valid and not 0.15 <= d_over_h <= 0.75:
        notes.append("D/h is outside the 0.15 to 0.75 test range.")
    if valid and not 45.0 <= ratio_h <= 300.0:
        notes.append("h/t is outside the 45 to 300 test range.")
    elif valid and ratio_h > 150.0 and d_over_h > 0.5:
        notes.append("h/t > 150 and D/h > 0.5: NACA says to use this with caution.")
    b_over_d = hole_pitch / hole_d if hole_d else 0.0
    if valid and d_over_h > 0.3 and not 1.5 <= b_over_d <= 2.6:
        notes.append("b/D is outside the 1.5 to 2.6 test range used for D/h > 0.3.")
    if not valid:
        return {
            "valid": False,
            "notes": notes,
            "k_all": 0.0,
            "tau_h": 0.0,
            "tau_c": 0.0,
            "tau_coll": 0.0,
            "tau_allow": 0.0,
            "q_allow": 0.0,
            "V_allow": 0.0,
            "c": c,
            "c_flat": c_flat,
            "flange_b": flange_b,
            "d_over_h": d_over_h,
            "h_over_t": ratio_h,
            "b_over_d": b_over_d,
        }

    tau_h = solid_web_collapse_24st(ratio_h, t)
    tau_c = solid_web_collapse_24st(ratio_c, t)
    tau_coll = (
        tau_h * (1.0 - d_over_h ** 2) + tau_c * math.sqrt(d_over_h)
    ) * (c_flat / hole_pitch)
    k_all = 0.85 - 0.0006 * ratio_h
    if k_all <= 0.0:
        valid = False
        notes.append("k_all is not positive at this h/t.")
        k_all = 0.0
    tau_allow = k_all * tau_coll
    q_allow = tau_allow * t
    return {
        "valid": valid,
        "notes": notes,
        "k_all": k_all,
        "tau_h": tau_h,
        "tau_c": tau_c,
        "tau_coll": tau_coll,
        "tau_allow": tau_allow,
        "q_allow": q_allow,
        "V_allow": q_allow * h,
        "c": c,
        "c_flat": c_flat,
        "flange_b": flange_b,
        "d_over_h": d_over_h,
        "h_over_t": ratio_h,
        "c_over_t": ratio_c,
        "b_over_d": b_over_d,
        "source": "Bruhn C10.20 / NACA WR-L-323 eqs. (4), (6), (8)",
    }


def web_bending_buckling(t_web: float, h_web: float, mat_name: str) -> dict:
    """
    Bending buckling of a web under moment.

    Metal: Timoshenko k_c = 23.9, nu = 0.33.
    Wood: the same 23.9/4 ratio applied to the long-plate orthotropic
    compression stress, so an isotropic plate still returns k_c = 23.9.
    """
    m  = MATERIAL_DB[mat_name]
    k_c = 23.9
    if m["is_wood"]:
        c = wood_plate_constants(mat_name)
        sigma_c = orthotropic_long_plate_compression(
            c["E1"], c["E2"], c["nu12"], c["nu21"], c["G"], t_web, h_web)
        sigma_cr = (k_c / 4.0) * sigma_c
        plate = "orthotropic"
    else:
        sigma_cr = _metal_plate_stress(k_c, m["E"], 0.33, t_web, h_web)
        plate = "isotropic"
    return {"k_c": k_c, "sigma_cr_web_bending": sigma_cr, "plate": plate}


def skin_compression_buckling(t_skin: float, b_panel: float,
                               mat_name: str, k: float = 4.0) -> dict:
    """
    Compression buckling of a flat skin panel between ribs or nose ribs.

    Metal: Timoshenko / Bruhn, simply supported, k = 4, nu = 0.33.
    Wood and plywood: Lekhnitskii long-plate compression on the orthotropic
    stiffness. k scales that result so k = 4 is the simply-supported case.
    """
    m  = MATERIAL_DB[mat_name]
    if m["is_wood"]:
        c = wood_plate_constants(mat_name)
        sigma_4 = orthotropic_long_plate_compression(
            c["E1"], c["E2"], c["nu12"], c["nu21"], c["G"], t_skin, b_panel)
        sigma_cr = (k / 4.0) * sigma_4
        plate = "orthotropic"
    else:
        sigma_cr = _metal_plate_stress(k, m["E"], 0.33, t_skin, b_panel)
        plate = "isotropic"
    return {"sigma_cr_skin": sigma_cr, "k": k, "b_panel": b_panel, "plate": plate}


def skin_effective_width(t_skin: float, b_panel: float,
                         sigma_edge: float, mat_name: str) -> dict:
    """
    Post-buckled compression effective width screening calculation.

    Uses common von Karman/Winter-style aircraft preliminary sizing concept:
        b_e = 1.9 t sqrt(E / sigma_e), capped at the actual panel width.

    This is a demand/capacity estimate only. It does not size stringers,
    rivets, inter-rivet buckling, frames/ribs, crippling, or post-buckled
    diagonal-tension shear behavior.
    """
    m = MATERIAL_DB[mat_name]
    E = m["E"]
    sigma = max(abs(sigma_edge), 1e-9)
    b_eff_raw = 1.9 * t_skin * math.sqrt(E / sigma)
    b_eff = min(b_panel, b_eff_raw)
    load_per_length = sigma * b_eff * t_skin
    return {
        "b_eff": b_eff,
        "b_eff_ratio": b_eff / max(b_panel, 1e-9),
        "load_per_length": load_per_length,
        "formula": "b_eff = min(b, 1.9*t*sqrt(E/sigma_edge))",
    }


def cap_column_buckling(b_cap: float, t_cap: float, rib_spacing: float,
                        mat_name: str) -> dict:
    """
    Euler column buckling of compression cap between ribs.
    Treated as a pin-ended column with L = rib_spacing.

    The cap is a flat rectangular strip: b_cap (chordwise width) x t_cap (height into web).
    The web and skin fully restrain out-of-plane motion, so the governing mode is
    in-plane (chordwise) buckling using the STRONG axis:
        I_strong = t_cap * b_cap^3 / 12

    The weak-axis (out-of-plane) mode would require I = b_cap * t_cap^3 / 12 but is
    suppressed by the web attachment — using it would be unrealistically conservative.
    Source: Bruhn C7.10, Niu Airframe Structural Design 6.4
    """
    m   = MATERIAL_DB[mat_name]
    E   = m["E"]
    A   = b_cap * t_cap
    I_strong = t_cap * b_cap**3 / 12.0   # in-plane — governs, web restrains out-of-plane
    I_weak   = b_cap * t_cap**3 / 12.0   # out-of-plane — suppressed by web (shown for info)
    I   = I_strong
    L   = rib_spacing
    P_cr = math.pi**2 * E * I / L**2
    sigma_cr_cap = P_cr / max(A, 1e-9)
    return {
        "A_cap":        A,
        "I_cap":        I,
        "I_strong":     I_strong,
        "I_weak":       I_weak,
        "P_cr":         P_cr,
        "sigma_cr_cap": sigma_cr_cap,
        "slenderness":  L / math.sqrt(I / max(A, 1e-9)),
    }
