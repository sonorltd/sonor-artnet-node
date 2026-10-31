# Control4 drivers (built)

| File | Driver |
|---|---|
| `sonor_artnet_node.c4z` | **Sonor Art-Net Node** — one per node / universe: IP, Net / Sub-Net / Universe, fades, patch list |
| `sonor_artnet_colour.c4z` | **Sonor Art-Net Light (Colour)** — one per RGB / RGBW fixture |
| `sonor_artnet_tunable_white.c4z` | **Sonor Art-Net Light (Tunable White)** — one per WW + CW fixture |
| `sonor_artnet_dimmer.c4z` | **Sonor Art-Net Light (Dimmer)** — one per single-channel fixture |
| `legacy/sonor_artnet_dmx.c4z` | superseded 16-fixture driver — existing sites only |

Setup: add the Node, set its IP + universe; add one Light per fixture in its room, set **DMX Address**, then
Connections › bind each light's *Art-Net Node* to the Node's *Lights*. Check the Node's **Patch** property.

These are build outputs. Source + tests: the Sonor workspace driver suite, `C4 - Drivers/` (sonor-shared repo) —
`bash build.sh && bash publish.sh` there refreshes this folder.
