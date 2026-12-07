// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

#include "../esp32-sensor-client/tachometer_state.h"
#include <cassert>
#include <iostream>

int main() {
    constexpr uint64_t minUs = 3000, maxUs = 30000000;
    unsigned passed = 0;
    auto check = [&](bool ok) { assert(ok); ++passed; };
    TachometerState t(minUs, maxUs);
    check(t.snapshot(10000000).validPulseCount == 0);
    check(t.snapshot(10000000).pulseAgeMs() == 10000);
    t.observeEdge(0); // Zero is a valid timestamp, not a sentinel.
    check(t.snapshot(1000).validPulseCount == 0);
    t.observeEdge(2999);
    check(t.snapshot(2999).validPulseCount == 0);
    t.observeEdge(5999); // Exact minimum, measured from previous edge.
    check(t.snapshot(5999).validPulseCount == 1);
    check(t.snapshot(5999).pulseAgeMs() == 0);
    t.observeEdge(6999); // Noise must not reset age or increment count.
    check(t.snapshot(9999).validPulseCount == 1 && t.snapshot(9999).pulseAgeMs() == 4);
    t.observeEdge(6999 + maxUs); // Exact maximum accepted.
    check(t.snapshot(6999 + maxUs).validPulseCount == 2);
    uint64_t next = 6999 + 2 * maxUs + 1;
    t.observeEdge(next);
    check(t.snapshot(next).validPulseCount == 2 && t.snapshot(next).pulseAgeMs() == 30000);
    t.observeEdge(next + minUs);
    check(t.snapshot(next + minUs).validPulseCount == 3);
    // Long idle crosses the old 32-bit micros wrap boundary repeatedly.
    const uint64_t longIdle = (UINT64_C(1) << 33) + 15000000;
    check(t.snapshot(next + minUs + longIdle).pulseAgeMs() == longIdle / 1000);
    check(t.snapshot(next + minUs + longIdle).validPulseCount == 3);
    uint64_t resumed = next + minUs + longIdle;
    t.observeEdge(resumed);
    check(t.snapshot(resumed).validPulseCount == 3);
    t.observeEdge(resumed + minUs);
    check(t.snapshot(resumed + minUs).validPulseCount == 4);
    check(t.snapshot(resumed + minUs + (UINT64_C(1) << 32) * 1000).pulseAgeMs() == UINT32_MAX);
    TachometerState reboot(minUs, maxUs);
    check(reboot.snapshot(5000).validPulseCount == 0 && reboot.snapshot(5000).pulseAgeMs() == 5);
    TachometerState wrap(minUs, maxUs);
    const uint64_t edge = (UINT64_C(1) << 32) - 1000;
    wrap.observeEdge(edge);
    wrap.observeEdge(edge + minUs);
    check(wrap.snapshot(edge + minUs + 1000).validPulseCount == 1 && wrap.snapshot(edge + minUs + 1000).pulseAgeMs() == 1);
    std::cout << passed << " tachometer checks passed\n";
}
