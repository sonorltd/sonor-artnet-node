#pragma once
// ───────────────────────── Status light rules ─────────────────────────
//  Plain C++, no hardware: what the three lights show. Tested on the computer by test/status_rules_test.cpp.
#include <stdint.h>

enum LightColour : uint8_t { L_OFF, L_GREEN, L_AMBER, L_RED, L_BLUE };

struct NodeStatus {
  bool     starting, updating, restarting;   // not serving yet / taking a firmware / about to restart
  bool     faultBoot;                        // the last restart was a crash, watchdog or brown-out
  bool     wired, cable, address, wifi;      // has an RJ45 / cable in / has an address on it / on WiFi as a client
  uint32_t frames, frameAt;                  // Art-Net frames for this universe, and when the last one came
  uint32_t identifyUntil;                    // 0 = not identifying
};

static const uint32_t DMX_LOST_MS  = 5000;    // slow senders repeat a still look only every 2 to 4 s
static const uint32_t FAULT_SHOW_MS = 10000;

inline bool timeBefore(uint32_t a, uint32_t b) { return (int32_t)(a - b) < 0; }   // safe when millis() wraps

inline void statusLights(const NodeStatus& s, uint32_t now, LightColour out[3]) {   // out: PWR, NET, DMX
  if (s.identifyUntil && timeBefore(now, s.identifyUntil)) {
    out[0] = out[1] = out[2] = (now / 250) % 2 ? L_OFF : L_BLUE; return;
  }
  out[0] = (s.faultBoot && now < FAULT_SHOW_MS) ? L_RED : (s.starting || s.updating || s.restarting) ? L_AMBER : L_GREEN;
  out[1] = (s.wired && s.cable && s.address) ? L_GREEN : s.wifi ? (s.wired ? L_AMBER : L_GREEN) : (s.wired && s.cable) ? L_AMBER : L_RED;
  if (!s.frames) out[2] = L_OFF;
  else if (now - s.frameAt >= DMX_LOST_MS) out[2] = L_AMBER;
  else out[2] = (now - s.frameAt < 1000 && (now / 60) % 4 == 0) ? L_OFF : L_GREEN;
}
