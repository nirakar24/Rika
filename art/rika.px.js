// RIKA (Orimoto, human form), 64x64 1-bit OLED sprites. Anime-girl proportions, inspired by the v1 set.
// One head, swappable eye/brow/mouth parts -> the head never shifts between expressions.
// Style: long straight hair as line art (white edges/strands on black), V-shaped face, big lashed eyes.
// w = lit pixel, k = dark pixel. Build: node .claude/skills/pxl-pixel-art/bin/pxl.js build art/rika.px.js
pal({ w: "#ffffff", k: "#000000" })

// mirrored helpers (mirror axis between columns 31 and 32)
const L = (x0, y0, x1, y1, c = "w") => [line(x0, y0, x1, y1, c), line(63 - x0, y0, 63 - x1, y1, c)]
const P = (pts, c) => [poly(pts, c), poly(pts.map((v, i) => (i % 2 ? v : 64 - v)), c)]

// ---------------------------------------------------------------- head (no face features)
sprite("_head", { w: 64, h: 64 },
  rect(0, 0, 64, 64, "k"),

  // long hair: crown outline, then straight down past the shoulders, flaring a little at the ends
  clip([0, 0, 64, 27], ellipse(32, 25, 21, 22, "w", true)),
  ...L(11, 26, 6, 63),
  ...L(14, 34, 10, 63), ...L(17, 50, 15, 63),                      // strands in the back hair
  ...L(12, 38, 8, 60), ...L(13, 52, 12, 63), ...L(9, 44, 7, 56),
  ...L(29, 4, 14, 23), ...L(30, 4, 21, 13),                        // strands flowing from the part
  ...L(28, 5, 18, 17), ...L(31, 4, 26, 11), ...L(27, 7, 16, 20),

  // face: V shape, wide cheeks, pointed chin
  poly([17, 20, 47, 20, 47, 37, 44, 44, 38, 50, 32, 53, 26, 50, 20, 44, 17, 37], "w"),
  rect(28, 50, 8, 7, "w"),                                          // neck

  // front locks framing the face (dark, over the cheek edges), with a strand line inside
  ...P([16, 20, 18, 26, 17, 38, 20, 47, 18, 55, 14, 62, 13, 48, 14, 30], "k"),
  ...L(15, 26, 15, 56),

  // bangs: separate pointed strands; skin shows in gaps that widen downward (the anime look).
  // Uneven lengths, swept slightly right; the long one falls between the eyes.
  ...[[17, 22, 18, 29], [22, 27, 24, 32], [27, 32, 31, 37], [32, 37, 36, 30], [37, 42, 41, 33], [42, 47, 46, 29]]
    .map(([a, b, tx, ty]) => poly([a, 17, b, 17, tx + 1, ty, tx, ty], "k")),
  line(29, 18, 30, 31, "w"), line(24, 18, 23, 26, "w"), line(39, 18, 40, 27, "w"),  // shine strands in the bangs
  ...L(17, 26, 17, 44),                                                          // extra strand in each front lock

  // cleanup: lone pixels where strand ends, locks and the face corners meet (found with `pxl ascii`)
  ...[[16, 20], [16, 21], [47, 20], [14, 23], [49, 23], [17, 23], [17, 24], [48, 22]].map(([x, y]) => px(x, y, "k")),

  // small ahoge from v1
  line(29, 4, 27, 1, "w"), line(27, 1, 24, 1, "w"), px(23, 2, "w"),

  // hair ornament: v1's ring, at the right temple
  ring(52, 30, 2, "w"),

  // white collar with dots + bow (her outfit)
  ...P([18, 58, 28, 56, 32, 61, 31, 64, 20, 64], "w"),
  px(23, 60, "k"), px(26, 62, "k"), px(40, 60, "k"), px(37, 62, "k"),
  rect(30, 55, 4, 3, "k"), px(29, 54, "k"), px(34, 54, "k"), px(29, 57, "k"), px(34, 57, "k"), // bow
  px(31, 58, "k"), px(32, 59, "k"),
)

// ---------------------------------------------------------------- eyes: LEFT eye, 12 x 10 (right is flipped)
// Anime eye: thick upper lash with an outer flick, tall iris, big highlight top-left + small one bottom-right.
sprite("_eye_open", `
  ....kkkkkkk.
  ..kkkkkkkkkk
  .kkkkkkkkkkk
  kk.kkkkkkkk.
  ...kwwkkkkk.
  ...kwwkkkkk.
  ...kkkkkkwk.
  ...kkkkkkkk.
  ....kkkkkk..
  ............`)
