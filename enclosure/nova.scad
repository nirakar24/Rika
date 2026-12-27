// RIKA enclosure v2: matte black, rounded "tent" body, full-face 2 mm smoked acrylic in a flush recess.
// Follows RIKA_Enclosure_Design_Notes.md + the design-review render (2026-12-01).
// All mm. Global coords: X = left->right seen from the front, Y = front->back, Z = up. Desk at Z=0.
// The front (acrylic, frame plate, OLED module) is modelled in a flat "panel frame" (acrylic inner face
// at y=0, acrylic outer face at y=-ACR, panel bottom edge at z=0) and tilted back by TILT via to_panel().
//
// PART = "shell" | "lid" | "ring" | "acrylic" (2D cut) | "engrave" (2D, mirrored for back-face engraving)
//        | "preview" | "cutaway"
PART = "preview";

// ---------- measured / looked-up inputs ----------
BOARD   = [66, 36];        // OLED+encoder module (photo + tape)
HOLES   = [[3,3],[63,3],[3,33],[63,33]]; // module holes, [from left, from top] of the board
SCREEN  = [4, 6, 35, 20];  // dark screen area: left, top, width, height (board coords)
KNOB    = [54, 18];        // shaft centre (board coords)
KNOB_CAP_D = 14;
ENC_BODY_H = 9;            // not measured; EC11 bases are 6.5-7.5, 9 is the safe side
PICO    = [51, 21];        // datasheet
PICO_HOLES = [47, 11.4];   // datasheet, centred on the board
BUZZER  = [15, 18, 10];
BUZZER_HOLE_GAP = 12;      // measured; assumed along the 18 mm side
RTC     = [44, 23, 10];    // DS1302 module (robu SKU 393305) -- PROVISIONAL: check when it arrives

// ---------- design choices ----------
W      = 96;      // overall width
FACE_H = 64;      // front face height (along the tilt)
TILT   = 12;      // screen leans back (notes: 10-12 deg)
LIFT   = 3;       // panel bottom edge above the desk (just the base rounding)
DEPTH  = 56;      // shell depth at the base; + 2 mm rear cover = 58
R      = 8;       // corner radius (notes: 8-10)
WALL   = 2.4;     // = 6 lines at a 0.4 mm nozzle (no thin gap-fill seam)
ACR    = 2;       // acrylic thickness (notes: 2 mm)
RIM    = 2.2;     // body rim visible around the acrylic
FIT    = 0.2;     // acrylic pocket clearance per side
PLATE  = 2;       // printed frame plate behind the acrylic (backs it, holds the module)
KNOB_HOLE = 8;    // passes a 6 mm shaft with room if the module sits a little off (no rubbing); the cap covers it
CLR    = 0.5;
D_MOD  = ENC_BODY_H + 0.5;                 // acrylic inner face -> module board front
MOD_Z_TOP = FACE_H / 2 + BOARD[1] / 2 + 3; // module sits a little above centre (room for "RIKA" below)
PICO_POST = 6;
Y_PICO = 28;      // Pico on the floor, behind the RTC (its posts must clear the RTC cradle)
LID_T  = 2;
ENGRAVE = "RIKA";
ENGRAVE_FONT = "Liberation Sans:style=Bold";

// panel frame -> global
module to_panel() { translate([0, 0, LIFT]) rotate([-TILT, 0, 0]) children(); }
function panel_pt(y, z) = [y*cos(TILT) + z*sin(TILT), LIFT - y*sin(TILT) + z*cos(TILT)]; // [Y, Z]
BACK_H = panel_pt(-ACR, FACE_H)[1];        // flat top: back as tall as the front's top edge

BX = (W - BOARD[0]) / 2;
function bpos(p) = [BX + p[0], MOD_Z_TOP - p[1]];   // board [u,v] -> panel [x,z]

module rrect(w, h, r) { offset(r) offset(-r) square([w, h]); }
module along_y(d) { rotate([-90, 0, 0]) mirror([0, 1, 0]) linear_extrude(d) children(); } // 2D XZ -> extrude +Y
module rbox(w, h, d, r) { along_y(d) rrect(w, h, r); }

