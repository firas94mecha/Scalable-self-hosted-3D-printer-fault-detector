// SPDX-FileCopyrightText: 2026 Firas Houssein
// SPDX-License-Identifier: AGPL-3.0-only

#pragma once
#include <stdint.h>

// Pure measurement logic. The caller must serialize observeEdge and snapshot
// (including reading the monotonic clock) across ISR and task contexts.
class TachometerState {
public:
    struct Snapshot {
        uint64_t validPulseCount;
        uint64_t pulseAgeUs;

        uint32_t pulseAgeMs() const {
            const uint64_t ms = pulseAgeUs / 1000;
            return ms > UINT32_MAX ? UINT32_MAX : static_cast<uint32_t>(ms);
        }
    };

    TachometerState(uint64_t minPeriodUs, uint64_t maxPeriodUs)
        : minPeriodUs_(minPeriodUs), maxPeriodUs_(maxPeriodUs) {}

    void observeEdge(uint64_t nowUs) {
        if (!hasEdge_) {
            hasEdge_ = true;
            lastEdgeUs_ = nowUs;
            return;
        }
        const uint64_t period = nowUs - lastEdgeUs_;
        // Preserve the existing adjacent-edge filtering policy.
        lastEdgeUs_ = nowUs;
        if (period < minPeriodUs_ || period > maxPeriodUs_) return;
        lastValidPulseUs_ = nowUs;
        if (validPulseCount_ != UINT64_MAX) ++validPulseCount_;
    }

    Snapshot snapshot(uint64_t nowUs) const {
        // Count zero distinguishes no accepted pulse. Preserve legacy age
        // semantics (time since boot until the first accepted pulse).
        return {validPulseCount_, nowUs - lastValidPulseUs_};
    }

private:
    const uint64_t minPeriodUs_, maxPeriodUs_;
    bool hasEdge_ = false;
    uint64_t lastEdgeUs_ = 0;
    uint64_t lastValidPulseUs_ = 0;
    uint64_t validPulseCount_ = 0;
};
