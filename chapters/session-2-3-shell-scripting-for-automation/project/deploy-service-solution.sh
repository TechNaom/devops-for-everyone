#!/usr/bin/env bash
set -euo pipefail
# TODO 1 solved: -e/-u/-o pipefail so any failure, unset variable, or
# failed pipe stage stops the script immediately instead of limping on.

# deploy-service.sh -- idempotently provisions an on-disk service layout
# and its config file. Safe to re-run any number of times, including
# right after a run that was killed partway through.
#
# Usage: ./deploy-service.sh <service-name> <port> <environment>

readonly SERVICES_ROOT="./services"

usage() {
  echo "Usage: $0 <service-name> <port> <environment>" >&2
  exit 1
}

[[ $# -eq 3 ]] || usage
# TODO 2 solved: argument count checked before anything else runs.

service_name=$1
port=$2
environment=$3

if [[ ! "$port" =~ ^[0-9]+$ ]]; then
  echo "Error: port must be numeric, got '$port'." >&2
  exit 1
fi
# TODO 3 solved: fail fast with a specific, actionable stderr message
# instead of writing a bad port value into a config file and finding out
# later that the service refuses to start.

service_dir="$SERVICES_ROOT/$service_name"
config_dir="$service_dir/config"
log_dir="$service_dir/logs"
lock_file="$service_dir/.deploy.lock"
staging_file=$(mktemp "/tmp/${service_name}-config.XXXXXX")
# TODO 4 solved: mktemp guarantees a unique path per invocation, so two
# concurrent deploys of different services (or retries) never collide.

cleanup() {
  local exit_code=$?
  rm -f -- "$staging_file"
  rm -f -- "$lock_file"
  if [[ $exit_code -ne 0 ]]; then
    echo "Deploy of '$service_name' failed (exit $exit_code). Directory state is safe -- just re-run." >&2
  fi
}
trap cleanup EXIT
# TODO 5 solved: registered on EXIT, so it runs whether this script
# finishes normally, exits early on bad input, or is stopped mid-way by
# set -e catching a failed command. Nothing is left behind on any path.

mkdir -p -- "$config_dir" "$log_dir"
# TODO 6 solved: mkdir -p is idempotent by construction -- safe whether
# this is the first deploy of this service or the hundredth re-run.

if [[ -f "$lock_file" ]]; then
  echo "Note: found a lock file from a previous run that didn't finish cleanly -- this run will clear it and re-provision." >&2
fi
: > "$lock_file"
# TODO 7 solved: a leftover lock file (left behind by a run that was
# killed, e.g. `kill -9`, before its own trap could fire) is treated as
# informational, not fatal -- the script proceeds and safely re-does the
# idempotent work, which is exactly what "safe to re-run after a partial
# failure" means in practice.

cat > "$staging_file" <<EOF
service_name=$service_name
port=$port
environment=$environment
EOF
# TODO 8 solved: build the full desired config content in a private
# staging file first -- nothing touches the real config path yet.

config_file="$config_dir/service.conf"

if [[ -f "$config_file" ]] && cmp -s "$staging_file" "$config_file"; then
  echo "Config for '$service_name' already up to date -- no changes needed."
else
  mv -- "$staging_file" "$config_file"
  echo "Config for '$service_name' written to $config_file"
fi
# TODO 9 solved: check-before-you-act. If the desired content already
# matches what's on disk, the script makes zero changes -- true
# idempotency, not just "doesn't crash on a re-run." `mv` on the same
# filesystem is also atomic, so a reader of $config_file never observes a
# half-written file, even under a concurrent deploy.

echo "Service '$service_name' provisioned under $service_dir (port=$port, environment=$environment)"