// ---------- body ----------
module body(inset) {   // the soft tent shape, shrunk by `inset` on every side except the open back
    i = inset;
    hull() {
        to_panel() translate([i, i > 0 ? PLATE : -ACR, i]) rbox(W - 2*i, FACE_H - 2*i, 0.01, R - i);  // front
        translate([i, i > 0 ? PLATE : -ACR, i]) linear_extrude(0.01) rrect(W - 2*i, DEPTH - i + ACR, R - i);  // base
        translate([i, DEPTH - 0.01, i]) rbox(W - 2*i, BACK_H - 2*i, i > 0 ? 2 : 0.01, R - i);  // back
    }
}

module acrylic_outline() { translate([RIM, RIM]) rrect(W - 2*RIM, FACE_H - 2*RIM, R - RIM); }

module front_window() {   // through the frame plate: screen + encoder body
    s = bpos([SCREEN[0] - 2, SCREEN[1] - 2]);
    translate([s[0], -1, s[1] - (SCREEN[3] + 4)]) along_y(PLATE + 2) rrect(SCREEN[2] + 4, SCREEN[3] + 4, 2);
    k = bpos(KNOB);
    translate([k[0] - 7.5, -1, k[1] - 7.5]) along_y(PLATE + 2) rrect(15, 15, 2);
}

module panel_parts() {   // in the panel frame: module standoffs + corner guides
    for (h = HOLES) let(p = bpos(h))
        translate([p[0], PLATE - 0.01, p[1]]) along_y(D_MOD - PLATE) circle(d = 5.5, $fn = 32);
    for (sx = [0, 1], sz = [0, 1]) let(
        x = BX - CLR + sx * (BOARD[0] + 2*CLR), z = MOD_Z_TOP - BOARD[1] - CLR + sz * (BOARD[1] + 2*CLR),
        dx = sx ? 1 : -1, dz = sz ? 1 : -1)
        translate([0, PLATE - 0.01, 0]) along_y(D_MOD + 1.6 - PLATE)
            translate([x, z]) union() {   // legs run along the board edges, overlapping at the corner
                translate([dx < 0 ? -1.2 : 0, dz < 0 ? -1.2 : -6]) square([1.2, 7.2]);
                translate([dx < 0 ? 0 : -6, dz < 0 ? -1.2 : 0]) square([6, 1.2]);
            }
}

module panel_cuts() {
    translate([0, -ACR - 1, 0]) along_y(ACR + 1) offset(FIT) acrylic_outline();   // flush acrylic pocket
    front_window();
    let(o = bpos([0, 0]), c = CLR - 0.2) translate([o[0] - c, PLATE - 1.2, o[1] - BOARD[1] - c])  // thin plate over the board
        difference() {
            cube([BOARD[0] + 2*c, 1.21, BOARD[1] + 2*c]);
            for (h = HOLES) let(p = bpos(h)) translate([p[0] - o[0] + c, -1, p[1] - (o[1] - BOARD[1] - c)])
                rotate([-90, 0, 0]) cylinder(d = 7, h = 3, $fn = 32);
        }
    for (h = HOLES) let(p = bpos(h)) translate([p[0], PLATE - 1.5, p[1]]) along_y(D_MOD) circle(d = 2.2, $fn = 16); // M2.5 self-tap
}

function pico_xy(dx, dy) = [W - WALL - 1.5 - PICO[0]/2 + dx*PICO_HOLES[0]/2, Y_PICO + PICO[1]/2 + dy*PICO_HOLES[1]/2];
BOSS = [for (x = [WALL - 0.01, W - WALL - 6 + 0.01], z = [WALL - 0.01, BACK_H - WALL - 6 + 0.01]) [x, z]];
BUZ_X = WALL + 1;
BUZ_Y = Y_PICO + 3;
RTC_XY = [WALL + 3, PLATE + 2.5];