sprite("_eye_half", `
  ............
  ............
  ............
  ............
  .kkkkkkkkkkk
  kk.kkkkkkkk.
  ...kwwkkkkk.
  ...kkkkkkwk.
  ....kkkkkk..
  ............`)
sprite("_eye_closed", `
  ............
  ............
  ............
  ............
  ............
  ............
  .kkkkkkkkkkk
  kk..kkkkk...
  ............
  ............`)
sprite("_eye_happy", `
  ............
  ............
  ............
  .....kkk....
  ...kk...kk..
  ..k.......k.
  .k.........k
  k...........
  ............
  ............`)
sprite("_eye_wide", `
  ...kkkkkk...
  ..k......k..
  .k........k.
  k....kk....k
  k...kkkk...k
  k...kkkk...k
  k....kk....k
  .k........k.
  ..k......k..
  ...kkkkkk...`)
sprite("_eye_look_up", `
  ....kkkkkkk.
  ..kkkkkkkkkk
  .kkkkkkwwkkk
  kk.kkkkwwkk.
  ...kkkkkkkk.
  ...kkkkkkkk.
  ...kkkkkkkk.
  ....kkkkkk..
  ............
  ............`)
sprite("_eye_angry", `
  ...........k
  .........kkk
  ......kkkkkk
  ..kkkkkkkkkk
  kk.kkkkkkkk.
  ...kwwkkkkk.
  ...kwwkkkkk.
  ...kkkkkkwk.
  ....kkkkkk..
  ............`)

// brows (left; flipped for right): thin, show between the bang strands
sprite("_brow", "..kkkkk\nkk.....")
sprite("_brow_angry", "kk.....\n..kkk..\n....kkk")
sprite("_brow_sad", "....kkk\n..kkk..\nkk.....")

// mouths (5 wide, centred on x=32): small, anime
sprite("_m_neutral", "k...k\n.kkk.")                // her soft default smile
sprite("_m_smile", "k...k\n.kkk.")
sprite("_m_grin", "kkkkk\nkwwwk\n.kkk.")
sprite("_m_open", ".kkk.\nk...k\nk...k\n.kkk.")
sprite("_m_frown", ".kkk.\nk...k")
sprite("_m_smirk", "....k\n.kkk.")
sprite("_m_cat", "k.k.k\n.k.k.")
sprite("_m_flat", ".kkk.")
sprite("_m_talk", ".kkk.\nkkkkk\n.kkk.")

// face marks + extras
sprite("_nose", "k")
sprite("_mole", "k")
sprite("_blush", ".k.k.k\nk.k.k.")                   // anime blush hatching
sprite("_tear", ".k.\nk.k\nk.k\n.k.")
sprite("_bang", "ww\nww\nww\nww\n..\nww")            // "!"
sprite("_q", ".www.\nw...w\n...w.\n..w..\n.....\n..w..")
sprite("_z", "wwww\n..w.\n.w..\nwwww")
sprite("_spark", "..w..\n..w..\nwwwww\n..w..\n..w..")
sprite("_vein", "w.w\n.w.\nw.w")
sprite("_dots", "w.w.w")
sprite("_shades", `
  kkkkkkkkkkkkkkkkkkkkkkkkkkkkkk
  kkkkkkkkkkkkkkkkkkkkkkkkkkkkkk
  kkkkkkkkkkkkkk..kkkkkkkkkkkkkk
  kkwkkkkkkkkkkk..kkwkkkkkkkkkkk
  kwkkkkkkkkkkkk..kwkkkkkkkkkkkk
  kkkkkkkkkkkkkk..kkkkkkkkkkkkkk
  .kkkkkkkkkkkk....kkkkkkkkkkkk.
  .kkkkkkkkkkkk....kkkkkkkkkkkk.
  ..kkkkkkkkkk......kkkkkkkkkk..
  ...kkkkkkkk........kkkkkkkk...`)          // covers both 12x10 eyes, with a glint per lens

// focus mode: hachimaki headband, thick and low across the forehead (bangs tuft out above it and
// fall below it), tails flying out on her left (her right side has the ring ornament)
const onHead = (x, y) => ((x - 32) / 23) ** 2 + ((y - 25) / 24) ** 2 <= 1
sprite("_headband", { w: 64, h: 64 },
  clip(onHead, rect(0, 19, 64, 1, "k"), rect(0, 20, 64, 5, "w"), rect(0, 25, 64, 1, "k")),
  rect(16, 17, 32, 2, "k"),                                                  // hide bang-strand tops peeking above the band
  rect(8, 19, 4, 7, "w"), px(9, 21, "k"), px(10, 22, "k"), px(9, 23, "k"),  // knot
  line(9, 21, 1, 18, "w", 2), line(9, 24, 2, 29, "w", 2),                   // tails flying out
)
sprite("_brow_focus", "kkk....\n..kkkkk")

