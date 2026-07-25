#!/usr/bin/env bash
#
# check_host_readiness.sh -- Session 2.6 exercise scaffold
#
# Audits whether this host is ready to be onboarded into the fleet for
# BOTH a standard web service and a GPU workload. Bash owns the
# OS-level checks (port, packages, directory permissions, systemd);
# Python owns the more structured GPU-readiness check, via
# check_gpu_readiness.py, which this script calls as one more check.
#
# Usage:
#   ./check_host_readiness.sh [options]
#
# Options:
#   --port PORT          Port the web service will bind to (default: 8080)
#   --packages "a b c"   Space-separated list of required packages/binaries
#   --dir PATH           Directory the service will write into (default: /tmp)
#   --min-disk-gb N      Minimum free disk space in GB for model artifacts (default: 20)
#   --simulate-gpu       Pass --simulate through to the Python GPU check
#   --gpu-script PATH    Path to check_gpu_readiness.py (default: alongside this script)
#
# Exit code: 0 if every check passed, 1 if any check failed.

set -u

PORT=8080
PACKAGES="git curl python3"
TARGET_DIR="/tmp"
MIN_DISK_GB=20
SIMULATE_GPU=0
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GPU_SCRIPT="${SCRIPT_DIR}/check_gpu_readiness.py"

while [ $# -gt 0 ]; do
  case "$1" in
    --port) PORT="$2"; shift 2 ;;
    --packages) PACKAGES="$2"; shift 2 ;;
    --dir) TARGET_DIR="$2"; shift 2 ;;
    --min-disk-gb) MIN_DISK_GB="$2"; shift 2 ;;
    --simulate-gpu) SIMULATE_GPU=1; shift ;;
    --gpu-script) GPU_SCRIPT="$2"; shift 2 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

CHECK_NAMES=()
CHECK_RESULTS=()   # "PASS" or "FAIL"
CHECK_MESSAGES=()
CHECK_CATEGORIES=()  # "standard-service" or "gpu-workload"

record() {
  # record <name> <PASS|FAIL> <message> <category>
  CHECK_NAMES+=("$1")
  CHECK_RESULTS+=("$2")
  CHECK_MESSAGES+=("$3")
  CHECK_CATEGORIES+=("${4:-standard-service}")
}

# --- Check 1: target port is free (not already bound by something else) ---
check_port_free() {
  local port="$1"
  local in_use=0

  if command -v ss >/dev/null 2>&1; then
    ss -ltn 2>/dev/null | awk '{print $4}' | grep -Eq "[:.]${port}\$" && in_use=1
  elif command -v netstat >/dev/null 2>&1; then
    netstat -ltn 2>/dev/null | awk '{print $4}' | grep -Eq "[:.]${port}\$" && in_use=1
  else
    # Fallback: try to open a TCP connection to localhost:port. If it
    # succeeds, something is listening there already.
    if (exec 3<>"/dev/tcp/127.0.0.1/${port}") 2>/dev/null; then
      in_use=1
      exec 3>&- 2>/dev/null
      exec 3<&- 2>/dev/null
    fi
  fi

  if [ "$in_use" -eq 1 ]; then
    record "port ${port} is free" "FAIL" "something is already listening on port ${port}"
  else
    record "port ${port} is free" "PASS" "no listener found on port ${port}"
  fi
}

# --- Check 2: required packages/binaries are installed ---
check_packages() {
  local missing=()
  local pkg
  for pkg in $PACKAGES; do
    if command -v "$pkg" >/dev/null 2>&1; then
      continue
    fi
    if command -v dpkg-query >/dev/null 2>&1 && dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -q "install ok installed"; then
      continue
    fi
    if command -v rpm >/dev/null 2>&1 && rpm -q "$pkg" >/dev/null 2>&1; then
      continue
    fi
    missing+=("$pkg")
  done

  if [ "${#missing[@]}" -eq 0 ]; then
    record "required packages installed" "PASS" "all of: ${PACKAGES}"
  else
    record "required packages installed" "FAIL" "missing: ${missing[*]}"
  fi
}

# --- Check 3: target directory exists and is writable ---
check_dir_permissions() {
  if [ ! -d "$TARGET_DIR" ]; then
    record "target directory ready (${TARGET_DIR})" "FAIL" "directory does not exist"
    return
  fi
  if [ -w "$TARGET_DIR" ]; then
    record "target directory ready (${TARGET_DIR})" "PASS" "exists and is writable by $(whoami 2>/dev/null || echo "current user")"
  else
    record "target directory ready (${TARGET_DIR})" "FAIL" "exists but is not writable by $(whoami 2>/dev/null || echo "current user")"
  fi
}

