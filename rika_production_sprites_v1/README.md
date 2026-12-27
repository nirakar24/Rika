# RIKA production expression sprites v1

## Included
- 12 individual 48x48 PNG files (strict 1-bit monochrome)
- 12 individual PBM files
- `rika_sprites.py` packed byte arrays for MicroPython
- `rika_sprites.h` C/C++ byte arrays
- `rika_expression_sprites_preview.png` contact sheet

## Expressions
Happy, Neutral, Sad, Cool, Bored, Angry, Wink, Love, Thinking, Smug, Surprised, Sleepy.

## Bitmap format
- 48 x 48 pixels
- 1-bit black/white
- 6 bytes per row
- 288 bytes per sprite
- Row-major, most-significant bit first
- Set bit = white/foreground

## MicroPython example
```python
from rika_sprites import show_expression
show_expression(oled, "happy")  # x=40, y=8 on a 128x64 display
```

The OLED driver must provide `fill(0)`, `pixel(x, y, color)`, and `show()`.
These image assets are controller-independent. Confirm your exact SH1106 module/driver
before wiring the display routine into the final firmware.

## Note
These are thresholded 48x48 crops from the generated expression reference sheet.
They are usable prototype sprites, but should be manually pixel-edited after an OLED
hardware test for the cleanest facial readability.
