// Project Dreamland v11.2 — HW-02D Parametric 4 + 1 Centroid Tetrahedral Acoustic Spider
// Target hardware: Infineon KIT_IM72D128V01_FLEX (5x phase-matched IM72D128V01 PDM flex mics)
//   + coaxial 25-40 kHz piezo/ultrasonic active chirp emitter at centroid r_0 = (0, 0, 0).
// Geometry invariants (all dimensions in millimeters):
//   edge_len_L = 80.0 mm  =>  half-cube coord a = edge_len_L / sqrt(8) = 28.284271 mm
//   r_1 = [+a, +a, +a]
//   r_2 = [+a, -a, -a]
//   r_3 = [-a, +a, -a]
//   r_4 = [-a, -a, +a]
//   r_0 = [ 0,  0,  0]  (centroid reference mic + coaxial chirp emitter seat)
//   Sum invariant: r_1 + r_2 + r_3 + r_4 = [0, 0, 0]
//   Pairwise edge invariant: ||r_i - r_j|| = L = 80.0 mm for all i != j in {1..4}
// Manifold CSG ready for PETG/SLA 3D printing (PCBWay Open-Source Sponsorship).
// Zero PII. Zero secrets.

$fn = 48;

// ---- Configurable Parameters (mm) ----
edge_len_L         = 80.0;
a                  = edge_len_L / sqrt(8);  // 28.284271 mm for L = 80.0 mm

// Alternating cube corners forming an origin-centered regular tetrahedron
r_0 = [ 0.0,  0.0,  0.0];
r_1 = [  a,    a,    a ];
r_2 = [  a,   -a,   -a ];
r_3 = [ -a,    a,   -a ];
r_4 = [ -a,   -a,    a ];
outer_vertices = [r_1, r_2, r_3, r_4];

// IM72D128V01 flex PCB dimensions (25.0 mm x 4.5 mm flex tail)
flex_len_mm        = 25.0;
flex_wid_mm        = 4.5;
flex_thick_mm      = 0.8;
cradle_wall_mm     = 1.8;
acoustic_port_d    = 2.6;

// Coaxial centroid chirp emitter seat (10 mm piezo/ultrasonic capsule)
chirp_emitter_d    = 10.2;
chirp_emitter_h    = 6.4;
hub_outer_d        = 24.0;
hub_height_mm      = 16.0;

// Open low-diffraction struts & integrated 6-pin 0.5 mm FFC routing channels
strut_d            = 4.2;
ffc_channel_w      = 3.8;   // 6-pin 0.5 mm FFC ribbon (~3.5 mm wide)
ffc_channel_d      = 1.2;

// Bench / tripod boss: 1/4-20 brass heat-set insert + 4x M3 flange holes
boss_drop_z        = -46.0;
boss_od            = 32.0;
boss_flange_d      = 44.0;
boss_flange_h      = 5.5;
tripod_insert_d    = 8.1;   // 1/4-20 heat-set brass insert bore (standard OD ~8.0 mm)
m3_bolt_bcd        = 34.0;
m3_bolt_d          = 3.4;   // M3 clearance hole

// Select exported part: "assembly", "spider_monolithic", "chirp_cap", "bench_base"
part = "assembly";

module strut_between(p0, p1, d = strut_d) {
    v = p1 - p0;
    dist = norm(v);
    axis = cross([0, 0, 1], v);
    ang = (norm(axis) < 1e-6) ? (v[2] >= 0 ? 0 : 180) : acos(max(-1, min(1, v[2] / dist)));
    translate(p0)
        rotate(a = ang, v = (norm(axis) < 1e-6 ? [1, 0, 0] : axis))
            cylinder(h = dist, d = d);
}

module ffc_slot_between(p0, p1) {
    v = p1 - p0;
    dist = norm(v);
    axis = cross([0, 0, 1], v);
    ang = (norm(axis) < 1e-6) ? (v[2] >= 0 ? 0 : 180) : acos(max(-1, min(1, v[2] / dist)));
    translate(p0)
        rotate(a = ang, v = (norm(axis) < 1e-6 ? [1, 0, 0] : axis))
            translate([-ffc_channel_w / 2, strut_d / 2 - ffc_channel_d, 2.0])
                cube([ffc_channel_w, ffc_channel_d + 1.0, max(1.0, dist - 4.0)]);
}

module im72d128_flex_cradle(pos) {
    // Orient cradle radially outward from centroid so acoustic port faces free field
    dir = pos / max(1e-6, norm(pos));
    axis = cross([0, 0, 1], dir);
    ang = (norm(axis) < 1e-6) ? (dir[2] >= 0 ? 0 : 180) : acos(max(-1, min(1, dir[2])));
    outer_len = flex_len_mm + 2 * cradle_wall_mm;
    outer_wid = flex_wid_mm + 2 * cradle_wall_mm;
    outer_h   = flex_thick_mm + 2.8;

