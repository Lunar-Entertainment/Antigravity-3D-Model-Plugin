#!/usr/bin/env python3
"""
Parametric 3D-Printable Electromagnet Housing v2 (PETG, Zero Supports)

Revisions applied:
  1. Internal cavity sized to fit 30.5 x 33.5 x 42.5 mm electromagnet + holder
     with +0.5 mm PETG fit clearance (cavity = 31.0 x 34.0 x 43.0 mm).
  2. Print orientation: standing upright on the closed bottom wall (Z = 0) with
     the open front face pointing up (+Z) -> ZERO roof bridging and ZERO supports.
  3. Cooling vents (3x vertical slots, 2.0 x 18.0 mm) moved to the two NARROWER
     side walls (Y = +/-19.5 mm, 36.0 mm outer width), centered along width & depth.
  4. Bottom wire/terminal cutout (6.0 x 10.0 mm) moved to the NARROWER-wall side
     edge (+Y side, centered along X).
  5. Smooth fillets on ALL 12 outer edges:
     - 2.0 mm circular fillets on all 4 vertical corners
     - 1.0 mm circular fillets around the entire top outer rim (+ 0.4 mm inner lead-in chamfer)
     - 0.6 mm / 1.0 mm 45-deg-to-0-deg tangent-blended bottom fillet around the entire
       bottom perimeter (flat Z=0 bed contact, max 45 deg overhang, zero elephant's foot).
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
    # Nominal electromagnet + holder size (v3: height matches v2 width 36.0 mm; width shortened to 32.0 mm)
    "magnet_narrow_x": 26.5,     # + 0.5 clearance -> 27.0 mm cavity -> 32.0 mm outer width
    "magnet_wide_y": 33.5,       # + 0.5 clearance -> 34.0 mm cavity -> 39.0 mm outer depth
    "magnet_depth_z": 33.0,      # + 0.5 clearance -> 33.5 mm cavity -> 36.0 mm outer height (= v2 width)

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

    # Cooling vents on the two NARROWER walls (Y = +/- outer_y/2)
    "vent_count": 3,
    "vent_width_x": 2.0,
    "vent_height_z": 18.0,

    # Bottom/back wall wire & rear terminal tab cutout (wider horizontally, moved down 3.0 mm)
    "cutout_length_x": 15.0,     # widened horizontally from 10.0 -> 15.0 mm (parallel to narrower wall)
    "cutout_width_y": 6.0,       # unchanged vertically (6.0 mm)
    "cutout_edge_margin_y": 4.5, # moved down 3.0 mm from 1.5 -> 4.5 mm from inner +Y wall
}

# ==============================================================================
# DERIVED DIMENSIONS
# ==============================================================================
CAVITY_X = PARAMS["magnet_narrow_x"] + PARAMS["fit_clearance"]  # 31.0 mm (narrower)
CAVITY_Y = PARAMS["magnet_wide_y"] + PARAMS["fit_clearance"]    # 34.0 mm (wider)
CAVITY_Z = PARAMS["magnet_depth_z"] + PARAMS["fit_clearance"]   # 43.0 mm (depth)
WALL = PARAMS["wall_thickness"]                                  # 2.5 mm

OUTER_X = CAVITY_X + 2.0 * WALL   # 36.0 mm
OUTER_Y = CAVITY_Y + 2.0 * WALL   # 39.0 mm
OUTER_Z = CAVITY_Z + WALL         # 45.5 mm (bottom closed, top open)

HALF_OUTER_X = OUTER_X / 2.0      # 18.0 mm
HALF_OUTER_Y = OUTER_Y / 2.0      # 19.5 mm
HALF_CAVITY_X = CAVITY_X / 2.0    # 15.5 mm
HALF_CAVITY_Y = CAVITY_Y / 2.0    # 17.0 mm

R_VERT = PARAMS["vertical_corner_fillet_r"]
SEG_VERT = PARAMS["vertical_corner_segments"]
R_TOP = PARAMS["top_outer_fillet_r"]
SEG_TOP = PARAMS["top_outer_fillet_segments"]
CHAMFER_INNER_TOP = PARAMS["top_inner_leadin_chamfer"]
BOT_INSET = PARAMS["bottom_blended_fillet_inset"]
BOT_HEIGHT = PARAMS["bottom_blended_fillet_height"]
SEG_BOT = PARAMS["bottom_blended_segments"]

# Cooling vents on narrower walls (Y = +/- HALF_OUTER_Y), evenly spaced across CAVITY_X
VENT_COUNT = PARAMS["vent_count"]
VENT_W = PARAMS["vent_width_x"]
VENT_H = PARAMS["vent_height_z"]
VENT_GAP = (CAVITY_X - VENT_COUNT * VENT_W) / (VENT_COUNT + 1)  # 6.25 mm
VENT_X_RANGES = [
    (
        -HALF_CAVITY_X + VENT_GAP + i * (VENT_W + VENT_GAP),
        -HALF_CAVITY_X + VENT_GAP + i * (VENT_W + VENT_GAP) + VENT_W,
    )
    for i in range(VENT_COUNT)
]
CAVITY_Z_MID = WALL + CAVITY_Z / 2.0  # 24.0 mm
VENT_Z_MIN = CAVITY_Z_MID - VENT_H / 2.0  # 15.0 mm
VENT_Z_MAX = CAVITY_Z_MID + VENT_H / 2.0  # 33.0 mm

# Bottom wall cutout near +Y narrower-wall edge, centered along X
CUTOUT_LX = PARAMS["cutout_length_x"]
CUTOUT_WY = PARAMS["cutout_width_y"]
CUTOUT_MARGIN_Y = PARAMS["cutout_edge_margin_y"]
CUTOUT_X_MIN = -CUTOUT_LX / 2.0                                  # -5.0 mm
CUTOUT_X_MAX = +CUTOUT_LX / 2.0                                  # +5.0 mm
CUTOUT_Y_MAX = HALF_CAVITY_Y - CUTOUT_MARGIN_Y                   # +15.5 mm
CUTOUT_Y_MIN = CUTOUT_Y_MAX - CUTOUT_WY                          # +9.5 mm


def make_outer_contour(inset: float = 0.0) -> Tuple[List[Tuple[float, float]], List[int], List[int]]:
    """
    Returns (ccw_contour, south_vent_edge_indices, north_vent_edge_indices) for the
    outer rounded rectangle inset horizontally by `inset` mm.

    Includes the exact vent X-breakpoints on both the south (-Y) and north (+Y)
    flat edges so vertical wall strata share exact vertices with zero T-junctions.
    """
    hx = HALF_OUTER_X - inset
    hy = HALF_OUTER_Y - inset
    r = max(0.1, R_VERT - inset)

    cx_p = hx - r
    cy_p = hy - r

    pts: List[Tuple[float, float]] = []
    south_vent_edges: List[int] = []
    north_vent_edges: List[int] = []

    # 1. Bottom-right corner arc (-90 deg to 0 deg)
    for k in range(SEG_VERT + 1):
        ang = -math.pi / 2.0 + (math.pi / 2.0) * (k / SEG_VERT)
        pts.append((cx_p + r * math.cos(ang), -cy_p + r * math.sin(ang)))

    # 2. Top-right corner arc (0 deg to +90 deg)
    for k in range(SEG_VERT + 1):
        ang = (math.pi / 2.0) * (k / SEG_VERT)
        pts.append((cx_p + r * math.cos(ang), cy_p + r * math.sin(ang)))

    # 3. North (+Y) flat edge going right-to-left: insert vent X-breakpoints in descending order
    for x0, x1 in reversed(VENT_X_RANGES):
        idx_start = len(pts)
        pts.append((x1, hy))
        pts.append((x0, hy))
        north_vent_edges.append(idx_start)  # edge from (x1, hy) -> (x0, hy)

    # 4. Top-left corner arc (+90 deg to +180 deg)
    for k in range(SEG_VERT + 1):
        ang = math.pi / 2.0 + (math.pi / 2.0) * (k / SEG_VERT)
        pts.append((-cx_p + r * math.cos(ang), cy_p + r * math.sin(ang)))

    # 5. Bottom-left corner arc (+180 deg to +270 deg)
    for k in range(SEG_VERT + 1):
        ang = math.pi + (math.pi / 2.0) * (k / SEG_VERT)
        pts.append((-cx_p + r * math.cos(ang), -cy_p + r * math.sin(ang)))

    # 6. South (-Y) flat edge going left-to-right: insert vent X-breakpoints in ascending order
    for x0, x1 in VENT_X_RANGES:
        idx_start = len(pts)
        pts.append((x0, -hy))
        pts.append((x1, -hy))
        south_vent_edges.append(idx_start)  # edge from (x0, -hy) -> (x1, -hy)

    return pts, south_vent_edges, north_vent_edges


def make_inner_contour(expand: float = 0.0) -> Tuple[List[Tuple[float, float]], List[int], List[int]]:
    """
    Returns (ccw_contour, south_vent_edge_indices, north_vent_edge_indices) for the
    crisp 90-deg internal cavity rectangle expanded horizontally by `expand` mm.
    Includes exact vent X-breakpoints on both south (-Y) and north (+Y) walls.
    """
    hx = HALF_CAVITY_X + expand
    hy = HALF_CAVITY_Y + expand

    pts: List[Tuple[float, float]] = []
    south_vent_edges: List[int] = []
    north_vent_edges: List[int] = []

    # Start bottom-right, go CCW
    pts.append((hx, -hy))
    pts.append((hx, hy))

    # North (+Y) inner wall right-to-left
    for x0, x1 in reversed(VENT_X_RANGES):
        idx_start = len(pts)
        pts.append((x1, hy))
        pts.append((x0, hy))
        north_vent_edges.append(idx_start)

    pts.append((-hx, hy))
    pts.append((-hx, -hy))

    # South (-Y) inner wall left-to-right
    for x0, x1 in VENT_X_RANGES:
        idx_start = len(pts)
        pts.append((x0, -hy))
        pts.append((x1, -hy))
        south_vent_edges.append(idx_start)

    return pts, south_vent_edges, north_vent_edges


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
    #    Quadratic Bezier profile starting at 45 deg at Z=0 and reaching 0 deg
    #    tangent to the vertical wall at Z=BOT_HEIGHT. Max overhang = 45.0 deg!
    # --------------------------------------------------------------------------
    # Control points in (inset, z):
    #   P0 = (BOT_INSET, 0.0)
    #   P1 = (0.0, BOT_INSET)   -> initial slope dz/d(-inset) = 1.0 (exact 45 deg!)
    #   P2 = (0.0, BOT_HEIGHT)  -> final slope vertical (0 deg overhang!)
    bot_rings: List[Tuple[float, List[Tuple[float, float]]]] = []
    for k in range(SEG_BOT + 1):
        t = k / SEG_BOT
        om = 1.0 - t
        inset_k = (om * om) * BOT_INSET
        z_k = 2.0 * om * t * BOT_INSET + (t * t) * BOT_HEIGHT
        c_k, _, _ = make_outer_contour(inset=inset_k)
        bot_rings.append((z_k, c_k))

    # Flat bottom face at Z = 0.0 with wire/terminal cutout hole
    mesh.add_horizontal_face(bot_rings[0][1], holes=[cutout_contour], z=0.0, facing_up=False)

    # Bottom wire/terminal cutout inner vertical wall (Z = 0.0 -> WALL)
    mesh.add_extruded_wall(cutout_contour, 0.0, WALL, is_outer_wall=False)

    # Loft bottom blended fillet outer rings
    for k in range(SEG_BOT):
        z0, c0 = bot_rings[k]
        z1, c1 = bot_rings[k + 1]
        mesh.add_lofted_contour_wall(c0, z0, c1, z1, is_outer_wall=True)

    # Full vertical outer & inner contours
    outer_full, out_south_vents, out_north_vents = make_outer_contour(inset=0.0)
    inner_full, in_south_vents, in_north_vents = make_inner_contour(expand=0.0)

    # --------------------------------------------------------------------------
    # 2. LOWER SOLID WALL SECTION (Z = BOT_HEIGHT -> VENT_Z_MIN)
    # --------------------------------------------------------------------------
    # Outer wall from Z = BOT_HEIGHT to Z = VENT_Z_MIN
    mesh.add_extruded_wall(outer_full, BOT_HEIGHT, VENT_Z_MIN, is_outer_wall=True)

    # Internal cavity floor at Z = WALL with cutout hole
    mesh.add_horizontal_face(inner_full, holes=[cutout_contour], z=WALL, facing_up=True)

    # Inner cavity wall from Z = WALL to Z = VENT_Z_MIN
    mesh.add_extruded_wall(inner_full, WALL, VENT_Z_MIN, is_outer_wall=False)

    # --------------------------------------------------------------------------
    # 3. VENTED WALL SECTION (Z = VENT_Z_MIN -> VENT_Z_MAX)
    #    3 vertical vent slots on both narrower walls (Y = -HALF_OUTER_Y & +HALF_OUTER_Y)
    # --------------------------------------------------------------------------
    out_skip = set(out_south_vents + out_north_vents)
    in_skip = set(in_south_vents + in_north_vents)

    add_extruded_wall_with_skips(
        mesh, outer_full, VENT_Z_MIN, VENT_Z_MAX, out_skip, is_outer_wall=True
    )
    add_extruded_wall_with_skips(
        mesh, inner_full, VENT_Z_MIN, VENT_Z_MAX, in_skip, is_outer_wall=False
    )

    # Emit exact vent slot tunnels (sill, lintel, left jamb, right jamb)
    # South narrower wall (-Y): Y goes from -HALF_OUTER_Y (outer) to -HALF_CAVITY_Y (inner)
    for x0, x1 in VENT_X_RANGES:
        yo = -HALF_OUTER_Y
        yi = -HALF_CAVITY_Y
        # Bottom sill (+Z normal)
        mesh.add_quad((x0, yo, VENT_Z_MIN), (x1, yo, VENT_Z_MIN), (x1, yi, VENT_Z_MIN), (x0, yi, VENT_Z_MIN))
        # Top lintel (-Z normal)
        mesh.add_quad((x0, yo, VENT_Z_MAX), (x0, yi, VENT_Z_MAX), (x1, yi, VENT_Z_MAX), (x1, yo, VENT_Z_MAX))
        # Left jamb at x0 (+X normal, facing into slot)
        mesh.add_quad((x0, yo, VENT_Z_MIN), (x0, yi, VENT_Z_MIN), (x0, yi, VENT_Z_MAX), (x0, yo, VENT_Z_MAX))
        # Right jamb at x1 (-X normal, facing into slot)
        mesh.add_quad((x1, yo, VENT_Z_MIN), (x1, yo, VENT_Z_MAX), (x1, yi, VENT_Z_MAX), (x1, yi, VENT_Z_MIN))

    # North narrower wall (+Y): Y goes from +HALF_CAVITY_Y (inner) to +HALF_OUTER_Y (outer)
    for x0, x1 in VENT_X_RANGES:
        yi = HALF_CAVITY_Y
        yo = HALF_OUTER_Y
        # Bottom sill (+Z normal)
        mesh.add_quad((x0, yi, VENT_Z_MIN), (x1, yi, VENT_Z_MIN), (x1, yo, VENT_Z_MIN), (x0, yo, VENT_Z_MIN))
        # Top lintel (-Z normal)
        mesh.add_quad((x0, yi, VENT_Z_MAX), (x0, yo, VENT_Z_MAX), (x1, yo, VENT_Z_MAX), (x1, yi, VENT_Z_MAX))
        # Left jamb at x0 (+X normal, facing into slot)
        mesh.add_quad((x0, yi, VENT_Z_MIN), (x0, yo, VENT_Z_MIN), (x0, yo, VENT_Z_MAX), (x0, yi, VENT_Z_MAX))
        # Right jamb at x1 (-X normal, facing into slot)
        mesh.add_quad((x1, yi, VENT_Z_MIN), (x1, yi, VENT_Z_MAX), (x1, yo, VENT_Z_MAX), (x1, yo, VENT_Z_MIN))

    # --------------------------------------------------------------------------
    # 4. UPPER SOLID WALL SECTION + SMOOTH TOP OUTER FILLET + INNER LEAD-IN
    # --------------------------------------------------------------------------
    z_top_fillet_start = OUTER_Z - R_TOP
    z_inner_chamfer_start = OUTER_Z - CHAMFER_INNER_TOP

    mesh.add_extruded_wall(outer_full, VENT_Z_MAX, z_top_fillet_start, is_outer_wall=True)
    mesh.add_extruded_wall(inner_full, VENT_Z_MAX, z_inner_chamfer_start, is_outer_wall=False)

    # Top outer circular fillet (quarter-circle of radius R_TOP, 0 deg overhang!)
    top_rings: List[Tuple[float, List[Tuple[float, float]]]] = [(z_top_fillet_start, outer_full)]
    for k in range(1, SEG_TOP + 1):
        theta = (math.pi / 2.0) * (k / SEG_TOP)
        inset_k = R_TOP * (1.0 - math.cos(theta))
        z_k = z_top_fillet_start + R_TOP * math.sin(theta)
        c_k, _, _ = make_outer_contour(inset=inset_k)
        top_rings.append((z_k, c_k))

    for k in range(SEG_TOP):
        z0, c0 = top_rings[k]
        z1, c1 = top_rings[k + 1]
        mesh.add_lofted_contour_wall(c0, z0, c1, z1, is_outer_wall=True)

    # Inner top 45-deg lead-in chamfer (for smooth electromagnet insertion)
    inner_top, _, _ = make_inner_contour(expand=CHAMFER_INNER_TOP)
    mesh.add_lofted_contour_wall(
        inner_full, z_inner_chamfer_start, inner_top, OUTER_Z, is_outer_wall=False
    )

    # Top open rim face at Z = OUTER_Z
    mesh.add_horizontal_face(top_rings[-1][1], holes=[inner_top], z=OUTER_Z, facing_up=True)

    return mesh


def write_openscad(filepath: str) -> None:
    """Writes an editable parametric OpenSCAD source matching the v2 mesh."""
    scad = f"""// Parametric 3D-Printable Electromagnet Housing v2 (PETG, Zero Supports)
