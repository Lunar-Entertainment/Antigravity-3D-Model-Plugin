#!/usr/bin/env python3
"""
Parametric 3D-Printable Electromagnet Housing v5 (PETG, Zero Supports)

v5 Updates (on top of v4 31.0 x 34.0 x 40.5 mm):
  - Cooling vents now wrap ALL FOUR side walls (3 evenly spaced slots per wall = 12 total).
  - Vent slot length increased from 18.0 mm -> 26.0 mm (Z = 8.5..34.5 mm), leaving a rigid
    6.0 mm solid structural collar below and above the slots.
  - Preserves exact v4 dimensions (31.0 x 34.0 x 40.5 mm outer, 26.0 x 29.0 x 38.0 mm cavity),
    15.0 x 6.0 mm bottom cutout (4.5 mm from +Y wall), flat Z=0 bed contact, and smooth fillets
    on all 12 outer edges with zero supports in PETG.
"""

import math
import os
import sys
from typing import List, Tuple

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
CAD_SCRIPTS_DIR = os.path.join(
    REPO_ROOT, "skills", "parametric-cad-modeling", "scripts"
)
sys.path.insert(0, CAD_SCRIPTS_DIR)

import cad_engine

# ==============================================================================
# PRIMARY PARAMETRIC DIMENSIONS (all units in mm)
# ==============================================================================
PARAMS = {
    # Nominal electromagnet + holder size (v4/v5)
    "magnet_narrow_x": 25.5,     # + 0.5 clearance -> 26.0 mm cavity -> 31.0 mm outer width
    "magnet_wide_y": 28.5,       # + 0.5 clearance -> 29.0 mm cavity -> 34.0 mm outer depth
    "magnet_depth_z": 37.5,      # + 0.5 clearance -> 38.0 mm cavity -> 40.5 mm outer height

    # PETG sliding/snug fit clearance (total per axis = +0.25 mm per side)
    "fit_clearance": 0.5,

    # Wall thickness (all 4 side walls + closed bottom wall)
    "wall_thickness": 2.5,

    # Smooth edge fillets (all 12 outer edges, support-free)
    "vertical_corner_fillet_r": 2.0,
    "vertical_corner_segments": 10,
    "top_outer_fillet_r": 1.0,
    "top_outer_fillet_segments": 6,
    "top_inner_leadin_chamfer": 0.4,
    "bottom_blended_fillet_inset": 0.6,   # horizontal inset at Z=0 (starts at 45 deg)
    "bottom_blended_fillet_height": 1.0,  # vertical blend height (reaches 0 deg tangent)
    "bottom_blended_segments": 5,

    # Cooling vents on ALL FOUR side walls (3 per side = 12 slots total)
    "vent_count": 3,
    "vent_width": 2.0,
    "vent_height_z": 26.0,       # lengthened from 18.0 -> 26.0 mm

    # Bottom/back wall wire & rear terminal tab cutout
    "cutout_length_x": 15.0,     # widened horizontally (parallel to X)
    "cutout_width_y": 6.0,       # perpendicular (along Y)
    "cutout_edge_margin_y": 4.5, # distance from inner +Y wall
}

# ==============================================================================
# DERIVED DIMENSIONS
# ==============================================================================
CAVITY_X = PARAMS["magnet_narrow_x"] + PARAMS["fit_clearance"]  # 26.0 mm
CAVITY_Y = PARAMS["magnet_wide_y"] + PARAMS["fit_clearance"]    # 29.0 mm
CAVITY_Z = PARAMS["magnet_depth_z"] + PARAMS["fit_clearance"]   # 38.0 mm
WALL = PARAMS["wall_thickness"]                                  # 2.5 mm

OUTER_X = CAVITY_X + 2.0 * WALL   # 31.0 mm
OUTER_Y = CAVITY_Y + 2.0 * WALL   # 34.0 mm
OUTER_Z = CAVITY_Z + WALL         # 40.5 mm (bottom closed, top open)

