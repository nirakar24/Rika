# RIKA enclosure v2

Source: `nova.scad` (OpenSCAD 2021.01, parametric: every measurement is a named value at the top).
It follows `../RIKA_Enclosure_Design_Notes.md` and the design-review render: a **matte black rounded "tent" body**, a **full-face 2 mm smoked acrylic** front sitting flush in a recess, the front tilted back 12°, 8 mm corner radii, a black knob in a silver ring, and a small engraved **RIKA**.

**Outer size: 96 W × 66 H × 60 D mm.**

## Front glass with the full engraving (current): `out/front/`, made by `../tools/front_art.py`
`rika_front_SHOP.dxf` / `.svg` (mirrored: engrave the **back** face; layer CUT = outline + 8 mm knob hole), `rika_front_preview.png`,
`rika_front_fit_test.pdf` (print at 100 % and check it in the recess first), `rika_front_MASK.svg` (optional black back-paint).
They replace `rika_acrylic_front.dxf` / `rika_acrylic_engrave.dxf` below.

## Files for robu.in (`out/`)

| File | Service | Spec |
|---|---|---|
| `rika_shell.stl` | Online FDM | **PETG Black** (notes: matte black PETG), 0.1 mm layers, 20 % infill, standing on its base |
| `rika_lid.stl` | Online FDM | **PETG Black**. The rear cover, printed flat |
| `rika_ring.stl` | Online FDM | **PLA Silver**, 0.1 mm, **qty 2** |
| `rika_acrylic_front.dxf` | Non-Metal Laser Cutting | **2 mm acrylic**, units mm, **qty 2**. Smoke-grey if offered, otherwise transparent + tint film (below) |
| `rika_acrylic_engrave.dxf` | Same job, **engrave** layer | "RIKA", bottom-left, as seen from the front. Engraving on the **back** face (looks premium, can't wear off)? Then **mirror it horizontally**. Skip it if they don't engrave |

**Tint:** the notes target about **40–50 % VLT**. If robu only has clear acrylic, apply **35–50 % window tint film** to the back face. **Test it over the powered OLED before gluing anything** (notes §2).

## Inside

| Part | Where | Fixing |
|---|---|---|
| OLED + encoder module | behind the glass, on the printed frame plate | 4 standoffs + corner guides, **4 × M2.5 × 6** self-tapping |
| Pico W | floor, back right, **upside down** (pins up) | 4 posts, **4 × M2 × 5** self-tapping. Micro-USB through the **right side** near the bottom |
| DS1302 RTC | floor, front left | Low corner cradle locates it. A strip of VHB tape holds it, removable |
| Buzzer | floor, back left | 2 posts, 12 mm apart, **2 × M2 × 5** (assumes the holes run along the 18 mm side; tape it if not) |
| Rear cover | back | **4 × M2 × 6** into corner bosses. Vent slots |
| Bottom | | Vent slots under the Pico and buzzer. **4 rubber feet, 10 mm** in recesses |

## Assembly
1. Fit the acrylic into the front recess. A few dots of clear glue or thin VHB around the edge; it sits flush. Leave its protective film on until the end.
2. Pull the knob cap off. Screw the module onto the standoffs with the shaft through the acrylic hole. Glue the silver ring around the hole, notch at 12 o'clock. Push the cap back on.
3. Screw the Pico upside down onto its posts, USB towards the right-side slot. Plug a cable in once to check the slot lines up.
4. Screw the buzzer down. Seat the RTC in its cradle (check the CR2032 is in).
5. Wire per `../WIRING.md`, a dab of hot glue on the Dupont housings. Fit the rear cover and the feet.

## Before ordering
- [ ] **RTC size:** `RTC = [44, 23, 10]` in `nova.scad` is an estimate for robu SKU 393305. If it arrives before the order, measure it. If not, the cradle has room to spare but may be loose (tape holds it).
- [ ] Ask robu: smoke-grey 2 mm acrylic? Engraving? Lead times?
- [ ] `ENC_BODY_H` = 9 is the safe-side guess. The screen then sits ~2 mm deeper behind the glass, which is fine.
