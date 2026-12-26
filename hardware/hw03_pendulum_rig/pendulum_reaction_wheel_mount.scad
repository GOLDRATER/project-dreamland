// Project Dreamland v11.1 — HW-03 Parametric Rotary Pendulum / Reaction-Wheel Mount
// OpenSCAD source for 3D-printable PETG/PLA test rig (all dimensions in millimeters).
// Supports:
//   - Arduino UNO R4 WiFi standoff bay (68.6 x 53.3 mm PCB, standard M3 hole pattern)
//   - 25 mm / 37 mm brushed DC gearmotor flange (configurable motor_od)
//   - AS5600 12-bit magnetic rotary encoder bracket with 1.5 mm diametric magnet air-gap
//   - Removable rotary pendulum arm OR symmetric reaction-wheel flywheel hub
// Zero PII. Zero secrets. Open-source hardware (CC-BY-SA-4.0 / Apache-2.0 compatible).

$fn = 64;

// ---- Configurable Parameters (mm) ----
base_length_x       = 190.0;
base_width_y        = 110.0;
base_thickness_z    = 6.0;

tower_height_z      = 105.0;
tower_thickness_x   = 12.0;
tower_width_y       = 64.0;
shaft_center_z      = 72.0;

motor_od            = 37.0;
motor_pilot_d       = 12.6;
motor_bolt_bcd      = 31.0;
motor_bolt_d        = 3.4;   // M3 clearance
motor_bolt_count    = 6;

as5600_pcb_size     = 23.2;
as5600_hole_pitch   = 17.8;
as5600_hole_d       = 2.6;   // M2.5 clearance
magnet_air_gap      = 1.5;   // AS5600 nominal 0.5..3.0 mm air-gap
magnet_carrier_d    = 10.0;
shaft_d             = 6.0;

arm_length          = 95.0;
arm_width           = 16.0;
arm_thickness       = 6.0;
flywheel_od         = 96.0;
flywheel_rim_width  = 14.0;
flywheel_rim_thick  = 10.0;

// UNO R4 WiFi mounting holes (relative to PCB corner)
uno_pcb_len         = 68.6;
uno_pcb_wid         = 53.3;
uno_standoff_h      = 7.0;
uno_holes = [
    [14.0, 2.5],
    [15.3, 50.8],
    [66.0, 7.6],
    [66.0, 35.5]
];

// Choose exported part: "assembly", "base_tower", "pendulum_arm", "flywheel", "as5600_bracket"
part = "assembly";

module base_and_tower() {
    difference() {
        union() {
            // Flat rigid baseplate
            cube([base_length_x, base_width_y, base_thickness_z]);

            // Vertical motor / bearing tower
            translate([38.0, (base_width_y - tower_width_y) / 2, base_thickness_z])
                cube([tower_thickness_x, tower_width_y, tower_height_z]);

            // Triangular gussets for torsional stiffness under active braking
            for (gy = [(base_width_y - tower_width_y) / 2, (base_width_y + tower_width_y) / 2 - 6.0]) {
                translate([50.0, gy, base_thickness_z])
                    rotate([-90, 0, 0])
                        linear_extrude(height = 6.0)
                            polygon(points = [[0, 0], [42.0, 0], [0, -52.0]]);
            }

            // UNO R4 WiFi standoffs
            translate([106.0, (base_width_y - uno_pcb_wid) / 2, base_thickness_z]) {
                for (p = uno_holes) {
                    translate([p[0], p[1], 0])
                        cylinder(h = uno_standoff_h, d = 6.5);
                }
            }
        }

        // Shaft pilot bore
        translate([37.0, base_width_y / 2, shaft_center_z])
            rotate([0, 90, 0])
                cylinder(h = tower_thickness_x + 2.0, d = motor_pilot_d);

        // Motor flange M3 bolt circle
        for (i = [0 : motor_bolt_count - 1]) {
            ang = i * (360 / motor_bolt_count);
            translate([37.0, base_width_y / 2 + (motor_bolt_bcd / 2) * cos(ang), shaft_center_z + (motor_bolt_bcd / 2) * sin(ang)])
                rotate([0, 90, 0])
                    cylinder(h = tower_thickness_x + 2.0, d = motor_bolt_d);
        }

        // UNO R4 WiFi M3 screw holes
        translate([106.0, (base_width_y - uno_pcb_wid) / 2, -0.5]) {
            for (p = uno_holes) {
                translate([p[0], p[1], 0])
                    cylinder(h = base_thickness_z + uno_standoff_h + 1.0, d = 2.9);
            }
        }

        // 4 corner anchor holes for clamping rig to workbench
        for (cx = [10.0, base_length_x - 10.0], cy = [10.0, base_width_y - 10.0]) {
            translate([cx, cy, -0.5])
                cylinder(h = base_thickness_z + 1.0, d = 5.4); // M5 clearance
        }
    }
}

