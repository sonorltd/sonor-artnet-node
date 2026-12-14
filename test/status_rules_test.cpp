// c++ -std=c++17 -o /tmp/t test/status_rules_test.cpp && /tmp/t
#include "../sonor-artnet-node/status_rules.h"
#include <cstdio>
static int bad = 0;
static void is(const char* n, const NodeStatus& s, uint32_t now, int p, int e, int d) {
  LightColour c[3]; statusLights(s, now, c); const bool ok = c[0] == p && c[1] == e && c[2] == d;
  if (!ok) { bad++; printf("FAIL %s: got %d %d %d, want %d %d %d\n", n, c[0], c[1], c[2], p, e, d); }
}
int main() {
  NodeStatus s{}; s.wired = true; s.starting = true;
  is("starting, no cable", s, 100, L_AMBER, L_RED, L_OFF);
  s.cable = true; is("cable in, no address yet", s, 2000, L_AMBER, L_AMBER, L_OFF);
  s.address = true; s.starting = false; is("ready", s, 5000, L_GREEN, L_GREEN, L_OFF);
  s.frames = 1; s.frameAt = 9900; is("frame just in, lit part", s, 10080 - 10080 % 240 + 60, L_GREEN, L_GREEN, L_GREEN);
  is("frame just in, dark part", s, 10080, L_GREEN, L_GREEN, L_OFF);
  is("2 s since a frame: steady", s, 11900, L_GREEN, L_GREEN, L_GREEN);
  is("sender stopped", s, 14900, L_GREEN, L_GREEN, L_AMBER);
  s.cable = false; is("cable pulled", s, 20000, L_GREEN, L_RED, L_AMBER);
  s.wifi = true; is("WiFi instead of cable", s, 20000, L_GREEN, L_AMBER, L_AMBER);
  s.updating = true; is("updating", s, 20000, L_AMBER, L_AMBER, L_AMBER); s.updating = false;
  s.identifyUntil = 35000; is("identify", s, 20000, L_BLUE, L_BLUE, L_BLUE); is("identify, dark half", s, 20250, L_OFF, L_OFF, L_OFF);
  is("identify over", s, 35000, L_GREEN, L_AMBER, L_AMBER);
  NodeStatus f{}; f.faultBoot = true; f.wifi = true; is("after a crash, WiFi board", f, 3000, L_RED, L_GREEN, L_OFF); is("crash light ends", f, 10000, L_GREEN, L_GREEN, L_OFF);
  NodeStatus w{}; w.wifi = true; w.frames = 5; w.frameAt = 0xFFFFFF00u; w.identifyUntil = 200;
  is("clock wraps during identify", w, 0xFFFFFFF0u - 0xFFFFFFF0u % 500, L_BLUE, L_BLUE, L_BLUE);
  w.identifyUntil = 0; is("clock wraps, frames recent", w, 1200, L_GREEN, L_GREEN, L_GREEN);
  puts(bad ? "status_rules: FAILED" : "status_rules: all checks passed"); return bad != 0;
}