module shell() {
    difference() {
        union() {
            difference() { body(0); body(WALL); }
            intersection() { body(WALL / 2); to_panel() panel_parts(); }
            for (dx = [-1, 1], dy = [-1, 1]) translate([each pico_xy(dx, dy), WALL - 0.01]) cylinder(d = 5.5, h = PICO_POST, $fn = 24);   // 1.9 mm wall round an M2 pilot
            for (b = BOSS) translate([b[0], DEPTH - 6, b[1]]) cube([6, 6, 6]);                  // rear-cover bosses (shallow: clear of the Pico)
            for (dy = [-1, 1]) translate([BUZ_X + BUZZER[0]/2, BUZ_Y + BUZZER[1]/2 + dy*BUZZER_HOLE_GAP/2, WALL - 0.01])
                cylinder(d = 5, h = 3, $fn = 20);                                               // buzzer posts (1.65 mm wall)
            // RTC cradle: four low L-corners that locate the board (no glue needed to keep it in place)
            for (sx = [0, 1], sy = [0, 1]) let(x = RTC_XY[0] - CLR + sx*(RTC[0] + 2*CLR), y = RTC_XY[1] - CLR + sy*(RTC[1] + 2*CLR))
                translate([x - (sx ? 0 : 1.2), y - (sy ? 0 : 1.2), WALL - 0.01]) union() {
                    translate([sx ? 0 : 0, sy ? -5 : 0, 0]) cube([1.2, 6.2, 3]);
                    translate([sx ? -5 : 0, sy ? 0 : 0, 0]) cube([6.2, 1.2, 3]);
                }
        }
        to_panel() panel_cuts();
        for (dx = [-1, 1], dy = [-1, 1]) translate([each pico_xy(dx, dy), WALL + 1]) cylinder(d = 1.7, h = PICO_POST, $fn = 16); // M2
        for (b = BOSS) translate([b[0] + 3, DEPTH - 5.5, b[1] + 3]) rotate([-90, 0, 0]) cylinder(d = 1.7, h = 6, $fn = 16);
        for (dy = [-1, 1]) translate([BUZ_X + BUZZER[0]/2, BUZ_Y + BUZZER[1]/2 + dy*BUZZER_HOLE_GAP/2, WALL]) cylinder(d = 1.7, h = 4, $fn = 12);
        // micro-USB slot, right side near the bottom, centred on the connector under the upside-down Pico
        translate([W - WALL - 1, Y_PICO + PICO[1]/2 - 6, WALL + PICO_POST - 1.3 - 4]) cube([WALL + 2, 12, 8]);
        // bottom: vent slots under the Pico and the buzzer, recesses for 4 rubber feet
        for (i = [0:6]) translate([52 + i*5, Y_PICO + 2, -1]) cube([2, PICO[1] - 4, WALL + 2]);
        for (i = [0:2]) translate([BUZ_X + 3 + i*4, BUZ_Y + 2, -1]) cube([2, BUZZER[1] - 4, WALL + 2]);
        for (x = [12, W - 12], y = [8, DEPTH - 10]) translate([x, y, -0.01]) cylinder(d = 10.5, h = 1, $fn = 40);
    }
}

// ---------- rear cover ----------
module lid() {
    difference() {
        union() {
            rbox(W, BACK_H, LID_T, R);
            translate([0, -3, 0]) difference() {   // locating lip
                translate([WALL + 0.25, 0, WALL + 0.25]) rbox(W - 2*WALL - 0.5, BACK_H - 2*WALL - 0.5, 3, R - WALL);
                translate([WALL + 1.75, -1, WALL + 1.75]) rbox(W - 2*WALL - 3.5, BACK_H - 2*WALL - 3.5, 5, 1);
                for (b = BOSS) translate([b[0] - 1, -1, b[1] - 1]) cube([8, 5, 8]);
            }
        }
        for (b = BOSS) translate([b[0] + 3, -1, b[1] + 3]) rotate([-90, 0, 0]) cylinder(d = 2.4, h = LID_T + 2, $fn = 16);
        for (i = [0:3]) translate([W/2 - 20, -1, 9 + i*5]) cube([40, LID_T + 2, 2]);   // vent slots
    }
}

