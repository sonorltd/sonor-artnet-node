# ArtNet Node case (v2.4.0)

One printed case and lid for the two ESP32 Art-Net node boards, WT32-ETH01 and Waveshare ESP32-P4-POE-ETH, with a drop-in mount that changes with the board. Network and USB-C power at one end, **DMX on an RJ45** and three status lights at the other, and an ear each side to screw it to a wall or cabinet. 114 × 53 × 39.2 mm (77 over the ears). One Sonor logo and wordmark, 17 mm high, is engraved 0.6 mm deep in the lid. The lid has no vents; the air slots are low on one long side, four each side of the mounting ear and 4 mm clear of it. No supports.

| Board | Mount | Power |
|---|---|---|
| WT32-ETH01 | AN-P03 | 5 V USB-C |
| Waveshare ESP32-P4-POE-ETH | AN-P04, and AN-P06 closes the USB-C opening | PoE from the switch |

The Nano is no longer supported: its mount (AN-P05) was last in v2.3.0.

## Build

1. Flash the board first, on the bench. The WT32 needs the USB-serial adapter; the Waveshare uses its own USB socket, which ends up inside the case. Both update over the network after that.
2. Melt the three M3 inserts into the posts, level with the top.
3. Punch three short solid Cat5e cores into the DMX jack: white/orange (pin 1), orange (pin 2), and white/brown with brown joined (pins 7 and 8).
4. Click the jack into the DMX end from inside, fixed hook at the bottom, sprung latch at the top.
5. Solder the wires to the node board's pins, from the table on sheet E-01. Jumper plugs do not fit under the board.
6. Tuck the far edge of the board under the lips of its mount, then lower the RJ45 end on to the front shelf.
7. Drop the mount into the case with the RJ45 in the notch.
8. Drop the RS-485 module into its cradle, screw terminal towards the DMX jack, and fix it with one 2.5 mm cable tie through the saddle.
9. WT32: solder 5 V and GND wires to the USB-C breakout and stand it in its slot, socket facing out. PoE board: put the AN-P06 blank in that slot.
10. Cut three LEDs from the strip and solder 5 V, GND and DIN wires to the end the arrows point away from. Slide it into its slot in the DMX end, LEDs facing out, wires at the top, so the first LED is **PWR** and the last is **DMX**.
11. Finish the wiring to sheet E-01. A goes to RJ45 pin 1, B to pin 2, GND to pins 7 and 8.
12. Lower the lid, checking its slot goes over the USB-C board. Fit three M3 × 8 countersunk screws. The lid also holds the mount and the board down.

## Status lights

| Light | Green | Amber | Red | Off |
|---|---|---|---|---|
| **PWR** | running | starting or updating | restarting after a fault | no power |
| **NET** | network connected | waiting for an address, or on WiFi | no network cable | |
| **DMX** | flickers as Art-Net arrives | Art-Net stopped, last look held | | no Art-Net since power-up |

All three flash blue when you press Identify on the node's web page. The lights need the status light software, which is written but not yet tried on a board. With older software they stay dark and the node works as before.

## Standard parts

Shared with the Meter Bridge and the LED logo sign, so they can be bought in bulk: M3 × L6 × OD4.5 heat-set inserts, M3 × 8 black countersunk screws, the Adafruit 4090 USB-C board, the 802.3af PoE splitter and SK6812 RGBW 144 per metre strip. The DMX socket stays a keystone jack, not the Meter Bridge's etherCON: a 26 × 31 mm D-size flange would need a bigger case.

## The DMX socket

Wired to the DMX-on-RJ45 standard (ANSI E1.27-2, as listed by ETC): pin 1 data +, pin 2 data −, pins 7 and 8 common. Some makers, Color Kinetics for one, use another order, so check the fixture.

**Never plug the DMX socket into a network switch or a PoE port.** It looks the same as the network socket, so the lid is marked NETWORK and DMX OUT.

## Check on your parts before printing

- **RJ45 height** is drawn as 13.5 mm above the board and the **board thickness** as 1.6 mm, for both boards. Both are typical values, not from a maker's drawing. The lid leaves 0.4 mm over the RJ45.
- **WT32 RJ45 overhang** is drawn as 5.2 mm, scaled from pictures (5.0 to 5.5).
- **Waveshare PoE module**: 18 mm above the board is an estimate; there is 22.4 mm. The board outline, the RJ45 pin row and the USB position are from the maker's drawing; the parts under the board are scaled from its photo.
- **Waveshare 5 V**: the lights take 5 V from VSYS. Measure it with the board on PoE before soldering.
- **Status light strip**: drawn 12 mm wide and 2.1 mm thick. The slot also holds a 10 mm strip.
- **Keystone jack**: the opening follows makers' drawings of standard jacks, not one exact part.
- **RS-485 module**: 44 × 14 to 45 × 15 mm fits. Jumper plugs fit only if its header pins point up.

## Two things found while checking the node

Both affect **logger mode** only, not normal DMX output.

- Logger mode links the module's RO pin to the ESP32. A 5 V MAX485 puts up to 5 V on a 3.3 V pin. Use a 3.3 V MAX3485 module.
- The module has a 120 Ω resistor (R7) across the line. A logger taps a line that is already terminated, so take R7 off.

## Print

Bambu Lab P2S, 0.4 nozzle, Textured PEI, 0.20mm Standard, 4 walls, 40 % gyroid, no supports. Body floor down, lid face down, mount flat. One 3MF per board, set to PLA, which is what the first one is printed in. For PETG, pick it in Bambu Studio and slice again; PETG copes better with a hot place. Figures are on the Build tab, sliced by Bambu Studio.

## Rebuild

Every output file name carries the version (`VERSION` in `build_case.py`), drawings and pictures too. Clear the old version out of `out/` first; it stays in git history.

`build_case.py` (geometry, fit check), `sheets.py` (drawings), `render.py` (pictures, Blender), `make_pack.py` in Dropbox (slicing), then `site-data.py`. Never edit anything in `out/` by hand. The USB-C breakout model in `ref/` is Adafruit's own.

Another board needs one row in `BOARDS` in `build_case.py` and a print of its mount. The body and lid stay the same while the board is 78 mm or shorter, 25.3 mm or narrower, and has its RJ45 on the end.