HALF_OUTER_X = OUTER_X / 2.0      # 15.5 mm
HALF_OUTER_Y = OUTER_Y / 2.0      # 17.0 mm
HALF_CAVITY_X = CAVITY_X / 2.0    # 13.0 mm
HALF_CAVITY_Y = CAVITY_Y / 2.0    # 14.5 mm

R_VERT = PARAMS["vertical_corner_fillet_r"]
SEG_VERT = PARAMS["vertical_corner_segments"]
R_TOP = PARAMS["top_outer_fillet_r"]
SEG_TOP = PARAMS["top_outer_fillet_segments"]
CHAMFER_INNER_TOP = PARAMS["top_inner_leadin_chamfer"]
BOT_INSET = PARAMS["bottom_blended_fillet_inset"]
BOT_HEIGHT = PARAMS["bottom_blended_fillet_height"]
SEG_BOT = PARAMS["bottom_blended_segments"]

# Cooling vents on ALL 4 side walls
VENT_COUNT = PARAMS["vent_count"]
VENT_W = PARAMS["vent_width"]
VENT_H = PARAMS["vent_height_z"]

# Evenly spaced along X (for South -Y & North +Y walls)
VENT_GAP_X = (CAVITY_X - VENT_COUNT * VENT_W) / (VENT_COUNT + 1)  # 5.0 mm
VENT_X_RANGES = [
    (
        -HALF_CAVITY_X + VENT_GAP_X + i * (VENT_W + VENT_GAP_X),
        -HALF_CAVITY_X + VENT_GAP_X + i * (VENT_W + VENT_GAP_X) + VENT_W,
    )
    for i in range(VENT_COUNT)
]

# Evenly spaced along Y (for West -X & East +X walls)
VENT_GAP_Y = (CAVITY_Y - VENT_COUNT * VENT_W) / (VENT_COUNT + 1)  # 5.75 mm
VENT_Y_RANGES = [
    (
        -HALF_CAVITY_Y + VENT_GAP_Y + i * (VENT_W + VENT_GAP_Y),
        -HALF_CAVITY_Y + VENT_GAP_Y + i * (VENT_W + VENT_GAP_Y) + VENT_W,
    )
    for i in range(VENT_COUNT)
]

CAVITY_Z_MID = WALL + CAVITY_Z / 2.0      # 21.5 mm
VENT_Z_MIN = CAVITY_Z_MID - VENT_H / 2.0  # 8.5 mm
VENT_Z_MAX = CAVITY_Z_MID + VENT_H / 2.0  # 34.5 mm

# Bottom wall cutout near +Y edge, centered along X
CUTOUT_LX = PARAMS["cutout_length_x"]
CUTOUT_WY = PARAMS["cutout_width_y"]
CUTOUT_MARGIN_Y = PARAMS["cutout_edge_margin_y"]
CUTOUT_X_MIN = -CUTOUT_LX / 2.0                                  # -7.5 mm
CUTOUT_X_MAX = +CUTOUT_LX / 2.0                                  # +7.5 mm
CUTOUT_Y_MAX = HALF_CAVITY_Y - CUTOUT_MARGIN_Y                   # +10.0 mm
CUTOUT_Y_MIN = CUTOUT_Y_MAX - CUTOUT_WY                          # +4.0 mm