module as5600_bracket() {
    bracket_x = 18.0; // offset behind motor tail shaft for 1.5 mm air-gap
    difference() {
        union() {
            cube([bracket_x, 34.0, 34.0]);
            translate([0, -10.0, 0])
                cube([bracket_x, 54.0, 5.0]);
        }
        // Center clearance for wiring harness
        translate([bracket_x - 3.0, 17.0, 17.0])
            rotate([0, 90, 0])
                cylinder(h = 4.0, d = 11.0);
        // AS5600 PCB M2.5 mounting holes
        for (dy = [-as5600_hole_pitch / 2, as5600_hole_pitch / 2],
             dz = [-as5600_hole_pitch / 2, as5600_hole_pitch / 2]) {
            translate([-0.5, 17.0 + dy, 17.0 + dz])
                rotate([0, 90, 0])
                    cylinder(h = bracket_x + 1.0, d = as5600_hole_d);
        }
    }
}

module pendulum_arm() {
    difference() {
        hull() {
            cylinder(h = arm_thickness, d = 20.0);
            translate([arm_length, 0, 0])
                cylinder(h = arm_thickness, d = 18.0);
        }
        // D-shaft hub bore
        translate([0, 0, -0.5])
            cylinder(h = arm_thickness + 1.0, d = shaft_d);
        // Distal brass mass / accelerometer pocket (M4 through-hole)
        translate([arm_length, 0, -0.5])
            cylinder(h = arm_thickness + 1.0, d = 4.4);
        // Weight-reduction slots
        for (sx = [26.0, 48.0, 70.0]) {
            translate([sx, 0, -0.5])
                cylinder(h = arm_thickness + 1.0, d = 7.0);
        }
    }
}

module reaction_wheel() {
    difference() {
        union() {
            // Heavy outer rim for high rotational inertia J
            cylinder(h = flywheel_rim_width, d = flywheel_od);
            // Center shaft hub
            cylinder(h = flywheel_rim_width + 4.0, d = 22.0);
        }
        // Hollow interior ring
        translate([0, 0, -0.5])
            difference() {
                cylinder(h = flywheel_rim_width + 1.0, d = flywheel_od - 2 * flywheel_rim_thick);
                cylinder(h = flywheel_rim_width + 1.0, d = 22.0);
            }
        // Shaft bore
        translate([0, 0, -0.5])
            cylinder(h = flywheel_rim_width + 5.0, d = shaft_d);
    }
    // 4 spokes
    for (a = [0, 90, 180, 270]) {
        rotate([0, 0, a])
            translate([10.0, -4.0, 0])
                cube([(flywheel_od - 2 * flywheel_rim_thick) / 2 - 9.0, 8.0, 6.0]);
    }
}

if (part == "assembly") {
    color("SlateGray") base_and_tower();
    color("Gold")
        translate([38.0 - magnet_air_gap - 18.0, base_width_y / 2 - 17.0, shaft_center_z - 17.0])
            as5600_bracket();
    color("RoyalBlue")
        translate([56.0, base_width_y / 2, shaft_center_z])
            rotate([0, 90, 0])
                pendulum_arm();
    color("DimGray", 0.35)
        translate([66.0, base_width_y / 2, shaft_center_z])
            rotate([0, 90, 0])
                reaction_wheel();
} else if (part == "base_tower") {
    base_and_tower();
} else if (part == "as5600_bracket") {
    as5600_bracket();
} else if (part == "pendulum_arm") {
    pendulum_arm();
} else if (part == "flywheel") {
    reaction_wheel();
}