// ---------------------------------------------------------------- composing
const EY = 32                                   // eye top row
const eyes = (l, r = l) => [stamp(l, 18, EY), stamp(r, 34, EY, { flip: "x" })]
const brows = (b = "_brow") => [stamp(b, 20, 29), stamp(b, 37, 29, { flip: "x" })]
const mouth = (m, y = 46) => stamp(m, 30, y)
const marks = [stamp("_nose", 32, 43), stamp("_mole", 28, 49)]
const blush = [stamp("_blush", 19, 43), stamp("_blush", 39, 43)]

const face = (name, ...items) => sprite(name, { w: 64, h: 64 }, stamp("_head", 0, 0), ...marks, ...items)

face("neutral", ...brows(), ...eyes("_eye_open"), mouth("_m_neutral"))
face("happy", ...brows(), ...eyes("_eye_happy"), mouth("_m_grin"), ...blush, stamp("_spark", 4, 5), stamp("_spark", 55, 8))
face("sad", ...brows("_brow_sad"), ...eyes("_eye_open"), mouth("_m_frown"), stamp("_tear", 19, 42))
face("angry", ...brows("_brow_angry"), ...eyes("_eye_angry"), mouth("_m_frown"), stamp("_vein", 54, 5), stamp("_vein", 58, 9))
face("surprised", ...brows(), ...eyes("_eye_wide"), mouth("_m_open", 45), stamp("_bang", 56, 3))
face("sleepy", ...brows(), ...eyes("_eye_closed"), mouth("_m_flat"), stamp("_z", 52, 4), stamp("_z", 58, 0))
face("bored", ...eyes("_eye_half"), mouth("_m_flat"), stamp("_dots", 55, 6))
face("smug", ...brows(), ...eyes("_eye_half", "_eye_open"), mouth("_m_smirk"), ...blush)
face("wink", ...brows(), ...eyes("_eye_open", "_eye_happy"), mouth("_m_smile"), ...blush, stamp("_spark", 56, 7))
face("cool", ...eyes("_eye_half"), stamp("_shades", 17, 31), mouth("_m_smirk"))
face("thinking", ...brows(), ...eyes("_eye_look_up"), mouth("_m_flat"), stamp("_q", 55, 3))
const focusBase = [stamp("_headband", 0, 0), ...brows("_brow_focus"), mouth("_m_smile"), ...blush]  // fired-up, cheerful
face("focused", ...focusBase, ...eyes("_eye_open"))                         // pomodoro WORK
face("relaxed", ...brows(), ...eyes("_eye_happy"), mouth("_m_smile"), ...blush) // pomodoro REST

// ---------------------------------------------------------------- animations
anim("idle", { w: 64, h: 64 }, stamp("_head", 0, 0), ...marks, ...brows(), mouth("_m_neutral"),
  frame({ ms: 2400 }, ...eyes("_eye_open")),
  frame({ ms: 60 }, ...eyes("_eye_half")),
  frame({ ms: 90 }, ...eyes("_eye_closed")),
  frame({ ms: 60 }, ...eyes("_eye_half")))
anim("focusblink", { w: 64, h: 64 }, stamp("_head", 0, 0), ...marks, ...focusBase,
  frame({ ms: 2400 }, ...eyes("_eye_open")),
  frame({ ms: 60 }, ...eyes("_eye_half")),
  frame({ ms: 90 }, ...eyes("_eye_closed")),
  frame({ ms: 60 }, ...eyes("_eye_half")))
anim("talk", { w: 64, h: 64 }, stamp("_head", 0, 0), ...marks, ...brows(), ...eyes("_eye_open"),
  frame({ ms: 120 }, mouth("_m_neutral")), frame({ ms: 120 }, mouth("_m_talk", 45)),
  frame({ ms: 120 }, mouth("_m_open", 45)), frame({ ms: 120 }, mouth("_m_talk", 45)))

// contact board for reviewing all faces at once (previewed big)
scene("board", { w: 3 * 66, h: 5 * 66, bg: "k" },
  ...["neutral", "happy", "sad", "angry", "surprised", "sleepy", "bored", "smug", "wink", "cool", "thinking", "focused", "relaxed"]
    .map((n, i) => stamp(n, (i % 3) * 66 + 1, Math.floor(i / 3) * 66 + 1)))
