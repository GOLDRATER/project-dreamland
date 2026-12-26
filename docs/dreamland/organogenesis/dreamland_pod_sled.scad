// Project Dreamland v2.4 — Parametric Quad-Modal Somatosensory Pod Sled
sled_length_mm = 96.0;
sled_width_mm = 62.0;
base_thickness_mm = 4.0;
wall_height_mm = 11.0;
standoff_h_mm = 5.0;
m25_bore_d = 2.7;
usbc_slot_w = 10.5;
usbc_slot_h = 4.5;

module m25_standoff(x, y) {
    translate([x, y, base_thickness_mm])
    difference() {
        cylinder(h = standoff_h_mm, d = 6.2, $fn = 32);
        translate([0, 0, -0.5]) cylinder(h = standoff_h_mm + 1.0, d = m25_bore_d, $fn = 24);
    }
}

module dreamland_pod_sled() {
    union() {
        difference() {
            cube([sled_length_mm, sled_width_mm, base_thickness_mm + wall_height_mm]);
            translate([3.0, 3.0, base_thickness_mm])
                cube([sled_length_mm - 6.0, sled_width_mm - 6.0, wall_height_mm + 1.0]);
            // USB-C host receptacle cutout
            translate([-0.5, (sled_width_mm - usbc_slot_w) / 2, base_thickness_mm + 1.5])
                cube([5.0, usbc_slot_w, usbc_slot_h]);
            // Optical SPAD / thermal aperture
            translate([66.0, 22.0, -0.5]) cylinder(h = base_thickness_mm + 1.0, d = 14.0, $fn = 36);
            // Acoustic / barometric vent aperture
            translate([42.0, 42.0, -0.5]) cylinder(h = base_thickness_mm + 1.0, d = 11.0, $fn = 36);
            // Capacitive electrode guard window
            translate([16.0, 12.0, -0.5]) cube([20.0, 18.0, base_thickness_mm + 1.0]);
        }
        m25_standoff(8.0, 8.0);
        m25_standoff(sled_length_mm - 8.0, 8.0);
        m25_standoff(8.0, sled_width_mm - 8.0);
        m25_standoff(sled_length_mm - 8.0, sled_width_mm - 8.0);
    }
}

dreamland_pod_sled();
