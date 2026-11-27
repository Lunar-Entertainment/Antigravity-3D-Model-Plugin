// Parametric 3D-Printable Electromagnet Housing v2 (PETG, Zero Supports)
// Print orientation: closed bottom wall flat on build plate (Z = 0), open face up (+Z)
// All dimensions in millimeters (mm)

$fn = 36;

// --- Primary Parameters ---
magnet_narrow_x = 26.5;
magnet_wide_y   = 33.5;
magnet_depth_z  = 33.0;
fit_clearance   = 0.5;

wall = 2.5;

r_vert          = 2.0;        // Vertical outer corner fillet radius
r_top           = 1.0;         // Top outer perimeter fillet radius
chamfer_in_top  = 0.4; // Inner top lead-in chamfer
bot_inset       = 0.6;     // Bottom 45-deg blended fillet inset
bot_height      = 1.0;    // Bottom blended fillet height

vent_count = 3;         // Cooling slots per narrower wall
vent_w     = 2.0;             // Vent width along X
vent_h     = 18.0;             // Vent height along Z

cutout_lx       = 15.0;     // Bottom cutout length along X (parallel to narrower wall)
cutout_wy       = 6.0;     // Bottom cutout width along Y
cutout_margin_y = 4.5; // Margin from inner +Y narrower wall

// --- Derived Dimensions ---
cavity_x = magnet_narrow_x + fit_clearance; // 27.0 mm
cavity_y = magnet_wide_y + fit_clearance;   // 34.0 mm
cavity_z = magnet_depth_z + fit_clearance;  // 33.5 mm

outer_x = cavity_x + 2 * wall;              // 32.0 mm
outer_y = cavity_y + 2 * wall;              // 39.0 mm
outer_z = cavity_z + wall;                  // 36.0 mm

vent_gap = (cavity_x - vent_count * vent_w) / (vent_count + 1);
cavity_z_mid = wall + cavity_z / 2;

module rounded_rect_2d(w, d, r) {
    offset(r = r)
        square([w - 2 * r, d - 2 * r], center = true);
}

module outer_body() {
    // Bottom 45-deg blended transition (flat at Z = 0)
    hull() {
        linear_extrude(height = 0.01)
            rounded_rect_2d(outer_x - 2 * bot_inset, outer_y - 2 * bot_inset, r_vert - bot_inset);
        translate([0, 0, bot_height])
            linear_extrude(height = 0.01)
                rounded_rect_2d(outer_x, outer_y, r_vert);
    }
    // Main vertical body
    translate([0, 0, bot_height])
        linear_extrude(height = outer_z - bot_height - r_top)
            rounded_rect_2d(outer_x, outer_y, r_vert);
    // Top outer circular fillet
    minkowski() {
        translate([0, 0, outer_z - r_top])
            linear_extrude(height = 0.01)
                rounded_rect_2d(outer_x - 2 * r_top, outer_y - 2 * r_top, r_vert - r_top);
        intersection() {
            sphere(r = r_top);
            translate([-r_top - 1, -r_top - 1, 0])
                cube([2 * r_top + 2, 2 * r_top + 2, r_top + 1]);
        }
    }
}

difference() {
    outer_body();

    // Internal cavity (open at top Z = outer_z)
    translate([-cavity_x / 2, -cavity_y / 2, wall])
        cube([cavity_x, cavity_y, cavity_z + 1]);

    // Inner top lead-in chamfer
    hull() {
        translate([-cavity_x / 2, -cavity_y / 2, outer_z - chamfer_in_top])
            cube([cavity_x, cavity_y, 0.01]);
        translate([-(cavity_x / 2 + chamfer_in_top), -(cavity_y / 2 + chamfer_in_top), outer_z])
            cube([cavity_x + 2 * chamfer_in_top, cavity_y + 2 * chamfer_in_top, 0.01]);
    }

    // 3 vertical cooling vent slots on both NARROWER walls (Y = +/- outer_y/2)
    for (i = [0 : vent_count - 1]) {
        x_pos = -cavity_x / 2 + vent_gap + i * (vent_w + vent_gap);
        translate([x_pos, -outer_y / 2 - 1, cavity_z_mid - vent_h / 2])
            cube([vent_w, outer_y + 2, vent_h]);
    }

    // Bottom wall wire/terminal cutout near +Y narrower-wall edge
    translate([-cutout_lx / 2, cavity_y / 2 - cutout_margin_y - cutout_wy, -1])
        cube([cutout_lx, cutout_wy, wall + 2]);
}