def make_outer_contour(inset: float = 0.0) -> Tuple[List[Tuple[float, float]], List[int]]:
    """
    Returns (ccw_contour, all_vent_edge_indices) for the outer rounded rectangle
    inset horizontally by `inset` mm, including exact vent breakpoints on all 4 walls
    (East +X, North +Y, West -X, South -Y) so vertical strata share exact vertices.
    """
    hx = HALF_OUTER_X - inset
    hy = HALF_OUTER_Y - inset
    r = max(0.1, R_VERT - inset)

    cx_p = hx - r
    cy_p = hy - r

    pts: List[Tuple[float, float]] = []
    vent_edges: List[int] = []

    # 1. Bottom-right corner arc (-90 deg to 0 deg)
    for k in range(SEG_VERT + 1):
        ang = -math.pi / 2.0 + (math.pi / 2.0) * (k / SEG_VERT)
        pts.append((cx_p + r * math.cos(ang), -cy_p + r * math.sin(ang)))

    # 2. East (+X) flat edge going bottom-to-top (ascending Y)
    for y0, y1 in VENT_Y_RANGES:
        idx_start = len(pts)
        pts.append((hx, y0))
        pts.append((hx, y1))
        vent_edges.append(idx_start)

    # 3. Top-right corner arc (0 deg to +90 deg)
    for k in range(SEG_VERT + 1):
        ang = (math.pi / 2.0) * (k / SEG_VERT)
        pts.append((cx_p + r * math.cos(ang), cy_p + r * math.sin(ang)))

    # 4. North (+Y) flat edge going right-to-left (descending X)
    for x0, x1 in reversed(VENT_X_RANGES):
        idx_start = len(pts)
        pts.append((x1, hy))
        pts.append((x0, hy))
        vent_edges.append(idx_start)

    # 5. Top-left corner arc (+90 deg to +180 deg)
    for k in range(SEG_VERT + 1):
        ang = math.pi / 2.0 + (math.pi / 2.0) * (k / SEG_VERT)
        pts.append((-cx_p + r * math.cos(ang), cy_p + r * math.sin(ang)))

    # 6. West (-X) flat edge going top-to-bottom (descending Y)
    for y0, y1 in reversed(VENT_Y_RANGES):
        idx_start = len(pts)
        pts.append((-hx, y1))
        pts.append((-hx, y0))
        vent_edges.append(idx_start)

    # 7. Bottom-left corner arc (+180 deg to +270 deg)
    for k in range(SEG_VERT + 1):
        ang = math.pi + (math.pi / 2.0) * (k / SEG_VERT)
        pts.append((-cx_p + r * math.cos(ang), -cy_p + r * math.sin(ang)))

    # 8. South (-Y) flat edge going left-to-right (ascending X)
    for x0, x1 in VENT_X_RANGES:
        idx_start = len(pts)
        pts.append((x0, -hy))
        pts.append((x1, -hy))
        vent_edges.append(idx_start)

    return pts, vent_edges


def make_inner_contour(expand: float = 0.0) -> Tuple[List[Tuple[float, float]], List[int]]:
    """
    Returns (ccw_contour, all_vent_edge_indices) for the crisp 90-deg internal cavity
    rectangle expanded horizontally by `expand` mm, with exact vent breakpoints on all 4 walls.
    """
    hx = HALF_CAVITY_X + expand
    hy = HALF_CAVITY_Y + expand

    pts: List[Tuple[float, float]] = []
    vent_edges: List[int] = []

    # Bottom-right corner
    pts.append((hx, -hy))

    # East (+X) inner wall bottom-to-top
    for y0, y1 in VENT_Y_RANGES:
        idx_start = len(pts)
        pts.append((hx, y0))
        pts.append((hx, y1))
        vent_edges.append(idx_start)

    # Top-right corner
    pts.append((hx, hy))

    # North (+Y) inner wall right-to-left
    for x0, x1 in reversed(VENT_X_RANGES):
        idx_start = len(pts)
        pts.append((x1, hy))
        pts.append((x0, hy))
        vent_edges.append(idx_start)

    # Top-left corner
    pts.append((-hx, hy))

    # West (-X) inner wall top-to-bottom
    for y0, y1 in reversed(VENT_Y_RANGES):
        idx_start = len(pts)
        pts.append((-hx, y1))
        pts.append((-hx, y0))
        vent_edges.append(idx_start)

    # Bottom-left corner
    pts.append((-hx, -hy))

    # South (-Y) inner wall left-to-right
    for x0, x1 in VENT_X_RANGES:
        idx_start = len(pts)
        pts.append((x0, -hy))
        pts.append((x1, -hy))
        vent_edges.append(idx_start)

    return pts, vent_edges