// Print orientation: closed bottom wall flat on build plate (Z = 0), open face up (+Z)
// All dimensions in millimeters (mm)

$fn = 36;

// --- Primary Parameters ---
magnet_narrow_x = {PARAMS["magnet_narrow_x"]};
magnet_wide_y   = {PARAMS["magnet_wide_y"]};
magnet_depth_z  = {PARAMS["magnet_depth_z"]};
fit_clearance   = {PARAMS["fit_clearance"]};

wall = {WALL};

r_vert          = {R_VERT};        // Vertical outer corner fillet radius
r_top           = {R_TOP};         // Top outer perimeter fillet radius
chamfer_in_top  = {CHAMFER_INNER_TOP}; // Inner top lead-in chamfer
bot_inset       = {BOT_INSET};     // Bottom 45-deg blended fillet inset
bot_height      = {BOT_HEIGHT};    // Bottom blended fillet height

vent_count = {VENT_COUNT};         // Cooling slots per narrower wall
vent_w     = {VENT_W};             // Vent width along X
vent_h     = {VENT_H};             // Vent height along Z

cutout_lx       = {CUTOUT_LX};     // Bottom cutout length along X (parallel to narrower wall)
cutout_wy       = {CUTOUT_WY};     // Bottom cutout width along Y
cutout_margin_y = {CUTOUT_MARGIN_Y}; // Margin from inner +Y narrower wall

