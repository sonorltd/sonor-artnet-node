# SONOR Art-Net Node — Ethernet / WiFi → DMX512

A single-universe Art-Net node that stands in for an Enttec ODE. It answers ArtPoll discovery, takes ArtDmx on
UDP 6454, drives one DMX line through a MAX485, and hosts its own config page at **http://\<node-ip\>/** for
Net / Sub-Net / Universe, DHCP or static IP (and WiFi credentials on WiFi boards). Settings persist in EEPROM.

**Flash it from the browser, no software:** https://sonorltd.github.io/sonor-artnet-node/ — pick the board,
plug it in by USB, click *Connect & flash* (desktop Chrome / Edge). Wiring schematics, pin tables and setup
notes are on the same page.

## Boards

Three are offered on the site and shipped as prebuilt firmware:

| # | Board | Link | DMX TX | DE/RE | Notes |
|---|---|---|---|---|---|
| 1 | Arduino Nano + **ENC28J60** shield | Ethernet | D1 | D2 (LED D3) | The shield already on site. Flash 94 % full — no OTA, text config page. |
| 5 | **WT32-ETH01** (ESP32 + LAN8720) | Ethernet, WiFi fallback | IO17 | IO4 | The standard wired node, ~£10. OTA from its page. Flash via USB-serial, IO0 → GND at power-up. |
| 10 | **Waveshare ESP32-P4-POE-ETH** | PoE Ethernet, WiFi via C6 | GPIO23 | GPIO22 | The PoE node. On-chip EMAC, `no_fs` partitions (2 MB OTA slots). 3.3 V MAX3485. Same pins as the C-Bus P4 build. |

Retired but still in `config.h` / `esp_node.h` and buildable with `bash build.sh <n>` (hidden on the site; a direct `#<id>` link still shows the card): 2 Nano + W5500, 3 ESP32 DevKit WiFi, 4 ESP32 + W5500, 6 ESP8266 D1 mini, 7 Olimex ESP32-POE, 8 LilyGO T-Internet-POE, 9 ESP32-P4 Function-EV.

All boards: MAX485 VCC → 5 V (MAX3485 → 3V3 on the PoE boards), GND → GND, A → XLR pin 3, B → XLR pin 2, GND → XLR pin 1. DE and RE tied together.

**Shopping list:** the Pages site has a per-board parts list with a PoE / non-PoE toggle and Amazon UK + AliExpress links. Non-PoE Ethernet boards get PoE via a £10 active 802.3af → 5 V USB splitter; the Olimex and LilyGO boards take it natively.

## Config page (on the node)

Browse to the node's IP — `http://2.0.0.10/` with no DHCP, whatever the router handed out otherwise, or
`sonor-node-xxxx.local` on the ESP boards. WiFi boards with no credentials open a hotspot **SONOR-Node-xxxx**
(open) at `http://192.168.4.1/`.

* **Art-Net** — Net 0–127, Sub-Net 0–15, Universe 0–15. Port-Address 0/0/0 is "Universe 1" in most consoles, Universe 0 in QLC+ / MA.
* **Network** — DHCP (with static fallback) or static IP / mask / gateway. WiFi SSID + password on WiFi-capable boards.
* **Status** — link type, IP, MAC, frames received. **Wiring** as an SVG schematic (ESP builds) plus a pin list, and flashing notes.
* Factory reset: Net 127 / Sub-Net 15 / Universe 15 + Save (or re-flash).

On the AVR boards a network change needs a power-cycle; the ESP boards restart themselves.

## Updating in the field (OTA)

ESP boards: node page → **Firmware** → *Check for update* → *Update from SONOR site*. The **browser** fetches
`firmware/<board>/firmware.bin` from the Pages site and POSTs it to the node's `/update` (multipart, standard
`Update` library), so the node needs no internet and no TLS — only the phone/laptop does. `GET /version` returns
`{fw, board, free}`. Offline network: download the .bin from the site first and use *Upload .bin*. The page links
back to the Pages site (deep-linked to the board). ESP32 full-flash images now use the `min_spiffs` partition
scheme (two 1.9 MB OTA slots); nodes flashed before v0.3.2 have 1.28 MB slots, which is still plenty for
current builds. AVR boards can't OTA — the node page links to the site for a USB re-flash.

## Control4 driver

