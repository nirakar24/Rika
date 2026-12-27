<h1 align="center">Rika</h1>

<p align="center">A desk companion that answers calls, plays your music, keeps you focused<br>and has opinions when your code breaks.</p>

<p align="center"><a href="https://nirakarjena.vercel.app/work/rika">See the full story</a> · <a href="#build-your-own">Build your own</a> · <a href="WIRING.md">Wiring</a></p>

![Rika, a small matte black desk device with a pixel-art spirit on its screen and a knob in a grey ring](docs/rika.webp)

Rika lives in a 96 × 66 × 60 mm box with a 1.3-inch screen, a knob and a buzzer. She runs on a Raspberry Pi Pico W with 264 KB of memory, less than one photo on your phone. This was my first electronics build.

## What she does

| | |
|---|---|
| **Phone calls** | A call rings on your desk with the caller's name. Press the knob to answer, hold it to decline. |
| **Messages** | Shows notifications from an Android phone over Bluetooth. |
| **Music** | Shows what's playing on the phone or the PC. Press to play or pause. Hold, then turn the knob, to skip. |
| **Focus** | Runs focus sessions and breaks, and keeps count. |
| **Your code** | Reacts when a build or test passes or fails in VS Code. She's less polite when it fails. |
| **Your PC** | Shows processor, memory, disk and temperature. |
| **Bug Hunt** | A small game. Bugs crawl in from every side and you turn the knob to aim. |

Pat the top of her case to wake her up. She has three forms, Girl, Curse and Eyes, each with its own look, and you pick one in Settings.

<table>
  <tr>
    <td width="50%"><img src="docs/rika-screens.webp" alt="Six of Rika's screens: idle, build failed, incoming call, music player, focus timer and system use"><br>Idle, a failed build, a phone call, music, a focus session and system use.</td>
    <td width="50%"><img src="docs/rika-close.webp" alt="Rika's front up close, with a focus timer beside the metal-edged knob"><br>Up close, during a focus session.</td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/rika-parts.webp" alt="An exploded view of Rika's ten parts, from the knob at the front to the back cover"><br>Every part, in the order it goes together.</td>
    <td width="50%"><img src="docs/rika-inside.webp" alt="Rika from behind with the cover off, showing where each board sits"><br>Where each board sits. The wiring is left out.</td>
  </tr>
</table>

<p align="center"><img width="60%" src="docs/rika-desk.webp" alt="A photo of the real Rika, plugged in on a wooden desk with cables around it"><br>The real Rika, on my desk.</p>

## How it fits together

```mermaid
flowchart LR
  V[VS Code extension] --> A[Windows app]
  A -- "USB: time, builds, music, system" --> R((Rika))
  R -- "play, skip" --> A
  P[Android phone] -- "Bluetooth: calls, messages, music" --> R
  R -- "answer, decline, play, skip" --> P
```

Messages from the PC are single lines of text, such as `E fail` for a broken build. The phone side uses the free [Gadgetbridge](https://gadgetbridge.org) app, so there's no phone app to write: Rika introduces herself as a Bangle.js watch.

Timers, moods, pages and the game are plain Python with no hardware in them, so most of Rika can be tested on a PC in seconds.

| Folder | What's inside |
|---|---|
| `firmware/` | Everything that runs on the Pico, in MicroPython |
| `agent/` | The Windows app, in C#. It sits in the tray and talks to Rika over USB |
| `vscode-rika/` | The VS Code extension |
| `enclosure/` | The case, in OpenSCAD, with files ready to print and laser cut |
| `art/` | Her pixel art and screens, as code |
| `tools/` | The simulator, the deploy script and the art exporters |
| `bench/` | Small scripts that test one part at a time |

## Build your own

**Parts:** a Raspberry Pi Pico W, a 1.3-inch SH1106 screen and rotary encoder on one module (HW-787AB), a passive buzzer, a DS1302 clock module and a TTP223 touch sensor. No resistors or custom boards are needed. [WIRING.md](WIRING.md) lists every connection, and the [enclosure notes](enclosure/README.md) cover printing and assembly.

**1. Put the software on the Pico.** Install [MicroPython](https://micropython.org/download/RPI_PICO_W/) on it first, then run this from Git Bash or any other shell. Use your own port in place of `COM11`:

```bash
pip install "mpy-cross>=1.27,<1.28" mpremote
sh tools/deploy.sh COM11
```

**2. Build the Windows app** with the .NET 10 SDK:

```bash
dotnet publish agent/RikaAgent.csproj -c Release -o agent/out
```

Run `agent/out/RikaAgent.exe` and it finds Rika by itself. To see the processor temperature, it needs to run as administrator.

**3. Connect your phone.** In Gadgetbridge, add a new device and pick **Bangle.js Rika**.

**4. Add the VS Code extension** if you want her to follow your builds. [Its own page](vscode-rika/README.md) lists the settings.

```bash
code --install-extension vscode-rika/rika-companion-0.4.0.vsix
```

## Test it without the hardware

The simulator runs the real firmware on a PC, with a scripted knob, phone and computer. It saves a picture of each screen in `tools/out`.

```bash
python tools/sim.py          # the whole device
python firmware/mood.py      # one part's own test
node vscode-rika/test.js     # the extension
```

On the bench, `bench/all.py` checks each part in turn and tells you which pin isn't responding.

## Good to know

- The phone side needs Android. Rika has no microphone, so you talk on the phone as usual.
- The PC app is for Windows.
- To redraw the effects in `art/fx`, put [pixelfx](https://github.com/patch-gg/pixelfx) in `.claude/skills/pixelfx`. You don't need it to build or run Rika.

Rika's Curse Form is fan art inspired by *Jujutsu Kaisen*. This is a personal project, not affiliated with or endorsed by its creators.