def add_extruded_wall_with_skips(
    mesh: cad_engine.ManifoldMeshBuilder,
    contour: List[Tuple[float, float]],
    z_bottom: float,
    z_top: float,
    skip_edge_indices: set,
    is_outer_wall: bool,
) -> None:
    """Extrudes a CCW 2D contour from z_bottom to z_top, skipping specified edge indices."""
    n = len(contour)
    for i in range(n):
        if i in skip_edge_indices:
            continue
        x0, y0 = contour[i]
        x1, y1 = contour[(i + 1) % n]
        p00 = (x0, y0, z_bottom)
        p10 = (x1, y1, z_bottom)
        p11 = (x1, y1, z_top)
        p01 = (x0, y0, z_top)
        if is_outer_wall:
            mesh.add_quad(p00, p10, p11, p01)
        else:
            mesh.add_quad(p00, p01, p11, p10)


def build_housing_mesh() -> cad_engine.ManifoldMeshBuilder:
    mesh = cad_engine.ManifoldMeshBuilder()

    # Cutout contour (CCW in XY) on the closed bottom wall (Z = 0..WALL)
    cutout_contour = [
        (CUTOUT_X_MIN, CUTOUT_Y_MIN),
        (CUTOUT_X_MAX, CUTOUT_Y_MIN),
        (CUTOUT_X_MAX, CUTOUT_Y_MAX),
        (CUTOUT_X_MIN, CUTOUT_Y_MAX),
    ]

    # --------------------------------------------------------------------------
    # 1. BOTTOM BLENDED FILLET (Z = 0.0 -> BOT_HEIGHT)
    # --------------------------------------------------------------------------
    bot_rings: List[Tuple[float, List[Tuple[float, float]]]] = []
    for k in range(SEG_BOT + 1):
        t = k / SEG_BOT
        om = 1.0 - t
        inset_k = (om * om) * BOT_INSET
        z_k = 2.0 * om * t * BOT_INSET + (t * t) * BOT_HEIGHT
        c_k, _ = make_outer_contour(inset=inset_k)
        bot_rings.append((z_k, c_k))

    mesh.add_horizontal_face(bot_rings[0][1], holes=[cutout_contour], z=0.0, facing_up=False)
    mesh.add_extruded_wall(cutout_contour, 0.0, WALL, is_outer_wall=False)

    for k in range(SEG_BOT):
        z0, c0 = bot_rings[k]
        z1, c1 = bot_rings[k + 1]
        mesh.add_lofted_contour_wall(c0, z0, c1, z1, is_outer_wall=True)

    outer_full, out_vent_edges = make_outer_contour(inset=0.0)
    inner_full, in_vent_edges = make_inner_contour(expand=0.0)

    # --------------------------------------------------------------------------
    # 2. LOWER SOLID WALL SECTION (Z = BOT_HEIGHT -> VENT_Z_MIN)
    # --------------------------------------------------------------------------
    mesh.add_extruded_wall(outer_full, BOT_HEIGHT, VENT_Z_MIN, is_outer_wall=True)
    mesh.add_horizontal_face(inner_full, holes=[cutout_contour], z=WALL, facing_up=True)
    mesh.add_extruded_wall(inner_full, WALL, VENT_Z_MIN, is_outer_wall=False)

    # --------------------------------------------------------------------------
    # 3. 4-SIDED VENTED WALL SECTION (Z = VENT_Z_MIN -> VENT_Z_MAX)
    # --------------------------------------------------------------------------
    add_extruded_wall_with_skips(
        mesh, outer_full, VENT_Z_MIN, VENT_Z_MAX, set(out_vent_edges), is_outer_wall=True
    )
    add_extruded_wall_with_skips(
        mesh, inner_full, VENT_Z_MIN, VENT_Z_MAX, set(in_vent_edges), is_outer_wall=False
    )

    # South wall (-Y): Y from -HALF_OUTER_Y to -HALF_CAVITY_Y
    for x0, x1 in VENT_X_RANGES:
        yo, yi = -HALF_OUTER_Y, -HALF_CAVITY_Y
        mesh.add_quad((x0, yo, VENT_Z_MIN), (x1, yo, VENT_Z_MIN), (x1, yi, VENT_Z_MIN), (x0, yi, VENT_Z_MIN))
        mesh.add_quad((x0, yo, VENT_Z_MAX), (x0, yi, VENT_Z_MAX), (x1, yi, VENT_Z_MAX), (x1, yo, VENT_Z_MAX))
        mesh.add_quad((x0, yo, VENT_Z_MIN), (x0, yi, VENT_Z_MIN), (x0, yi, VENT_Z_MAX), (x0, yo, VENT_Z_MAX))
        mesh.add_quad((x1, yo, VENT_Z_MIN), (x1, yo, VENT_Z_MAX), (x1, yi, VENT_Z_MAX), (x1, yi, VENT_Z_MIN))

    # North wall (+Y): Y from +HALF_CAVITY_Y to +HALF_OUTER_Y
    for x0, x1 in VENT_X_RANGES:
        yi, yo = HALF_CAVITY_Y, HALF_OUTER_Y
        mesh.add_quad((x0, yi, VENT_Z_MIN), (x1, yi, VENT_Z_MIN), (x1, yo, VENT_Z_MIN), (x0, yo, VENT_Z_MIN))
        mesh.add_quad((x0, yi, VENT_Z_MAX), (x0, yo, VENT_Z_MAX), (x1, yo, VENT_Z_MAX), (x1, yi, VENT_Z_MAX))
        mesh.add_quad((x0, yi, VENT_Z_MIN), (x0, yo, VENT_Z_MIN), (x0, yo, VENT_Z_MAX), (x0, yi, VENT_Z_MAX))
        mesh.add_quad((x1, yi, VENT_Z_MIN), (x1, yi, VENT_Z_MAX), (x1, yo, VENT_Z_MAX), (x1, yo, VENT_Z_MIN))

    # West wall (-X): X from -HALF_OUTER_X to -HALF_CAVITY_X
    for y0, y1 in VENT_Y_RANGES:
        xo, xi = -HALF_OUTER_X, -HALF_CAVITY_X
        # Bottom sill (+Z normal)
        mesh.add_quad((xo, y0, VENT_Z_MIN), (xi, y0, VENT_Z_MIN), (xi, y1, VENT_Z_MIN), (xo, y1, VENT_Z_MIN))
        # Top lintel (-Z normal)
        mesh.add_quad((xo, y0, VENT_Z_MAX), (xo, y1, VENT_Z_MAX), (xi, y1, VENT_Z_MAX), (xi, y0, VENT_Z_MAX))
        # South jamb at y0 (+Y normal, facing into slot)
        mesh.add_quad((xo, y0, VENT_Z_MIN), (xo, y0, VENT_Z_MAX), (xi, y0, VENT_Z_MAX), (xi, y0, VENT_Z_MIN))
        # North jamb at y1 (-Y normal, facing into slot)
        mesh.add_quad((xo, y1, VENT_Z_MIN), (xi, y1, VENT_Z_MIN), (xi, y1, VENT_Z_MAX), (xo, y1, VENT_Z_MAX))

    # East wall (+X): X from +HALF_CAVITY_X to +HALF_OUTER_X
    for y0, y1 in VENT_Y_RANGES:
        xi, xo = HALF_CAVITY_X, HALF_OUTER_X
        # Bottom sill (+Z normal)
        mesh.add_quad((xi, y0, VENT_Z_MIN), (xo, y0, VENT_Z_MIN), (xo, y1, VENT_Z_MIN), (xi, y1, VENT_Z_MIN))
        # Top lintel (-Z normal)
        mesh.add_quad((xi, y0, VENT_Z_MAX), (xi, y1, VENT_Z_MAX), (xo, y1, VENT_Z_MAX), (xo, y0, VENT_Z_MAX))
        # South jamb at y0 (+Y normal, facing into slot)
        mesh.add_quad((xi, y0, VENT_Z_MIN), (xi, y0, VENT_Z_MAX), (xo, y0, VENT_Z_MAX), (xo, y0, VENT_Z_MIN))
        # North jamb at y1 (-Y normal, facing into slot)
        mesh.add_quad((xi, y1, VENT_Z_MIN), (xo, y1, VENT_Z_MIN), (xo, y1, VENT_Z_MAX), (xi, y1, VENT_Z_MAX))

    # --------------------------------------------------------------------------
    # 4. UPPER SOLID WALL SECTION + SMOOTH TOP OUTER FILLET + INNER LEAD-IN
    # --------------------------------------------------------------------------
    z_top_fillet_start = OUTER_Z - R_TOP
    z_inner_chamfer_start = OUTER_Z - CHAMFER_INNER_TOP

    mesh.add_extruded_wall(outer_full, VENT_Z_MAX, z_top_fillet_start, is_outer_wall=True)
    mesh.add_extruded_wall(inner_full, VENT_Z_MAX, z_inner_chamfer_start, is_outer_wall=False)

    top_rings: List[Tuple[float, List[Tuple[float, float]]]] = [(z_top_fillet_start, outer_full)]
    for k in range(1, SEG_TOP + 1):
        theta = (math.pi / 2.0) * (k / SEG_TOP)
        inset_k = R_TOP * (1.0 - math.cos(theta))
        z_k = z_top_fillet_start + R_TOP * math.sin(theta)
        c_k, _ = make_outer_contour(inset=inset_k)
        top_rings.append((z_k, c_k))

    for k in range(SEG_TOP):
        z0, c0 = top_rings[k]
        z1, c1 = top_rings[k + 1]
        mesh.add_lofted_contour_wall(c0, z0, c1, z1, is_outer_wall=True)

    inner_top, _ = make_inner_contour(expand=CHAMFER_INNER_TOP)
    mesh.add_lofted_contour_wall(
        inner_full, z_inner_chamfer_start, inner_top, OUTER_Z, is_outer_wall=False
    )

    mesh.add_horizontal_face(top_rings[-1][1], holes=[inner_top], z=OUTER_Z, facing_up=True)

    return mesh


