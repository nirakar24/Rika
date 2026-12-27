// RIKA screens, 128x64 (the real OLED). Framed layout inspired by the user's reference:
// Rika portrait (left) + content column (right): header (time + PC/sound), content card, bold state chip.
// Single source: the font + icons here are also exported to the firmware.
// Build: node .claude/skills/pxl-pixel-art/bin/pxl.js build art/ui.px.js
include("rika.px.js")
include("curse_frames.px.js")          // Curse Form, traced from the user's sheet (tools/trace_curse.py)

// ---------------------------------------------------------------- 5x7 proportional font (cap 6, descender 2)
// rows top->bottom; glyphs are 6 rows (+2 descender rows for g j p q y , ;)
const F = {
  A: ".##./#..#/#..#/####/#..#/#..#", B: "###./#..#/###./#..#/#..#/###.", C: ".###/#.../#.../#.../#.../.###",
  D: "###./#..#/#..#/#..#/#..#/###.", E: "####/#.../###./#.../#.../####", F: "####/#.../###./#.../#.../#...",
  G: ".###/#.../#.../#.##/#..#/.###", H: "#..#/#..#/####/#..#/#..#/#..#", I: "###/.#./.#./.#./.#./###",
  J: "..##/...#/...#/...#/#..#/.##.", K: "#..#/#.#./##../#.#./#..#/#..#", L: "#.../#.../#.../#.../#.../####",
  M: "#...#/##.##/#.#.#/#...#/#...#/#...#", N: "#..#/##.#/#.##/#..#/#..#/#..#", O: ".##./#..#/#..#/#..#/#..#/.##.",
  P: "###./#..#/#..#/###./#.../#...", Q: ".##./#..#/#..#/#..#/#.#./.#.#", R: "###./#..#/#..#/###./#.#./#..#",
  S: ".###/#.../.##./...#/...#/###.", T: "#####/..#../..#../..#../..#../..#..", U: "#..#/#..#/#..#/#..#/#..#/.##.",
  V: "#...#/#...#/#...#/.#.#./.#.#./..#..", W: "#...#/#...#/#.#.#/#.#.#/##.##/#...#", X: "#...#/.#.#./..#../..#../.#.#./#...#",
  Y: "#...#/#...#/.#.#./..#../..#../..#..", Z: "####/...#/..#./.#../#.../####",
  a: "..../..../.###/#..#/#..#/.###", b: "#.../#.../###./#..#/#..#/###.", c: "..../..../.###/#.../#.../.###",
  d: "...#/...#/.###/#..#/#..#/.###", e: "..../..../.##./####/#.../.###", f: "..##/.#../###./.#../.#../.#..",
  g: "..../..../.###/#..#/#..#/.###/...#/.##.", h: "#.../#.../###./#..#/#..#/#..#", i: "#/./#/#/#/#",
  j: ".#/../.#/.#/.#/.#/.#/#.", k: "#.../#.../#..#/###./#.#./#..#", l: "#./#./#./#./#./.#",
  m: "...../...../####./#.#.#/#.#.#/#.#.#", n: "..../..../###./#..#/#..#/#..#", o: "..../..../.##./#..#/#..#/.##.",
  p: "..../..../###./#..#/#..#/###./#.../#...", q: "..../..../.###/#..#/#..#/.###/...#/...#", r: "..../..../#.##/##../#.../#...",
  s: "..../..../.###/##../..##/###.", t: ".#../.#../###./.#../.#../..##", u: "..../..../#..#/#..#/#..#/.###",
  v: "...../...../#...#/#...#/.#.#./..#..", w: "...../...../#...#/#.#.#/#.#.#/.#.#.", x: "..../..../#..#/.##./.##./#..#",
  y: "..../..../#..#/#..#/#..#/.###/...#/.##.", z: "..../..../####/..#./.#../####",
  "0": ".##./#..#/#.##/##.#/#..#/.##.", "1": ".#./##./.#./.#./.#./###", "2": ".##./#..#/..#./.#../#.../####",
  "3": "###./...#/.##./...#/...#/###.", "4": "#..#/#..#/####/...#/...#/...#", "5": "####/#.../###./...#/...#/###.",
  "6": ".##./#.../###./#..#/#..#/.##.", "7": "####/...#/..#./.#../.#../.#..", "8": ".##./#..#/.##./#..#/#..#/.##.",
  "9": ".##./#..#/#..#/.###/...#/.##.",
  " ": "../../../../../..", ".": "./././././#", ",": "./././././#/#", "!": "#/#/#/#/./#", "?": ".##./#..#/..#./.#../..../.#..",
  ":": "./#/./././#", "'": "#/#/./././.", "-": "..../..../####/..../..../....", "/": "...#/..#./..#./.#../.#../#...",
  "(": ".#/#./#./#./#./.#", ")": "#./.#/.#/.#/.#/#.", "|": "#/#/#/#/#/#/#",
  "+": "..../.#../###./.#../..../....", "%": "#..#/...#/..#./.#../#.../#..#", "*": "..../#.#./.#../#.#./..../....",
  "°": ".#./#.#/.#./.../.../...", "↑": ".#./###/.#./.#./.#./.#.", "↓": ".#./.#./.#./.#./###/.#.",
}
const G = {}
for (const [ch, rows] of Object.entries(F)) G[ch] = rows.split("/")
const glyphW = (ch) => (G[ch] || G["?"])[0].length
const textW = (s) => [...s].reduce((w, ch) => w + glyphW(ch) + 1, -1)
// draw a string at (x, y = top of caps); bold = draw twice 1 px apart
function txt(x, y, s, c = "w", bold = false) {
  return (cv) => {
    let cx = x
    for (const ch of s) {
      const g = G[ch] || G["?"]
      g.forEach((row, ry) => [...row].forEach((p, rx) => {
        // bold thickens a stroke to the right, but never fills a 1 px gap inside a letter (m, w, M, W)
        if (p === "#") { cv.px(cx + rx, y + ry, c); if (bold && row[rx + 2] !== "#") cv.px(cx + rx + 1, y + ry, c) }
      }))
      cx += g[0].length + 1 + (bold ? 1 : 0)
    }
  }
}