    translate(pos)
        rotate(a = ang, v = (norm(axis) < 1e-6 ? [1, 0, 0] : axis))
            difference() {
                translate([-outer_wid / 2, -outer_len / 2, -outer_h / 2])
                    cube([outer_wid, outer_len, outer_h]);
                // IM72D128V01 25.0 mm x 4.5 mm flex recess
                translate([-flex_wid_mm / 2, -flex_len_mm / 2, -flex_thick_mm / 2 + 0.6])
                    cube([flex_wid_mm, flex_len_mm, flex_thick_mm + 2.6]);
                // Acoustic port aperture centered at vertex r_i
                translate([0, 0, -outer_h])
                    cylinder(h = outer_h * 2.5, d = acoustic_port_d);
                // FFC tail exit notch toward hub strut
                translate([-ffc_channel_w / 2, -outer_len / 2 - 0.5, -0.5])
                    cube([ffc_channel_w, cradle_wall_mm + 1.5, outer_h]);
            }
}

module centroid_hub_and_chirp_seat() {
    difference() {
        union() {
            cylinder(h = hub_height_mm, d = hub_outer_d, center = true);
            // Smooth spherical fillet core at r_0 = (0, 0, 0)
            sphere(d = hub_outer_d * 0.85);
        }
        // Coaxial upper piezo/ultrasonic chirp emitter seat (25-40 kHz)
        translate([0, 0, hub_height_mm / 2 - chirp_emitter_h + 0.2])
            cylinder(h = chirp_emitter_h + 1.0, d = chirp_emitter_d);
        // Acoustic vent / wiring throat
        cylinder(h = hub_height_mm + 4.0, d = 4.0, center = true);
        // Centroid reference IM72D128V01 flex cradle slot (25.0 mm x 4.5 mm)
        translate([-flex_len_mm / 2 - 1.0, -flex_wid_mm / 2, -hub_height_mm / 2 + 1.5])
            cube([flex_len_mm + 2.0, flex_wid_mm, flex_thick_mm + 1.2]);
        // Centroid reference mic acoustic port
        translate([0, 0, -hub_height_mm])
            cylinder(h = hub_height_mm, d = acoustic_port_d);
    }
}

module chirp_emitter_cap() {
    difference() {
        cylinder(h = 4.0, d = chirp_emitter_d + 4.2);
        translate([0, 0, -0.5])
            cylinder(h = 5.0, d = chirp_emitter_d - 2.2);
        // Retention lip
        translate([0, 0, -0.5])
            cylinder(h = 2.0, d = chirp_emitter_d + 0.2);
    }
}

module bench_tripod_boss() {
    difference() {
        union() {
            // Vertical stem from centroid hub down to tripod flange
            translate([0, 0, boss_drop_z])
                cylinder(h = abs(boss_drop_z) - hub_height_mm / 2 + 2.0, d = 14.0);
            // Lower bench/tripod mounting boss flange
            translate([0, 0, boss_drop_z])
                cylinder(h = boss_flange_h, d = boss_flange_d);
        }
        // Central 1/4-20 tripod brass heat-set insert bore
        translate([0, 0, boss_drop_z - 0.5])
            cylinder(h = 14.0, d = tripod_insert_d);
        // 4x M3 bench-mounting clearance holes
        for (i = [0 : 3]) {
            ang = i * 90.0 + 45.0;
            translate([(m3_bolt_bcd / 2) * cos(ang), (m3_bolt_bcd / 2) * sin(ang), boss_drop_z - 0.5])
                cylinder(h = boss_flange_h + 1.0, d = m3_bolt_d);
        }
    }
}

module spider_monolithic() {
    difference() {
        union() {
            centroid_hub_and_chirp_seat();
            // 4 low-diffraction radial struts from centroid r_0 to outer cube vertices r_1..r_4
            for (v = outer_vertices) {
                strut_between(r_0, v, strut_d);
                im72d128_flex_cradle(v);
            }
            // Lightweight perimeter truss struts for high torsional rigidity (optional acoustic-thin ring)
            for (i = [0 : 3]) {
                for (j = [i + 1 : 3]) {
                    strut_between(outer_vertices[i], outer_vertices[j], strut_d * 0.65);
                }
            }
            bench_tripod_boss();
        }
        // Integrated 6-pin 0.5 mm FFC routing channels along each radial strut
        for (v = outer_vertices) {
            ffc_slot_between(r_0, v);
        }
    }
}

if (part == "assembly") {
    color("SlateGray") spider_monolithic();
    color("Gold") translate([0, 0, hub_height_mm / 2 + 0.5]) chirp_emitter_cap();
} else if (part == "spider_monolithic") {
    spider_monolithic();
} else if (part == "chirp_cap") {
    chirp_emitter_cap();
} else if (part == "bench_base") {
    bench_tripod_boss();
}
