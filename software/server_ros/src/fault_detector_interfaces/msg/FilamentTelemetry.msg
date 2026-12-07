# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

uint64 frame_id
uint64 capture_uptime_ms
string runout_sensor_activated
uint64 filament_pulse_age_ms
string tangle_sensor_activated
# Boot-scoped tachometer measurement; zero is meaningful only when available.
string boot_id
bool filament_pulse_count_available
uint64 filament_pulse_count

# Receiver-scoped generation; transition messages contain no sensor sample.
uint64 session_id
bool session_active
bool session_transition