// --- Derived Dimensions ---
cavity_x = magnet_narrow_x + fit_clearance; // {CAVITY_X} mm
cavity_y = magnet_wide_y + fit_clearance;   // {CAVITY_Y} mm
cavity_z = magnet_depth_z + fit_clearance;  // {CAVITY_Z} mm

outer_x = cavity_x + 2 * wall;              // {OUTER_X} mm
outer_y = cavity_y + 2 * wall;              // {OUTER_Y} mm
outer_z = cavity_z + wall;                  // {OUTER_Z} mm

vent_gap = (cavity_x - vent_count * vent_w) / (vent_count + 1);
cavity_z_mid = wall + cavity_z / 2;

module rounded_rect_2d(w, d, r) {{
    offset(r = r)
        square([w - 2 * r, d - 2 * r], center = true);
}}

module outer_body() {{
    // Bottom 45-deg blended transition (flat at Z = 0)
    hull() {{
        linear_extrude(height = 0.01)
            rounded_rect_2d(outer_x - 2 * bot_inset, outer_y - 2 * bot_inset, r_vert - bot_inset);
        translate([0, 0, bot_height])
            linear_extrude(height = 0.01)
                rounded_rect_2d(outer_x, outer_y, r_vert);
    }}
    // Main vertical body
    translate([0, 0, bot_height])
        linear_extrude(height = outer_z - bot_height - r_top)
            rounded_rect_2d(outer_x, outer_y, r_vert);
    // Top outer circular fillet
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

    // 3 vertical cooling vent slots on both NARROWER walls (Y = +/- outer_y/2)
    for (i = [0 : vent_count - 1]) {{
        x_pos = -cavity_x / 2 + vent_gap + i * (vent_w + vent_gap);
        translate([x_pos, -outer_y / 2 - 1, cavity_z_mid - vent_h / 2])
            cube([vent_w, outer_y + 2, vent_h]);
    }}

    // Bottom wall wire/terminal cutout near +Y narrower-wall edge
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

    mesh.export_binary_stl(out_stl, header_text="Electromagnet Housing v3 32.0x39.0x36.0mm PETG")
    mesh.export_3mf(out_3mf, part_name="Electromagnet_Housing_v3")
    write_openscad(out_scad)

    print(f"Exported STL:  {out_stl}")
    print(f"Exported 3MF:  {out_3mf}")
    print(f"Exported SCAD: {out_scad}")


if __name__ == "__main__":
    main()