def write_openscad(filepath: str) -> None:
    """Writes an editable parametric OpenSCAD source matching the v5 mesh."""
    scad = f"""// Parametric 3D-Printable Electromagnet Housing v5 (PETG, Zero Supports)
// 4-sided cooling vents (12 slots total, 26.0 mm tall), full 12-edge fillets
// All dimensions in millimeters (mm)

$fn = 36;

// --- Primary Parameters ---
magnet_narrow_x = {PARAMS["magnet_narrow_x"]};
magnet_wide_y   = {PARAMS["magnet_wide_y"]};
magnet_depth_z  = {PARAMS["magnet_depth_z"]};
fit_clearance   = {PARAMS["fit_clearance"]};

wall = {WALL};

r_vert          = {R_VERT};
r_top           = {R_TOP};
chamfer_in_top  = {CHAMFER_INNER_TOP};
bot_inset       = {BOT_INSET};
bot_height      = {BOT_HEIGHT};

vent_count = {VENT_COUNT};
vent_w     = {VENT_W};
vent_h     = {VENT_H};

cutout_lx       = {CUTOUT_LX};
cutout_wy       = {CUTOUT_WY};
cutout_margin_y = {CUTOUT_MARGIN_Y};

// --- Derived Dimensions ---
cavity_x = magnet_narrow_x + fit_clearance; // {CAVITY_X} mm
cavity_y = magnet_wide_y + fit_clearance;   // {CAVITY_Y} mm
cavity_z = magnet_depth_z + fit_clearance;  // {CAVITY_Z} mm

outer_x = cavity_x + 2 * wall;              // {OUTER_X} mm
outer_y = cavity_y + 2 * wall;              // {OUTER_Y} mm
outer_z = cavity_z + wall;                  // {OUTER_Z} mm

vent_gap_x = (cavity_x - vent_count * vent_w) / (vent_count + 1);
vent_gap_y = (cavity_y - vent_count * vent_w) / (vent_count + 1);
cavity_z_mid = wall + cavity_z / 2;

module rounded_rect_2d(w, d, r) {{
    offset(r = r)
        square([w - 2 * r, d - 2 * r], center = true);
}}

module outer_body() {{
    hull() {{
        linear_extrude(height = 0.01)
            rounded_rect_2d(outer_x - 2 * bot_inset, outer_y - 2 * bot_inset, r_vert - bot_inset);
        translate([0, 0, bot_height])
            linear_extrude(height = 0.01)
                rounded_rect_2d(outer_x, outer_y, r_vert);
    }}
    translate([0, 0, bot_height])
        linear_extrude(height = outer_z - bot_height - r_top)
            rounded_rect_2d(outer_x, outer_y, r_vert);
    minkowski() {{
        translate([0, 0, outer_z - r_top])
            linear_extrude(height = 0.01)
                rounded_rect_2d(outer_x - 2 * r_top, outer_y - 2 * r_top, r_vert - r_top);
        intersection() {{
            sphere(r = r_top);
            translate([-r_top - 1, -r_top - 1, 0])
                cube([2 * r_top + 2, 2 * r_top + 2, r_top + 1]);
        }}
    }}
}}

difference() {{
    outer_body();

    // Internal cavity (open at top Z = outer_z)
    translate([-cavity_x / 2, -cavity_y / 2, wall])
        cube([cavity_x, cavity_y, cavity_z + 1]);

    // Inner top lead-in chamfer
    hull() {{
        translate([-cavity_x / 2, -cavity_y / 2, outer_z - chamfer_in_top])
            cube([cavity_x, cavity_y, 0.01]);
        translate([-(cavity_x / 2 + chamfer_in_top), -(cavity_y / 2 + chamfer_in_top), outer_z])
            cube([cavity_x + 2 * chamfer_in_top, cavity_y + 2 * chamfer_in_top, 0.01]);
    }}

    // 3 vertical cooling vent slots on South (-Y) and North (+Y) walls
    for (i = [0 : vent_count - 1]) {{
        x_pos = -cavity_x / 2 + vent_gap_x + i * (vent_w + vent_gap_x);
        translate([x_pos, -outer_y / 2 - 1, cavity_z_mid - vent_h / 2])
            cube([vent_w, outer_y + 2, vent_h]);
    }}

    // 3 vertical cooling vent slots on West (-X) and East (+X) walls
    for (i = [0 : vent_count - 1]) {{
        y_pos = -cavity_y / 2 + vent_gap_y + i * (vent_w + vent_gap_y);
        translate([-outer_x / 2 - 1, y_pos, cavity_z_mid - vent_h / 2])
            cube([outer_x + 2, vent_w, vent_h]);
    }}

    // Bottom wall wire/terminal cutout near +Y wall
    translate([-cutout_lx / 2, cavity_y / 2 - cutout_margin_y - cutout_wy, -1])
        cube([cutout_lx, cutout_wy, wall + 2]);
}}
"""
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(scad)


def main() -> None:
    out_stl = os.path.join(SCRIPT_DIR, "electromagnet_housing.stl")
    out_3mf = os.path.join(SCRIPT_DIR, "electromagnet_housing.3mf")
    out_scad = os.path.join(SCRIPT_DIR, "electromagnet_housing.scad")

    mesh = build_housing_mesh()
    report = mesh.verify_topology()
    print("Topology verification:", report)
    assert report["is_watertight_manifold"], f"Mesh is not watertight manifold: {report}"

    mesh.export_binary_stl(out_stl, header_text="Electromagnet Housing v5 31.0x34.0x40.5mm PETG")
    mesh.export_3mf(out_3mf, part_name="Electromagnet_Housing_v5")
    write_openscad(out_scad)

    print(f"Exported STL:  {out_stl}")
    print(f"Exported 3MF:  {out_3mf}")
    print(f"Exported SCAD: {out_scad}")


if __name__ == "__main__":
    main()