Control4 talks Art-Net to the node straight from the controller — no DMX gateway. Two kinds of driver
(both in `control4/`, also on the site's Control4 tab):

- **Sonor Art-Net Node** (`sonor_artnet_node.c4z`) — one per node / universe. Node IP, Net / Sub-Net /
  Universe, fades, keep-alive, ArtPoll status, and a **Patch** list of every bound light (⚠ on overlaps).
- **Sonor Art-Net Light** — one per fixture, in its room: **Colour** (`sonor_artnet_colour.c4z`, RGB / RGBW,
  colour wheel + white slider), **Tunable White** (`sonor_artnet_tunable_white.c4z`, WW + CW) or **Dimmer**
  (`sonor_artnet_dimmer.c4z`). Set its **DMX Address**, then Connections › bind *Art-Net Node* to the Node's *Lights*.

The driver source lives in the Sonor Control4 driver suite (`C4 - Drivers/` in the workspace — `drivers/artnet-*`);
its `publish.sh` copies the built `.c4z` files here. The old 16-fixture `sonor_artnet_dmx.c4z` is kept in
`control4/legacy/` for sites that already run it.

## Repo layout

```
index.html                  Pages site (Sonor lighting-design theme): board picker, shopping list, browser flashing, SVG schematics, node-page preview tab
web/node-page.html          the on-node web page template → build.sh generates sonor-artnet-node/esp_page.h; also the preview tab
web/schematic.js            SVG wiring schematic renderer, shared by the Pages site and the on-node page
firmware/<board>/           prebuilt binaries + esp-web-tools manifests (output of build.sh)
web/avrgirl-arduino.js      browser-side AVR flasher (Web Serial, STK500v1)
build.sh                    compiles the 3 shipped variants (or any one by number) with arduino-cli into firmware/
sonor-artnet-node/          the Arduino sketch
  sonor-artnet-node.ino       thin entry: picks avr_node.h or esp_node.h
  config.h                    board selection, factory defaults, pin maps
  avr_node.h                  ATmega328P build (EthernetENC or Ethernet + DMXSerial), byte-counted
  esp_node.h                  ESP32 / ESP8266 build (WiFi / ETH, WebServer, mDNS, UART DMX with hardware break)
  src/EthernetENC/            vendored + patched (see CLAUDE.md)
  src/Ethernet/               vendored Arduino Ethernet 2.0.2
  src/DMXSerial/              vendored DMXSerial 1.5.3
```

## Building yourself

Arduino IDE: open `sonor-artnet-node/sonor-artnet-node.ino`, pick the board in Tools, and — for anything but the
defaults (1 on AVR, 3 on ESP32, 6 on ESP8266) — uncomment the matching `#define SONOR_BOARD …` line in
`config.h`. AVR builds need no libraries (bundled). ESP builds need only the `esp32` (3.x) or `esp8266` board
package. Do **not** install EthernetENC from Library Manager alongside this: the bundled copy carries a
one-line patch the stock library needs to link with DMXSerial.

Command line: `bash build.sh` (or `bash build.sh 3` for one board) regenerates `firmware/` for the three shipped boards; `bash build.sh 7` builds a retired one.

## Prebuilt hex / bin without the browser

```bash
# Nano, old bootloader (most clones)     — or -b 115200 for a new-bootloader genuine Nano
avrdude -c arduino -p atmega328p -P /dev/cu.usbserial-XXXX -b 57600 -D -U flash:w:firmware/nano-enc28j60/sonor-artnet-node.hex:i
# ESP32
esptool.py --chip esp32 --port /dev/cu.usbserial-XXXX write_flash 0x1000 bootloader.bin 0x8000 partitions.bin 0xe000 boot_app0.bin 0x10000 firmware.bin
# ESP8266
esptool.py --chip esp8266 --port /dev/cu.usbserial-XXXX write_flash 0x0 firmware/esp8266-wifi/firmware.bin
```

## Behaviour

* Boots, tries DHCP for 5 s (Ethernet) / joins WiFi for 15 s, else falls back to `2.0.0.10 / 255.0.0.0` (wired) or the setup hotspot (WiFi).
* Answers ArtPoll as **"SONOR Node"** with one output port; ArtDmx by broadcast or unicast.
* DMX line runs continuously at ~40 Hz; the last look is held if the source stops.
* Single universe on every board. The ESP32 has the UARTs for two — on the IDEAS list.

## Bundled libraries

EthernetENC 2.0.5 (Juraj Andrassy — patched: stray `serialPrint()` removed, `UIP_CONF_MAX_CONNECTIONS` 4→1,
`UIP_UDP_BACKLOG` 2→4), Arduino Ethernet 2.0.2, DMXSerial 1.5.3 (Matthias Hertel), avrgirl-arduino 5.0.1
(Suz Hinton, browser build), ESP Web Tools (ESPHome, loaded from unpkg at runtime — v10+ knows the ESP32-P4 chip family).