// ---------------------------------------------------------------- icons (grids: # = lit)
const icon = (name, g) => sprite(name, g.replace(/#/g, "w"))
icon("_i_pc", `
  .######.
  .#....#.
  .#....#.
  .######.
  ########`)
icon("_i_bt", `
  ..#..
  ..##.
  #.#.#
  .###.
  #.#.#
  ..##.
  ..#..`)
icon("_i_snd", `
  ...#....
  ..##.#..
  ####..#.
  ####.#.#
  ####..#.
  ..##.#..
  ...#....`)
icon("_i_mute", `
  ...#....
  ..##....
  ####.#.#
  ####..#.
  ####.#.#
  ..##....
  ...#....`)
icon("_i_cup", `
  .#.#....
  #.#.....
  ........
  ######..
  #....###
  #....#.#
  #....###
  .####...`)
icon("_i_keys", `
  #########
  #.#.#.#.#
  #########
  #.#####.#
  #########`)
icon("_i_leaf", `
  .....##.
  ...####.
  ..#####.
  .####.#.
  .###.#..
  .##.#...
  ..##....
  .#......`)
icon("_i_timer", `
  ..###...
  ...#....
  .#####..
  #..#..#.
  #..##.#.
  #.....#.
  .#####..`)
icon("_i_tomato", `
  ....#.....
  ..#.#.#...
  ...###....
  .########.
  #.....##.#
  #.......##
  #........#
  #........#
  .#......#.
  ..######..`)
icon("_i_home", `
  ...##...
  ..#..#..
  .#....#.
  #......#
  .#.##.#.
  .#.##.#.
  .######.`)
icon("_i_bars", `
  ......#.
  ....#.#.
  ..#.#.#.
  #.#.#.#.
  #.#.#.#.
  ########`)
icon("_i_gear", `
  ...##...
  .######.
  .##..##.
  ##....##
  ##....##
  .##..##.
  .######.
  ...##...`)
icon("_i_bell", `
  ...##...
  ..####..
  .######.
  .######.
  .######.
  ########
  ...##...`)
icon("_i_msg", `
  ########
  #......#
  #.####.#
  #......#
  ########
  .##.....
  .#......`)
icon("_i_phone", `
  .##.....
  ###.....
  ##......
  ##......
  .##.....
  ..##..##
  ...#####
  ....###.`)
icon("_i_check", `
  .......#
  ......#.
  #....#..
  .#..#...
  ..##....`)
icon("_i_cross", `
  #...#
  .#.#.
  ..#..
  .#.#.
  #...#`)
icon("_i_cpu", `
  .#.#.#..
  ########
  .#....#.
  ##.##.##
  .#.##.#.
  ##....##
  ########
  .#.#.#..`)
icon("_i_ram", `
  ########
  #.#.#.##
  #.#.#.##
  ########
  .#.#.#.#`)
icon("_i_disk", `
  .######.
  #......#
  #......#
  ########
  #....#.#
  ########`)
icon("_i_net", `
  .#....#.
  ###...#.
  .#....#.
  .#....#.
  .#...###
  .#....#.`)
icon("_i_temp", `
  ..#.....
  .#.#....
  .#.#....
  .###....
  .###....
  #####...
  #####...
  .###....`)
icon("_i_warn", `
  ...#....
  ..#.#...
  ..#.#...
  .#.#.#..
  .#.#.#..
  #.....#.
  #..#..#.
  #######.`)
icon("_i_moon", `
  ..####......
  .##.....#.#.
  ##.......#..
  ##......#.#.
  ##..........
  .##.........
  ..####......`)
icon("_i_disp", `
  ########
  #......#
  #.####.#
  #......#
  ########
  ...##...
  .######.`)
icon("_i_power", `
  ...#...
  .#.#.#.
  #..#..#
  #.....#
  #.....#
  .#...#.
  ..###..`)
icon("_i_info", `
  ..####..
  .#....#.
  #..##..#
  #......#
  #..##..#
  .#.##.#.
  ..####..`)
icon("_i_clock", `
  ..####..
  .#..#.#.
  #...#..#
  #...##.#
  #......#
  .#....#.
  ..####..`)
icon("_i_form", `
  ..####..
  .#.#.#..
  #.#.#.#.
  #.#.#.#.
  .######.
  ..#..#..
  ...##...`)
icon("_i_studio", `
  #.#.#.#.
  ########
  #......#
  #..#...#
  #..##..#
  #......#
  ########`)
// ---------------------------------------------------------------- Bug Hunt (the Play page): sprites
icon("_i_game", `
  .#...#.
  ..#.#..
  .#####.
  #.###.#
  .#####.
  #.###.#
  .#...#.`)
icon("_i_gbug_a", `
  .#...#.
  ..#.#..
  .#####.
  #.###.#
  .#####.
  #.###.#
  .#...#.`)
icon("_i_gbug_b", `
  #.....#
  .#...#.
  .#####.
  ..###..
  ##.#.##
  ..###..
  #.#.#.#`)
icon("_i_gboss_a", `
  .#.....#.
  ..#...#..
  .#######.
  #.#####.#
  .##.#.##.
  #.#####.#
  .#######.
  #..#.#..#
  .#.....#.`)
icon("_i_gboss_b", `
  #.......#
  .#.....#.
  .#######.
  .#.###.#.
  ###.#.###
  .#.###.#.
  .#######.
  .#.#.#.#.
  #.......#`)
icon("_i_gring", `
  .......#######.......
  .....##.......##.....
  ....#...........#....
  ...#.............#...
  ..#...............#..
  .#.................#.
  .#.................#.
  #...................#
  #...................#
  #...................#
  #...................#
  #...................#
  #...................#
  #...................#
  .#.................#.
  .#.................#.
  ..#...............#..
  ...#.............#...
  ....#...........#....
  .....##.......##.....
  .......#######.......`)
// mini Rika at the centre of the arena, both forms: normal / hit / joy (15x15)
icon("_i_ggirl", `
  ....#######....
  ..##.......##..
  .#..#.#.#.#..#.
  #..#.#.#.#.#..#
  #.#.........#.#
  #.#.##...##.#.#
  #.#.##...##.#.#
  #.#.........#.#
  #.#...#.#...#.#
  #..#...#...#..#
  .#..#.....#..#.
  .#...#####...#.
  ..#.........#..
  ..#.........#..
  ...#.......#...`)
icon("_i_ggirl_hit", `
  ....#######....
  ..##.......##..
  .#..#.#.#.#..#.
  #..#.#.#.#.#..#
  #.#.........#.#
  #.#.#.#.#.#.#.#
  #.#..#...#..#.#
  #.#.#.#.#.#.#.#
  #.#....#....#.#
  #..#..#.#..#..#
  .#..#.....#..#.
  .#...#####...#.
  ..#.........#..
  ..#.........#..
  ...#.......#...`)
icon("_i_ggirl_joy", `
  ....#######....
  ..##.......##..
  .#..#.#.#.#..#.
  #..#.#.#.#.#..#
  #.#.........#.#
  #.#..#...#..#.#
  #.#.#.#.#.#.#.#
  #.#.........#.#
  #.#..#####..#.#
  #..#..###..#..#
  .#..#.....#..#.
  .#...#####...#.
  ..#.........#..
  ..#.........#..
  ...#.......#...`)
icon("_i_gcurse", `
  ....#######....
  ..###.#.#.###..
  .##.#.#.#.#.##.
  .#.#.#.#.#.#.#.
  #..#.#.#.#.#..#
  #.##.......##.#
  #.............#
  .#.#.#.#.#.#.#.
  .#.#.#.#.#.#.#.
  .#...........#.
  ..#.#.#.#.#.#..
  ..#.#.#.#.#.#..
  ...#.......#...
  ....#.....#....
  ......###......`)
icon("_i_gcurse_hit", `
  ....#######....
  ..###.#.#.###..
  .##.#.#.#.#.##.
  .#.#.#.#.#.#.#.
  .#..#.#.#.#.#..
  #.##.......##.#
  .#.............
  .#.#.#.#.#.#.#.
  #.#.#.#.#.#.#..
  .#...........#.
  ...#.#.#.#.#.#.
  ..#.#.#.#.#.#..
  ...#.......#...
  ....#.....#....
  ......###......`)
icon("_i_gcurse_joy", `
  ....#######....
  ..###.#.#.###..
  .##.#.#.#.#.##.
  .#.#.#.#.#.#.#.
  #..#.#.#.#.#..#
  ##.##.....##.##
  #.............#
  #.#.#.#.#.#.#.#
  #.#.#.#.#.#.#.#
  #.............#
  #.............#
  .#.#.#.#.#.#.#.
  .#.#.#.#.#.#.#.
  ..#.........#..
  ....#######....`)
icon("_i_back", `
  ...#....
  ..##....
  .######.
  ..##..#.
  ...#..#.
  ......#.
  ..####..`)
icon("_i_note", `
  ..######
  ..######
  ..#....#
  ..#....#
  ###..###
  ###..###`)
icon("_i_play", `
  #...
  ##..
  ###.
  ####
  ###.
  ##..
  #...`)
icon("_i_pause", `
  ##.##
  ##.##
  ##.##
  ##.##
  ##.##
  ##.##
  ##.##`)
icon("_i_prev", `
  #..#..#
  #.##.##
  #######
  #.##.##
  #..#..#`)
icon("_i_next", `
  #..#..#
  ##.##.#
  #######
  ##.##.#
  #..#..#`)

// ---------------------------------------------------------------- shared pieces
// rounded rectangle (2 px corners); fill = filled pill (used for selection / chips)
function rbox(x, y, w, h, fill = false) {
  return (cv) => {
    if (fill) cv.rect(x, y, w, h, "w"); else cv.box(x, y, w, h, "w")
    for (const [cx, cy, dx, dy] of [[x, y, 1, 1], [x + w - 1, y, -1, 1], [x, y + h - 1, 1, -1], [x + w - 1, y + h - 1, -1, -1]]) {
      cv.px(cx, cy, "k"); cv.px(cx + dx, cy, "k"); cv.px(cx, cy + dy, "k")
      cv.px(cx + dx, cy + dy, fill ? "w" : "w")
    }
  }
}
const W = 128, H = 64
const RX = 54                                      // content column: x 54..126 (73 px)
const RW = W - 2 - RX
// portrait: full head with margin, cut at the shoulders; outer hair edge slightly cropped by the column
const rika = (face) => [clip([1, 2, 52, 58], stamp(face, -7, 2))]
// page dots under the header (Home, Focus, Music, System, Stats, Settings); the current page is a short bar
const PAGES = 7, dotX = (i) => RX + 6 + i * 10        // Home, Focus, Music, Play, System, Today, Settings
const header = (time, sound = "_i_snd", page = 0, bt = false) => [
  txt(RX + (bt ? 16 : 18), 3, time, "w", true), ...(bt ? [stamp("_i_bt", 98, 3)] : []), stamp("_i_pc", 106, 4), stamp(sound, 117, 3),
  ...Array.from({ length: PAGES }, (_, i) => i === page ? hline(dotX(i) - 2, 12, 5, "w") : px(dotX(i), 12, "w")),
]
function wrapPx(text, width) {
  const out = []
  let cur = ""
  for (const w of text.split(" ")) {
    const t = cur ? cur + " " + w : w
    if (textW(t) <= width) cur = t
    else { out.push(cur); cur = w }
  }
  if (cur) out.push(cur)
  return out
}
// speech bubble: y 15..45, tail pointing at Rika, text vertically centred, max 3 lines (+ "more" arrow)
function bubble(text, y0 = 15, h = 31) {
  const x0 = RX + 4, w = RW - 4
  const all = wrapPx(text, w - 8), lines = all.slice(0, 3)
  const top = y0 + Math.round((h - lines.length * 9 + 1) / 2)
  return [
    rbox(x0, y0, w, h),
    poly([x0 + 1, y0 + 8, x0 - 4, y0 + 10, x0 + 1, y0 + 13], "k"), line(x0, y0 + 8, x0 - 4, y0 + 10, "w"), line(x0 - 4, y0 + 10, x0, y0 + 13, "w"),
    ...lines.map((s, i) => txt(x0 + 5, top + i * 9, s)),
    ...(all.length > 3 ? [poly([x0 + w - 9, y0 + h - 6, x0 + w - 4, y0 + h - 6, x0 + w - 6.5, y0 + h - 3], "w")] : []),
  ]
}
// bold state chip, bottom-right; changed = inverted for the one-shot "state changed" reaction
function chip(ic, label, changed = false) {
  const lw = textW(label) + label.length          // bold adds 1 px per glyph
  const iw = 10, x = 124 - lw - iw - 2
  const c = changed ? "k" : "w"
  return [
    ...(changed ? [rbox(x - 3, 49, 126 - x + 2, 13, true)] : []),
    stamp(ic, x, 52, changed ? { swap: { w: "k" } } : {}), txt(x + iw + 2, 53, label, c, true),
  ]
}
const screen = (name, ...items) => scene(name, { w: W, h: H, bg: "k" }, ...items)   // no outer frame (user choice)

// list screens (menu, settings): title row + rows with icons; the selected row is a filled pill
function list(title, ticon, rows, sel, top) {
  const y0 = top ?? 15, items = []
  if (ticon) items.push(stamp(ticon, RX + 4, y0 + 1))
  items.push(txt(RX + (ticon ? 15 : 5), y0 + 1, title, "w", true))
  items.push(poly([122, y0 + 5, 126, y0 + 5, 124, y0 + 2], "w"))             // scroll up
  rows.forEach(([ic, label, arrow, value], i) => {          // value: right-aligned setting value (Settings)
    const y = y0 + 10 + i * 9
    if (i === sel) {
      items.push(rbox(RX + 2, y - 1, RW - 3, 9, true))
      items.push(poly([RX + 3, y + 1, RX + 3, y + 7, RX + 6, y + 4], "k"))
      items.push(stamp(ic, RX + 8, y, { swap: { w: "k" } }), txt(RX + 19, y + 1, label, "k", true))
      if (value) items.push(txt(122 - textW(value), y + 1, value, "k"))
      else if (arrow) items.push(poly([122, y + 1, 125, y + 4, 122, y + 7], "k"))
    } else {
      items.push(stamp(ic, RX + 8, y), txt(RX + 19, y + 1, label))
      if (value) items.push(txt(122 - textW(value), y + 1, value))
    }
  })
  items.push(poly([122, 59, 126, 59, 124, 62], "w"))                         // scroll down
  return items
}

// ---------------------------------------------------------------- the screen set
screen("r01_home", ...rika("neutral"), ...header("13:29"),
  ...bubble("Back to work? I'll keep you company."), ...chip("_i_cup", "IDLE"))

screen("r02_working", ...rika("happy"), ...header("13:31"),
  ...bubble("It works! Told you."), ...chip("_i_keys", "WORKING"))

screen("r03_focus", ...rika("focused"), ...header("13:32", "_i_snd", 1),
  rbox(RX + 4, 15, RW - 4, 31),
  stamp("_i_tomato", RX + 9, 20),
  txt(RX + 26, 18, "Focus"), txt(RX + 26, 27, "24:37", "w", true),
  rbox(RX + 9, 38, RW - 14, 5), rect(RX + 11, 39, 30, 3, "w"),            // progress (elapsed)
  ...chip("_i_timer", "POMODORO"))

screen("r04_break", ...rika("relaxed"), ...header("14:05"),
  ...bubble("Break time! Stretch a bit and hydrate!"), ...chip("_i_leaf", "BREAK"))

screen("r07_notify", ...rika("surprised"), ...header("14:05"),
  stamp("_i_bell", RX + 5, 16), txt(RX + 16, 16, "Notifications", "w"), hline(RX + 4, 25, RW - 4, "w"),
  rbox(RX + 4, 29, RW - 4, 21),
  txt(RX + 8, 33, "Build passed!"), stamp("_i_check", 117, 34), txt(RX + 8, 42, "VS Code"))

screen("r09_sleep", ...rika("sleepy"), ...header("13:32"),
  rbox(RX + 4, 15, RW - 4, 39),
  poly([RX + 5, 23, RX, 25, RX + 5, 28], "k"), line(RX + 4, 23, RX, 25, "w"), line(RX, 25, RX + 4, 28, "w"),
  stamp("_i_moon", RX + 8, 18), txt(RX + 22, 18, "Sleeping...", "w"),
  ...wrapPx("I'll be here when you're back!", RW - 14).slice(0, 3).map((l, i) => txt(RX + 9, 28 + i * 8, l)))


// rounded digits 10x16 (approved style), for big numbers on cards
const ROUND = [
  `..######..\n.########.\n###....###\n##......##\n##......##\n##......##\n##......##\n##......##\n##......##\n##......##\n##......##\n##......##\n##......##\n###....###\n.########.\n..######..`,
  `....##....\n...###....\n..####....\n.##.##....\n....##....\n....##....\n....##....\n....##....\n....##....\n....##....\n....##....\n....##....\n....##....\n....##....\n.########.\n.########.`,
  `..######..\n.########.\n###....###\n.......###\n.......##.\n......###.\n.....###..\n....###...\n...###....\n..###.....\n.###......\n###.......\n##........\n##........\n##########\n##########`,
  `..######..\n.########.\n###....###\n.......###\n........##\n.......###\n...######.\n...######.\n.......###\n........##\n........##\n........##\n.......###\n###....###\n.########.\n..######..`,
  `.....###..\n....####..\n...##.##..\n..##..##..\n.##...##..\n##....##..\n##....##..\n##########\n##########\n......##..\n......##..\n......##..\n......##..\n......##..\n......##..\n......##..`,
  `##########\n##########\n##........\n##........\n##........\n########..\n#########.\n.......###\n........##\n........##\n........##\n........##\n.......###\n###....###\n.########.\n..######..`,
  `..######..\n.########.\n###....###\n##........\n##........\n##........\n########..\n#########.\n###....###\n##......##\n##......##\n##......##\n##......##\n###....###\n.########.\n..######..`,
  `##########\n##########\n.......###\n.......##.\n......###.\n......##..\n.....###..\n.....##...\n....###...\n....##....\n....##....\n...###....\n...##.....\n...##.....\n...##.....\n...##.....`,
  `..######..\n.########.\n###....###\n##......##\n##......##\n###....###\n.########.\n.########.\n###....###\n##......##\n##......##\n##......##\n##......##\n###....###\n.########.\n..######..`,
  `..######..\n.########.\n###....###\n##......##\n##......##\n##......##\n###....###\n.#########\n..########\n........##\n........##\n........##\n........##\n###....###\n.########.\n..######..`,
]
ROUND.forEach((g, n) => sprite("_rnd" + n, { w: 10, h: 16 }, g.replace(/#/g, "w")))
const two = (prefix, s, x, y, gap = 2, w = 10) => [stamp(prefix + s[0], x, y), stamp(prefix + s[1], x + w + gap, y)]

// ---------------------------------------------------------------- Home: ambient cards (no tail = Rika isn't talking)
const card = () => rbox(RX + 4, 15, RW - 4, 31)
screen("r01b_date", ...rika("neutral"), ...header("15:10"), card(),
  ...two("_rnd", "01", RX + 9, 22), txt(RX + 38, 22, "Mon", "w", true), txt(RX + 38, 32, "Dec"),
  ...chip("_i_cup", "IDLE"))
screen("r01c_today", ...rika("neutral"), ...header("15:10"), card(),
  txt(RX + 9, 18, "Today", "w", true),
  stamp("_i_tomato", RX + 8, 28), txt(RX + 22, 30, "3"), txt(RX + 30, 30, "sessions"),
  stamp("_i_timer", RX + 9, 37), txt(RX + 22, 38, "1h15m"),
  ...chip("_i_cup", "IDLE"))
screen("r01d_build", ...rika("neutral"), ...header("15:10"), card(),
  txt(RX + 9, 18, "Last build", "w", true),
  txt(RX + 9, 29, "Passed"), stamp("_i_check", RX + 37, 30), txt(RX + 9, 38, "2 min ago"),
  ...chip("_i_cup", "IDLE"))


// ---------------------------------------------------------------- System monitoring (agent metrics)
// mini bar: outline + fill by percent
const mbar = (x, y, w, pct) => [box(x, y, w, 5, "w"), rect(x + 1, y + 1, Math.round((w - 2) * pct / 100), 3, "w")]

// ambient card: CPU / RAM / temperature at a glance
screen("r01e_system", ...rika("neutral"), ...header("15:10"), card(),
  ...[["CPU", 42, "42%"], ["RAM", 63, "63%"], ["TMP", 61, "61°"]].flatMap(([l, p, v], i) => {
    const y = 18 + i * 9
    return [txt(RX + 8, y, l), ...mbar(RX + 26, y, 26, p), txt(124 - textW(v), y, v)]
  }),
  ...chip("_i_cup", "IDLE"))

// alert: a heads-up card + worried face (same slot as notifications)
screen("r11_alert", ...rika("surprised"), ...header("15:20"),
  stamp("_i_warn", RX + 5, 15), txt(RX + 16, 16, "Heads up", "w", true), hline(RX + 4, 25, RW - 4, "w"),
  rbox(RX + 4, 29, RW - 4, 21),
  stamp("_i_ram", RX + 8, 33), txt(RX + 19, 33, "RAM at 92%"), txt(RX + 8, 42, "Free some up?"))


// ---------------------------------------------------------------- Music (the agent reads Windows' media controls)
// long text is cut with ".." to fit (same rule as the firmware's gfx.fit)
const fit = (s, w, bold = false) => {
  const tw = (t) => textW(t) + (bold ? t.length : 0)
  if (tw(s) <= w) return s
  while (s && tw(s + "..") > w) s = s.slice(0, -1)
  return s.trimEnd() + ".."
}
const pbar = (x, y, w, pct) => [rbox(x, y, w, 5), rect(x + 2, y + 1, Math.round((w - 4) * pct / 100), 3, "w")]

// Home ambient card while something plays
screen("r01f_music", ...rika("neutral"), ...header("15:30"), card(),
  stamp("_i_note", RX + 9, 19), txt(RX + 20, 18, fit("Blinding Lights", 121 - RX - 20, true), "w", true),
  txt(RX + 9, 28, fit("The Weeknd", 121 - RX - 9)),
  stamp("_i_play", RX + 9, 37), ...pbar(RX + 16, 38, 121 - RX - 16, 38),
  ...chip("_i_cup", "IDLE"))



// ---------------------------------------------------------------- turn-first navigation (pages + touch), for review
// Turn = next / previous page; press = the page's action; hold = its second action; touch tap = pet / back.
// Focus page before a session: press to start, hold to change the length
screen("r14_focus_idle", ...rika("cool"), ...header("13:40", "_i_snd", 1), card(),
  stamp("_i_tomato", RX + 9, 20), txt(RX + 26, 18, "Focus"), txt(RX + 26, 27, "25:00", "w", true),
  txt(RX + 9, 37, "Press to go"),
  ...chip("_i_cup", "IDLE"))

// ---- full-width pages (one purpose each, no portrait): Music, System, Stats, Settings.
// Time, sound and page dots stay exactly where they are on the portrait pages, so turning never makes them jump;
// the page's icon + name take the top-left where Rika's head would be.
const fwHead = (time, icon, title, page) => [
  stamp(icon, 3, 3), txt(14, 3, title, "w", true),
  txt(RX + 18, 3, time, "w", true), stamp("_i_pc", 106, 4), stamp("_i_snd", 117, 3),
  ...Array.from({ length: PAGES }, (_, i) => i === page ? hline(dotX(i) - 2, 12, 5, "w") : px(dotX(i), 12, "w")),
]
const lit = (ic, x, y) => [rbox(x - 2, y - 2, 11, 9, true), stamp(ic, x, y, { swap: { w: "k" } })]
const music = (name, skip) => screen(name, ...fwHead("15:30", "_i_note", "Music", 2),
  txt(4, 18, fit("Blinding Lights", 120, true), "w", true),
  txt(4, 28, fit("The Weeknd", 120)),
  ...pbar(4, 40, 120, 40),
  txt(4, 52, "1:24"), txt(124 - textW("3:20"), 52, "3:20"),
  ...(skip ? lit("_i_prev", 46, 53) : [stamp("_i_prev", 46, 53)]), stamp("_i_pause", 62, 52),
  ...(skip ? lit("_i_next", 76, 53) : [stamp("_i_next", 76, 53)]))
music("p_music", false)
music("p_music_skip", true)        // hold, then turn: skip buttons lit; 3 s without turning ends it

screen("p_system", ...fwHead("15:12", "_i_cpu", "System", 4),
  ...[["_i_cpu", "CPU", 42, "42%"], ["_i_ram", "RAM", 63, "63%"], ["_i_disk", "Disk", 72, "72%"], ["_i_temp", "Temp", 61, "61°C"]].flatMap(([ic, l, pct, v], i) => {
    const y = 17 + i * 11
    return [stamp(ic, 3, y), txt(14, y + 1, l), ...mbar(42, y + 1, 56, pct), txt(124 - textW(v), y + 1, v)]
  }))

screen("p_stats", ...fwHead("13:32", "_i_bars", "Today", 5),
  ...two("_rnd", "06", 6, 20), txt(6, 42, "sessions"),
  hline(46, 18, 1, "k"),
  stamp("_i_pc", 52, 22), txt(64, 22, "Focus"), txt(124 - textW("4h12m"), 22, "4h12m"),
  stamp("_i_keys", 52, 34), txt(64, 34, "Code"), txt(124 - textW("3h05m"), 34, "3h05m"),
  stamp("_i_check", 52, 47), txt(64, 46, "Builds"), txt(124 - textW("14"), 46, "14"))

// settings: 7 rows at full width, 5 visible; the list scrolls (sel -1 = at rest), small arrows show more above/below
const ROWS_VISIBLE = 5
const fwList = (rows, sel, top = 0) => [
  ...rows.slice(top, top + ROWS_VISIBLE).flatMap(([ic, label, value], j) => {
    const i = top + j, y = 16 + j * 9
    return i === sel
      ? [rbox(2, y - 1, 124, 9, true), stamp(ic, 6, y, { swap: { w: "k" } }), txt(17, y + 1, label, "k", true), ...(value ? [txt(121 - textW(value), y + 1, value, "k")] : [])]
      : [stamp(ic, 6, y), txt(17, y + 1, label), ...(value ? [txt(121 - textW(value), y + 1, value)] : [])]
  }),
  ...(top > 0 ? [hline(123, 14, 3, "w"), px(124, 13, "w")] : []),
  ...(top + ROWS_VISIBLE < rows.length ? [hline(123, 61, 3, "w"), px(124, 62, "w")] : []),
]
const SETS = [["_i_disp", "Brightness", "Medium"], ["_i_snd", "Sound", "On"], ["_i_timer", "Focus length", "25 min"],
["_i_form", "Form", "Girl"], ["_i_studio", "Animation studio", ""], ["_i_info", "About Rika", ""], ["_i_power", "Power off", ""],
["_i_back", "Back", ""]]
screen("p_settings", ...fwHead("13:31", "_i_gear", "Settings", 6), ...fwList(SETS, -1, 0))
screen("p_settings_edit", ...fwHead("13:31", "_i_gear", "Settings", 6), ...fwList(SETS, 3, 0))
screen("p_settings_end", ...fwHead("13:31", "_i_gear", "Settings", 6), ...fwList(SETS, 7, 3))

// ---------------------------------------------------------------- Form chooser: turn picks, press switches
const center = (s, bold) => 64 - Math.floor((textW(s) + (bold ? s.length : 0)) / 2)
// the chooser takes the whole display: three cards, each form's face (the middle of the portrait, as on Home),
// its name on a pill at the bottom, a check on the current form. (Eyes Form's card is drawn by firmware/eyes.py,
// so the mockup leaves its face out; tools/ui_preview.py does the same.)
const CARD_W = 42
const formCard = (i, face, label, selected, current) => {
  const x = i * (CARD_W + 1), pw = textW(label) + label.length + 8, px0 = x + CARD_W / 2 - Math.floor(pw / 2)
  return [
    ...(face ? [clip([x + 1, 2, CARD_W - 2, 57], stamp(face, x - 13, 1))] : []),
    ...(selected ? [rbox(x, 0, CARD_W, 64)] : []),
    rect(px0, 53, pw, 11, "k"),                                  // a dark gap so the pill reads over her art
    rbox(px0 + 1, 54, pw - 2, 10, selected),
    txt(px0 + 5, 56, label, selected ? "k" : "w", true),
    ...(current ? [rect(x + CARD_W - 13, 2, 11, 8, "k"), stamp("_i_check", x + CARD_W - 11, 3)] : []),
  ]
}
screen("p_form", ...formCard(0, "neutral", "Girl", false, true), ...formCard(1, "c_neutral", "Curse", true, false),
  ...formCard(2, null, "Eyes", false, false))

// ---------------------------------------------------------------- Animation studio (Curse Form shown)
// expressions show as soon as you turn to them; only animations and effects have something to play
const studio = (name, face, count, item, kind, playable) => screen(name, ...rika(face), ...header("15:40", "_i_snd", 6),
  txt(RX + 5, 16, "Studio", "w", true), txt(124 - textW(count), 16, count), hline(RX + 4, 25, RW - 4, "w"),
  rbox(RX + 4, 29, RW - 4, 21), txt(RX + 8, 33, item, "w", true), txt(RX + 8, 42, kind),
  ...(playable ? [stamp("_i_play", RX + 6, 53), txt(RX + 13, 53, "Press to play")] : [txt(RX + 6, 53, "Turn for more")]))
studio("s_studio", "c_roar", "4/19", "Roar", "Expression", false)
studio("s_studio_anim", "c_emerge_3", "15/19", "Emerge", "Animation", true)

// ---------------------------------------------------------------- boot: power on, a real checklist, then she appears
screen("b_power",
  txt(center("RIKA OS", true), 10, "RIKA OS", "w", true),
  txt(center("Responsive Interactive"), 23, "Responsive Interactive"), txt(center("Keepsake Assistant"), 32, "Keepsake Assistant"),
  rbox(24, 42, 80, 7), rect(26, 44, 46, 3, "w"))
const triR = (x, y) => [1, 2, 3, 3, 2, 1].map((w, i) => hline(x, y + i, w, "w"))   // = the firmware's gfx.tri_right
const bootLine = (y, label, value, bold = false) => {
  const vw = textW(value), lw = textW(label)
  const dots = []
  for (let x = 12 + lw + 3; x < 124 - vw - 3; x += 2) dots.push(px(x, y + 5, "w"))
  return [...triR(4, y), txt(10, y, label, "w", bold), ...dots, txt(124 - vw, y, value)]
}
screen("b_init",
  ...bootLine(4, "Core", "OK"), ...bootLine(15, "Personality", "Curse"), ...bootLine(26, "Clock", "OK"),
  ...bootLine(37, "Link (PC)", "waiting"),
  ...triR(4, 52), txt(10, 52, "Awakening...", "w", true))
screen("b_reveal_girl", ...rika("happy"), ...header("13:29"), ...bubble("Hi! Ready when you are."), ...chip("_i_cup", "IDLE"))
screen("b_reveal_curse", ...rika("c_amused"), ...header("13:29"), ...bubble("...You called?"), ...chip("_i_cup", "IDLE"))

// ---------------------------------------------------------------- Curse Form versions of the main screens
screen("cs_home", ...rika("c_neutral"), ...header("13:29"),
  ...bubble("Back to work. Try not to bore me."), ...chip("_i_cup", "IDLE"))
screen("cs_focus", ...rika("c_focused"), ...header("13:32", "_i_snd", 1),
  rbox(RX + 4, 15, RW - 4, 31), stamp("_i_tomato", RX + 9, 20),
  txt(RX + 26, 18, "Focus"), txt(RX + 26, 27, "24:37", "w", true),
  rbox(RX + 9, 38, RW - 14, 5), rect(RX + 11, 39, 30, 3, "w"), ...chip("_i_timer", "POMODORO"))
screen("cs_notify", ...rika("c_enraged"), ...header("14:05"),
  stamp("_i_bell", RX + 5, 16), txt(RX + 16, 16, "Notifications", "w"), hline(RX + 4, 25, RW - 4, "w"),
  rbox(RX + 4, 29, RW - 4, 21), txt(RX + 8, 33, "Build failed!"), stamp("_i_cross", 117, 34), txt(RX + 8, 42, "VS Code"))
screen("cs_alert", ...rika("c_alert"), ...header("15:20"),
  stamp("_i_warn", RX + 5, 15), txt(RX + 16, 16, "Heads up", "w", true), hline(RX + 4, 25, RW - 4, "w"),
  rbox(RX + 4, 29, RW - 4, 21), stamp("_i_ram", RX + 8, 33), txt(RX + 19, 33, "RAM at 92%"), txt(RX + 8, 42, "Free some up?"))
screen("cs_sleep", ...rika("c_dormant"), ...header("13:32"),
  rbox(RX + 4, 15, RW - 4, 39),
  poly([RX + 5, 23, RX, 25, RX + 5, 28], "k"), line(RX + 4, 23, RX, 25, "w"), line(RX, 25, RX + 4, 28, "w"),
  stamp("_i_moon", RX + 8, 18), txt(RX + 22, 18, "Sleeping...", "w"),
  ...wrapPx("Wake me when it's worth it.", RW - 14).slice(0, 3).map((l, i) => txt(RX + 9, 28 + i * 8, l)))

// review sheet for this round
scene("forms_review", { w: 4 * W + 3 * 6, h: 4 * H + 3 * 6, bg: "k" },
  ...["b_power", "b_init", "b_reveal_girl", "b_reveal_curse", "cs_home", "cs_focus", "cs_notify", "cs_alert",
    "cs_sleep", "p_form", "s_studio", "s_studio_anim", "p_settings", "p_settings_edit", "p_settings_end"]
    .map((n, i) => stamp(n, (i % 4) * (W + 6), Math.floor(i / 4) * (H + 6))))

// the map: six pages in turning order, with what press / hold do on each
const MAP = [
  ["r01_home", "Home", "press: chat", "hold: mute"], ["r14_focus_idle", "Focus", "press: start", "hold: length"],
  ["p_music", "Music", "press: play", "hold: skip"], ["p_system", "System", "live", ""],
  ["p_stats", "Today", "your day", ""], ["p_settings", "Settings", "press: open", ""],
]
scene("nav_map", { w: 6 * W + 5 * 8, h: H + 34, bg: "k" },
  ...MAP.flatMap(([n, label, a, b], i) => {
    const x = i * (W + 8)
    return [stamp(n, x, 0), txt(x + 2, H + 5, label, "w", true), txt(x + 2, H + 15, a), txt(x + 2, H + 24, b)]
  }))

// ---------------------------------------------------------------- contact sheet: every screen on the firmware
// rows: Home (bubble + ambient cards) / activity / menus / info / music + system
const NAMES = [
  "r01_home", "r01b_date", "r01c_today", "r01d_build", "r01e_system", "r01f_music", "r09_sleep",
  "r02_working", "r03_focus", "r04_break", "r07_notify", "r11_alert", "r14_focus_idle", "p_music",
  "p_music_skip", "p_system", "p_stats", "p_settings", "p_settings_edit",
]
scene("screen_set", { w: 7 * W + 6 * 6, h: 3 * H + 2 * 6, bg: "k" },
  ...NAMES.map((n, i) => stamp(n, (i % 7) * (W + 6), Math.floor(i / 7) * (H + 6))))

// ---------------------------------------------------------------- the Play page (Bug Hunt) while you're not playing
// a still from the game on the left (the same sprites the game draws), best and last score on the right
const playPage = (name, best, last) => screen(name, ...fwHead("15:20", "_i_game", "Play", 3),
  stamp("_i_gring", 19, 27), stamp("_i_ggirl", 22, 30), line(39, 31, 43, 29, "w"), hline(48, 26, 2, "w"),
  stamp("_i_gbug_a", 5, 16), stamp("_i_gbug_b", 49, 43), stamp("_i_gbug_a", 8, 49), stamp("_i_gbug_b", 46, 13),
  txt(66, 17, "Bug Hunt", "w", true),
  txt(66, 29, "Best"), txt(124 - textW(best), 29, best),
  txt(66, 38, "Last"), txt(124 - textW(last), 38, last),
  stamp("_i_play", 66, 53), txt(72, 53, "Press to go"))
playPage("p_play", "1240", "380")

// ---------------------------------------------------------------- phone (Android, Gadgetbridge over BLE)
// a notification: app in the header, title bold, the message wrapped to two lines; a call: who, number, hint
const phoneBox = (ic, head, l1, l2, l3) => [
  stamp(ic, RX + 5, 16), txt(RX + 16, 16, fit(head, 124 - RX - 16)), hline(RX + 4, 25, RW - 4, "w"),
  rbox(RX + 4, 29, RW - 4, 30),
  txt(RX + 8, 33, fit(l1, RW - 12, true), "w", true), txt(RX + 8, 42, l2), txt(RX + 8, 51, l3)]
const msgLines = (body) => {
  const w = wrapPx(body, RW - 12)
  return [w[0] || "", w.length > 2 ? fit(w[1] + " " + w.slice(2).join(" "), RW - 12) : (w[1] || "")]
}
screen("r15_phone", ...rika("surprised"), ...header("14:05", "_i_snd", 0, true),
  ...phoneBox("_i_msg", "WhatsApp", "Mom", ...msgLines("Did you eat? Call me when you are free")))
screen("r16_call", ...rika("surprised"), ...header("14:05", "_i_snd", 0, true),
  ...phoneBox("_i_phone", "Incoming", "Mom", "Press: answer", "Hold: decline"))
