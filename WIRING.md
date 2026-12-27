# Wiring / Pin Assignments

Running log of every GPIO connection made so far, for building the final circuit diagram later.

## Pico W Pinout Reference
Physical pin numbers vs GPIO (GP) numbers differ — this doc uses **GP numbers** (as used in MicroPython code), since that's what the scripts reference directly.

## OLED Display (HW-787AB 1.3" SH1106) + EC11 Rotary Encoder Combo Module

Single module — display and encoder share the board, silkscreen labels: CON / SDA / SCL / PSH / TRA / TRB / BAK / GND / VCC

| Module pin | Function | Pico pin | Notes |
|---|---|---|---|
| VCC | Power | 3V3 (physical pin 36) | |
| GND | Ground | GND (physical pin 38) | |
| SDA | I2C data | GP0 | I2C(0) |
| SCL | I2C clock | GP1 | I2C(0) |
| TRA | Encoder rotation channel A | GP3 | Internal pull-up (`Pin.PULL_UP`) |
| TRB | Encoder rotation channel B | GP2 | Internal pull-up |
| PSH | Encoder's built-in push button | GP4 | Internal pull-up |
| BAK | Extra "back" button on module | GP5 | Internal pull-up. **Not wired in the final build** (unused; pull-up keeps it idle) |
| CON | Extra "confirm" button on module | GP6 | Internal pull-up. **Not wired in the final build** |

**Driver:** SH1106 (not SSD1306) — I2C address default `0x3c`.

**Verified 2026-11-30, re-verified after rewiring 2026-12-01** (`bench/all.py`: ALL PASS): OLED 0 I2C errors over 300 frames at 400 kHz (~32 fps).
Encoder = **4 raw steps per detent**, clockwise counts **up**. Module has its own pull-ups on TRA/TRB/PSH; BAK/CON rely on the Pico's.
The earlier "dead knob" was the jumpers being shifted one pin. If input acts weird, run `bench/all.py` first: a failing step names the pin that actually reacted.

## Passive Buzzer Module

| Module pin | Pico pin | Notes |
|---|---|---|
| VCC | VBUS / 5V (physical pin 40) | Running at 5V instead of 3V3 for more volume — rated 1.5-15V DC |
| GND | GND | |
| S (signal) | GP7 | Driven via `machine.PWM` — vary `freq()` for different tones. **Measured loudest at 2000Hz** — use this as the base tone for alerts, vary duration/pattern rather than pitch for different event types. **Default volume: `duty_u16(6000)`** ("medium", picked 2026-11-30 via `bench/buzzer.py`; 32768 is too loud for a desk) |

**Note:** breadboard power rails split in the middle on the 840-point board — confirm all VCC/GND wires for each module land on the same rail segment as the Pico's feed, or bridge the gap with a jumper.

## WS2812B RGB LED — dropped (2026-11-30)

Soldering its pads was too fiddly. GP8 is free.

## DS1302 RTC module (ordered: robu SKU 393305, with CR2032)

Keeps the clock through power loss. Every wire is one Pico pin to one module pin, so nothing needs splitting:
the RTC is **powered from a GPIO** that firmware switches on (it draws under 1 mA).

| Module pin | Pico | Physical pin | Notes |
|---|---|---|---|
| VCC | GP11 | 15 | driven high by firmware = RTC power |
| GND | GND | 13 | |
| CLK | GP10 | 14 | |
| DAT | GP9 | 12 | bidirectional data |
| RST | GP8 | 11 | chip enable (CE) |

## Touch sensor (TTP223B), bought (2 pcs, one spare)

A TTP223 capacitive touch module, taped inside the shell under the top surface. It senses through the 2.4 mm PETG
wall: a "head pat". Firmware is ready (`controls.py`, GP12 with a pull-down, so nothing happens until it's fitted).

| TTP223 pin | Pico | Physical pin | Notes |
|---|---|---|---|
| VCC | GP13 | 17 | driven high by firmware = sensor power (it draws microamps; pin 36 is taken by the OLED) |
| GND | GND | 18 | its own GND pin |
| I/O | GP12 | 16 | high while touched (module's default mode, no jumpers) |

If it doesn't trigger through the wall, bridge the module's sensitivity pad as its datasheet describes, or use a
thinner spot of the shell.

## Not Yet Wired

- Additional standalone tactile push buttons — not needed for the desk pet (encoder + PSH/BAK/CON cover all input)

## Full Pin Map (desk pet)

| GP | Physical pin | Used by |
|---|---|---|
| GP0 / GP1 | 1 / 2 | OLED SDA / SCL (I2C0) |
| GP2 / GP3 | 4 / 5 | Encoder TRB / TRA (module order PSH,TRA,TRB = GP4,GP3,GP2, a straight run) |
| GP4 / GP5 / GP6 | 6 / 7 / 9 | PSH / BAK / CON buttons |
| GP7 | 10 | Buzzer signal (PWM) |
| GP8 / GP9 / GP10 / GP11 | 11 / 12 / 14 / 15 | DS1302 RST / DAT / CLK / VCC |
| GP12 / GP13 | 16 / 17 | TTP223 touch I/O / VCC |
| 3V3 | 36 | OLED module VCC |
| VBUS (5V) | 40 | Buzzer VCC |
| GND | 38 / 33 / 13 / 18 | OLED / buzzer / RTC / touch (each its own GND pin) |

## Notes for Circuit Diagram

- No external resistors. OLED module has onboard I2C pull-ups, buttons use Pico's internal `Pin.PULL_UP`
- Power: OLED on 3V3; buzzer on VBUS (5V, only present when powered over USB — fine, since the device is always USB-powered)