// ---------- ring bezel (Rika's ring), silver ----------
module ring() {
    difference() {
        rotate_extrude($fn = 96) polygon([[KNOB_CAP_D/2 + 1.5, 0], [KNOB_CAP_D/2 + 5, 0], [KNOB_CAP_D/2 + 4.2, 2.2], [KNOB_CAP_D/2 + 2.2, 2.2]]);
        translate([0, KNOB_CAP_D/2 + 3.4, 2.2]) rotate([0, 0, 45]) cube([1.6, 1.6, 1.6], center = true);  // "stone" notch at 12
    }
}

// ---------- acrylic (2D, panel frame, as seen from the front) ----------
module acrylic_2d() {
    k = bpos(KNOB);
    difference() {
        acrylic_outline();
        translate([k[0], k[1]]) circle(d = KNOB_HOLE, $fn = 64);
    }
}
module engrave_2d() {   // bottom-left of the glass, as seen from the front (README: mirror it if engraving the back face)
    translate([RIM + 7, RIM + 6]) text(ENGRAVE, size = 4, font = ENGRAVE_FONT, spacing = 1.25);
}

// ---------- dummies for the preview / collision check ----------
module dummies() {
    to_panel() {
        o = bpos([0, 0]);
        color("#1f5fbf") translate([o[0], D_MOD, o[1] - BOARD[1]]) cube([BOARD[0], 1.6, BOARD[1]]);   // module
        color("#2a2a2a") translate([o[0] + 12, D_MOD + 1.6, o[1] - 6]) cube([22, 28.5, 4]);            // header + Dupont
        k = bpos(KNOB);
        color("#111") translate([k[0], -ACR - 0.01, k[1]]) rotate([90, 0, 0]) cylinder(d = KNOB_CAP_D, h = 12, $fn = 48);
    }
    color("#2e8b57") translate([W - WALL - 1.5 - PICO[0], Y_PICO, WALL + PICO_POST]) cube([PICO[0], PICO[1], 1]);
    color("#2a2a2a") translate([W - WALL - 1.5 - 14, Y_PICO, WALL + PICO_POST + 1]) cube([14, PICO[1], 21.5]);  // used header + plugs
    color("#c33") translate([BUZ_X, BUZ_Y, WALL + 3]) cube([BUZZER[0], BUZZER[1], BUZZER[2]]);
    color("#d4a017") translate([RTC_XY[0], RTC_XY[1], WALL]) cube([RTC[0], RTC[1], RTC[2]]);                   // RTC
    color("#2a2a2a") translate([RTC_XY[0] + RTC[0], RTC_XY[1] + 4, WALL + 1]) cube([16, RTC[1] - 8, 3]);       // its plugs
}

// ---------- output ----------
if (PART == "shell") shell();
else if (PART == "lid") rotate([90, 0, 0]) lid();   // print flat
else if (PART == "ring") ring();
else if (PART == "acrylic") acrylic_2d();
else if (PART == "engrave") engrave_2d();
else if (PART == "cutaway") { intersection() { shell(); translate([W/2, -10, -1]) cube([W, DEPTH + 20, 100]); } dummies(); }
else if (PART == "none") {} else {
    color("#1c1c1e") shell();
    color("#1c1c1e") translate([0, DEPTH, 0]) lid();
    color([0.06, 0.06, 0.08, 0.8]) to_panel() translate([0, -ACR, 0]) rotate([90, 0, 0]) mirror([0, 0, 1]) linear_extrude(ACR) acrylic_2d();
    color("#9a9a9a") to_panel() translate([0, -ACR - 0.01, 0]) rotate([90, 0, 0]) mirror([0, 0, 1]) linear_extrude(0.02) engrave_2d();
    to_panel() { k = bpos(KNOB);
        color("#111") translate([k[0], -ACR - 0.01, k[1]]) rotate([90, 0, 0]) cylinder(d = KNOB_CAP_D, h = 12, $fn = 48);
        color("#c0c0c0") translate([k[0], -ACR, k[1]]) rotate([90, 0, 0]) ring(); }
    echo(str("OUTER SIZE W x H x D: ", W, " x ", round(BACK_H), " x ", round(DEPTH + LID_T + ACR)));
}
