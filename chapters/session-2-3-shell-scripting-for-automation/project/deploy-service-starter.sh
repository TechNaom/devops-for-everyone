#!/usr/bin/env bash
# deploy-service.sh -- Pro-path project skeleton.
#
# Your job: build an idempotent script that provisions an on-disk service
# layout (config/ and logs/ directories) and writes a config file, safe to
# re-run any number of times -- including immediately after a run that was
# killed partway through (simulated by a leftover lock file).
#
# Usage: ./deploy-service.sh <service-name> <port> <environment>
#
# Fill in every TODO below. See project/index.html for the full spec and
# the exact scenarios your script needs to survive.

# TODO 1: set -euo pipefail -- this script should fail fast on any error,
# on any unset variable, and on any failure inside a pipeline.

readonly SERVICES_ROOT="./services"

usage() {
  echo "Usage: $0 <service-name> <port> <environment>" >&2
  exit 1
}

# TODO 2: validate that exactly 3 arguments were passed; call usage()
# and exit non-zero if not.

service_name=$1
port=$2
environment=$3

# TODO 3: validate that $port is actually numeric (hint: [[ "$port" =~
# ^[0-9]+$ ]]). Print a clear error to stderr and exit non-zero if not.

service_dir="$SERVICES_ROOT/$service_name"
config_dir="$service_dir/config"
log_dir="$service_dir/logs"
lock_file="$service_dir/.deploy.lock"

# TODO 4: create a unique temporary staging file for the config content
# using mktemp, so concurrent runs never collide on the same path.
staging_file=

# TODO 5: define a cleanup() function that removes the staging file and
# the lock file, and register it with `trap ... EXIT` so it runs on every
# exit path -- success, an early `exit`, or an error caught by `set -e`.

# TODO 6: idempotently create $config_dir and $log_dir (mkdir -p handles
# this correctly on its own).

# TODO 7: if $lock_file already exists (left behind by a run that was
# killed before it could finish), print a warning to stderr explaining
# that this run will clear it and proceed -- don't treat it as a fatal
# error. Then create/touch the lock file for this run.

# TODO 8: write service_name/port/environment into the staging file.

config_file="$config_dir/service.conf"

# TODO 9: compare the staging file's content against $config_file (hint:
# cmp -s). If they already match, print a "no changes needed" message and
# do NOT touch $config_file. If they differ (or it doesn't exist yet),
# move the staging file into place with `mv` -- this is your idempotent,
# check-before-you-act config write.

echo "Service '$service_name' provisioned under $service_dir (port=$port, environment=$environment)"
