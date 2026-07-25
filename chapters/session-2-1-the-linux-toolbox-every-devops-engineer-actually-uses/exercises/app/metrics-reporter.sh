#!/usr/bin/env bash
# metrics-reporter.sh — a tiny "heartbeat" agent used for this exercise.
#
# Simulates a small monitoring agent: appends a timestamped heartbeat line
# to a log file every 5 seconds, forever. Nothing fancy — the point of this
# exercise is the systemd unit that supervises it, not this script.

set -euo pipefail

LOG_DIR="/var/log/metrics-reporter"
LOG_FILE="${LOG_DIR}/metrics.log"

echo "metrics-reporter starting up, PID $$, running as $(whoami)" >> "${LOG_FILE}"

while true; do
  echo "$(date -u +'%Y-%m-%dT%H:%M:%SZ') heartbeat ok" >> "${LOG_FILE}"
  sleep 5
done
