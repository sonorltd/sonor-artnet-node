# IDEAS — STUDIO - ArtNet Node

- [ ] Two universes on ESP32 (UART1 + UART2, two MAX485s) — the RAM and pins are there.
- [ ] sACN (E1.31) receive alongside Art-Net on the ESP builds.
- [ ] RDM on the DMX line (needs the RX path + DE toggling; ESP32 only realistically).
- [ ] HTP/LTP merge of two Art-Net sources.
- [ ] ESP32-S3 / C3 variants (different bootloader offset 0x0 in the manifest).
- [x] OTA update from the Pages site for the ESP boards — done v0.3.2 (browser-side fetch → POST /update).
- [ ] Auto-check on the node page once a day and show a badge (currently checks on every page load).
- [x] 3D-printable enclosure: `case/` (v2.4.0, 14 Dec 2026). One case and lid for the WT32-ETH01 and Waveshare P4 with a mount per board and three status lights; DMX out is an RJ45, not an XLR. The retired boards have no mount yet.
- [ ] Control4 driver notes: which Art-Net drivers see the ArtPollReply cleanly.
- [ ] Nano: a second bootloader-detect attempt in the browser flasher (try 57600, then 115200 automatically).
