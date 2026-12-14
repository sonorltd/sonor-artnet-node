#pragma once
// ───────────────────────── Status lights (ESP32 boards with STATUS_PIN) ─────────────────────────
//  Three addressable LEDs on one pin: PWR, NET, DMX. What they show is in status_rules.h. No strip fitted = nothing happens.
#include "status_rules.h"

#if defined(ESP32) && defined(STATUS_PIN)
  #include "esp_system.h"
  static NodeStatus st = {};
  static bool       stOn = false;
  static LightColour stNow[3] = {L_OFF, L_OFF, L_OFF};

  static void statusWrite(const LightColour c[3]) {
    static const uint8_t RGB[5][3] = {{0, 0, 0}, {0, 26, 2}, {34, 13, 0}, {38, 0, 0}, {0, 4, 44}};     // dim on purpose
    static rmt_data_t d[3 * 32];
    size_t n = 0;
    for (uint8_t i = 0; i < 3; i++) {
      const uint8_t b[4] = {RGB[c[i]][1], RGB[c[i]][0], RGB[c[i]][2], 0};                               // G R B (W)
      for (uint8_t k = 0; k < (STATUS_RGBW ? 4 : 3); k++) for (int8_t bit = 7; bit >= 0; bit--) {
        const bool one = b[k] >> bit & 1;
        d[n].level0 = 1; d[n].duration0 = one ? 7 : 3; d[n].level1 = 0; d[n].duration1 = one ? 6 : 9; n++;   // 0.1 us ticks
      }
    }
    rmtWrite(STATUS_PIN, d, n, 5);                                                                      // about 0.12 ms
  }
  static void statusTick(bool force = false) {
    if (!stOn) return;
    static uint32_t shown = 0; const uint32_t now = millis();
  #if HAS_ETH
    st.wired = true; st.cable = ETH.linkUp(); st.address = ETH.localIP() != IPAddress(0, 0, 0, 0);
  #endif
    st.wifi = !apMode && WiFi.status() == WL_CONNECTED; st.restarting = restartAt != 0;
    LightColour c[3]; statusLights(st, now, c);
    if (!force && !memcmp(c, stNow, sizeof c) && now - shown < 1000) return;                            // once a second anyway, in case of a glitch
    memcpy(stNow, c, sizeof c); shown = now; statusWrite(c);
  }
  static void statusBegin() {
    const esp_reset_reason_t r = esp_reset_reason();
    st.starting = true; st.faultBoot = r == ESP_RST_PANIC || r == ESP_RST_INT_WDT || r == ESP_RST_TASK_WDT || r == ESP_RST_WDT || r == ESP_RST_BROWNOUT;
    stOn = rmtInit(STATUS_PIN, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_2, 10000000);
    statusTick(true);
  }
  static void statusReady()          { st.starting = false; statusTick(true); }
  static void statusFrame()          { st.frames++; st.frameAt = millis(); }
  static void statusUpdating(bool u) { st.updating = u; statusTick(true); }
  static void onStatus() {
    static const char* N[] = {"off", "green", "amber", "red", "blue"};
    LightColour c[3]; NodeStatus s = st; s.identifyUntil = 0; statusLights(s, millis(), c);
    if (s.frames && c[2] == L_OFF) c[2] = L_GREEN;                                                      // the page shows the state, not the flicker
    char b[112]; snprintf(b, sizeof b, "{\"pwr\":\"%s\",\"net\":\"%s\",\"dmx\":\"%s\",\"frames\":%lu}", N[c[0]], N[c[1]], N[c[2]], (unsigned long)s.frames);
    web.send(200, "application/json", b);
  }
  static void onIdentify() { st.identifyUntil = millis() + 15000; if (!st.identifyUntil) st.identifyUntil = 1; web.send(200, "text/plain", "OK"); }
  static void statusRoutes() { web.on("/status", HTTP_GET, onStatus); web.on("/identify", HTTP_POST, onIdentify); }
#else
  static inline void statusBegin() {}
  static inline void statusTick(bool = false) {}
  static inline void statusReady() {}
  static inline void statusFrame() {}
  static inline void statusUpdating(bool) {}
  static inline void statusRoutes() {}
#endif
