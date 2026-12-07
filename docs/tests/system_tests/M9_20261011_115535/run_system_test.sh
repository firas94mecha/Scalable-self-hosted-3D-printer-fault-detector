#!/bin/bash
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only


set -e

# Historical M9 experiment recording script.
# Use a new output directory outside the repository.

TEST_DIR="${1:?Usage: run_system_test.sh OUTPUT_DIRECTORY}"

ROS_WS="${ROS_WS:?Set ROS_WS}"
WIFI_IFACE="${WIFI_IFACE:?Set WIFI_IFACE}"
ESP_IP="${ESP_IP:?Set ESP_IP}"
SERVER_IP="${SERVER_IP:?Set SERVER_IP}"

SERIAL_DEV="${SERIAL_DEV:-/dev/ttyUSB0}"
BAUDRATE="${BAUDRATE:-115200}"
SERVER_PORT="${SERVER_PORT:-8080}"

echo "=========================================="
echo "  3D FAULT DETECTOR - SYSTEM TEST"
echo "=========================================="
echo
echo "Test directory:"
echo "$TEST_DIR"
echo

# Refuse to reuse an existing recording directory.
if ! mkdir -- "$TEST_DIR"; then
    echo "ERROR: Cannot create a new recording directory." >&2
    exit 1
fi

TEST_DIR="$(cd -- "$TEST_DIR" && pwd -P)"

# --------------------------------------------------
# Check serial device
# --------------------------------------------------

if [ ! -e "$SERIAL_DEV" ]; then
    echo "ERROR: $SERIAL_DEV does not exist."
    exit 1
fi

SERIAL_USERS=$(sudo lsof "$SERIAL_DEV" 2>/dev/null || true)

if [ -n "$SERIAL_USERS" ]; then
    echo
    echo "ERROR: $SERIAL_DEV is already in use:"
    echo
    echo "$SERIAL_USERS"
    echo
    echo "Close the program using the serial port and run this script again."
    exit 1
fi

# --------------------------------------------------
# Save system information
# --------------------------------------------------

echo "[1/8] Saving system information..."

uname -a > "$TEST_DIR/uname.txt"
ip addr > "$TEST_DIR/ip_addr.txt"
ip route > "$TEST_DIR/ip_route.txt"
iw dev > "$TEST_DIR/iw_dev.txt"

if iw dev "$WIFI_IFACE" link > "$TEST_DIR/wifi_link.txt" 2>&1; then
    :
fi

# --------------------------------------------------
# Source ROS workspace
# --------------------------------------------------

echo "[2/8] Sourcing ROS workspace..."

source "$ROS_WS/setup.sh"

if [ $? -ne 0 ]; then
    echo "ERROR: Failed to source ROS workspace."
    exit 1
fi

# --------------------------------------------------
# Save ROS information
# --------------------------------------------------

echo "[3/8] Saving ROS graph information..."

ros2 node list > "$TEST_DIR/nodes.txt"
ros2 topic list > "$TEST_DIR/topics.txt"
ros2 topic list -t > "$TEST_DIR/topics_with_types.txt"
ros2 doctor --report > "$TEST_DIR/ros2_doctor.txt" 2>&1

# --------------------------------------------------
# Start rosbag
# --------------------------------------------------

echo "[4/8] Starting rosbag..."

if [ -d "$TEST_DIR/rosbag" ]; then
    echo "ERROR: $TEST_DIR/rosbag already exists."
    echo "Delete/rename it before running a new test."
    exit 1
fi

ros2 bag record -a -o "$TEST_DIR/rosbag" \
    > "$TEST_DIR/rosbag_output.log" 2>&1 &

ROSBAG_PID=$!

echo "rosbag PID: $ROSBAG_PID"

sleep 3

if ! kill -0 "$ROSBAG_PID" 2>/dev/null; then
    echo "ERROR: rosbag failed to start."
    cat "$TEST_DIR/rosbag_output.log"
    exit 1
fi

# --------------------------------------------------
# Start tcpdump
# --------------------------------------------------

echo "[5/8] Starting tcpdump..."

sudo tcpdump \
    -i "$WIFI_IFACE" \
    -nn \
    -tttt \
    host "$ESP_IP" and host "$SERVER_IP" and port "$SERVER_PORT" \
    > "$TEST_DIR/tcpdump.log" 2>&1 &

TCPDUMP_PID=$!

echo "tcpdump PID: $TCPDUMP_PID"

sleep 2

# --------------------------------------------------
# Start ESP32 serial capture
# --------------------------------------------------

echo "[6/8] Starting ESP32 serial capture..."

stty -F "$SERIAL_DEV" "$BAUDRATE" raw -echo

cat "$SERIAL_DEV" > "$TEST_DIR/esp32_serial.log" &
SERIAL_PID=$!

echo "serial capture PID: $SERIAL_PID"

echo
echo "=========================================="
echo " EVERYTHING IS RECORDING"
echo "=========================================="
echo
echo "ESP32 serial:"
echo "  $TEST_DIR/esp32_serial.log"
echo
echo "TCP:"
echo "  $TEST_DIR/tcpdump.log"
echo
echo "ROS bag:"
echo "  $TEST_DIR/rosbag/"
echo
echo "System information:"
echo "  $TEST_DIR/"
echo
echo "------------------------------------------"
echo "NOW RESET/START THE ESP32"
echo "------------------------------------------"
echo
echo "Run the physical system test."
echo
echo "When the test is finished, press ENTER here."
echo

read -r

# --------------------------------------------------
# Stop serial capture
# --------------------------------------------------

echo
echo "[7/8] Stopping recordings..."

if kill -0 "$SERIAL_PID" 2>/dev/null; then
    kill "$SERIAL_PID" 2>/dev/null || true
fi

# Stop tcpdump

if kill -0 "$TCPDUMP_PID" 2>/dev/null; then
    sudo kill "$TCPDUMP_PID" 2>/dev/null || true
fi

# Stop rosbag

if kill -0 "$ROSBAG_PID" 2>/dev/null; then
    kill -INT "$ROSBAG_PID" 2>/dev/null || true
fi

echo "Waiting for rosbag to finalize..."

wait "$ROSBAG_PID" 2>/dev/null || true

# --------------------------------------------------
# Save rosbag information
# --------------------------------------------------

echo "[8/8] Finalizing test data..."

if [ -d "$TEST_DIR/rosbag" ]; then
    ros2 bag info "$TEST_DIR/rosbag" \
        > "$TEST_DIR/rosbag_info.txt" 2>&1
fi

echo
echo "=========================================="
echo " TEST COMPLETE"
echo "=========================================="
echo
echo "Results:"
echo
find "$TEST_DIR" -maxdepth 2 -type f | sort
echo
echo "ROS bag:"
du -sh "$TEST_DIR/rosbag" 2>/dev/null || true
echo
echo "Test data saved in:"
echo "$TEST_DIR"
echo