# --- Check 4: a systemd-manageable service concept is present ---
check_systemd_present() {
  if command -v systemctl >/dev/null 2>&1; then
    record "systemd available to manage the service" "PASS" "systemctl found -- a unit file can be installed and enabled"
  else
    record "systemd available to manage the service" "FAIL" "systemctl not found -- this host has no systemd to manage the service as a unit"
  fi
}

# --- Check 5: sufficient free disk space (also independently spot-checked in bash) ---
check_disk_space() {
  local avail_kb
  avail_kb=$(df -Pk "$TARGET_DIR" 2>/dev/null | awk 'NR==2 {print $4}')
  if [ -z "$avail_kb" ]; then
    record "sufficient free disk space (${MIN_DISK_GB} GB)" "FAIL" "could not determine free space for ${TARGET_DIR}"
    return
  fi
  local avail_gb=$((avail_kb / 1024 / 1024))
  if [ "$avail_gb" -ge "$MIN_DISK_GB" ]; then
    record "sufficient free disk space (${MIN_DISK_GB} GB)" "PASS" "${avail_gb} GB free at ${TARGET_DIR}"
  else
    record "sufficient free disk space (${MIN_DISK_GB} GB)" "FAIL" "only ${avail_gb} GB free at ${TARGET_DIR}, need ${MIN_DISK_GB} GB"
  fi
}

# --- Check 6: GPU-workload readiness, delegated to the Python component ---
check_gpu_readiness() {
  if [ ! -f "$GPU_SCRIPT" ]; then
    record "GPU workload readiness" "FAIL" "check_gpu_readiness.py not found at ${GPU_SCRIPT}"
    return
  fi

  local gpu_args=(--min-disk-gb "$MIN_DISK_GB" --path "$TARGET_DIR")
  if [ "$SIMULATE_GPU" -eq 1 ]; then
    gpu_args+=(--simulate)
  fi

  local gpu_output
  gpu_output=$(python3 "$GPU_SCRIPT" "${gpu_args[@]}" 2>&1)
  local gpu_status=$?

  if [ "$gpu_status" -eq 0 ]; then
    record "GPU workload readiness" "PASS" "check_gpu_readiness.py reported all sub-checks passed" "gpu-workload"
  else
    record "GPU workload readiness" "FAIL" "check_gpu_readiness.py reported a failure -- see details below" "gpu-workload"
  fi

  # Keep the Python script's own per-check detail visible to the operator.
  GPU_DETAIL="$gpu_output"
}

check_port_free "$PORT"
check_packages
check_dir_permissions
check_systemd_present
check_disk_space
check_gpu_readiness

# --- Polished, scannable report: grouped by what the check is FOR, not the
#     order it happened to run in, with a clear per-check symbol and a single
#     summary line an on-call engineer can read in three seconds. ---

mark() { [ "$1" = "PASS" ] && echo "PASS" || echo "FAIL"; }

print_group() {
  local category="$1" title="$2"
  echo "-- ${title} --"
  local i
  for i in "${!CHECK_NAMES[@]}"; do
    [ "${CHECK_CATEGORIES[$i]}" = "$category" ] || continue
    printf '  [%s] %-45s %s\n' "$(mark "${CHECK_RESULTS[$i]}")" "${CHECK_NAMES[$i]}" "${CHECK_MESSAGES[$i]}"
  done
}

echo "=== Host Readiness Report ==="
echo ""
print_group "standard-service" "Standard-service readiness"
echo ""
print_group "gpu-workload" "GPU-workload readiness"

if [ -n "${GPU_DETAIL:-}" ]; then
  echo ""
  echo "-- GPU check detail (from check_gpu_readiness.py) --"
  echo "$GPU_DETAIL" | sed 's/^/  /'
fi

fail_count=0
for i in "${!CHECK_NAMES[@]}"; do
  [ "${CHECK_RESULTS[$i]}" = "FAIL" ] && fail_count=$((fail_count + 1))
done
total=${#CHECK_NAMES[@]}
passed=$((total - fail_count))

echo ""
echo "=============================================="
echo "Summary: ${passed}/${total} checks passed"
if [ "$fail_count" -gt 0 ]; then
  echo "Result:  NOT READY -- fix the FAIL items above before onboarding this host."
  exit 1
else
  echo "Result:  READY -- host passes all standard-service and GPU-workload checks."
  exit 0
fi
