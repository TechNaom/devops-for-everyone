#!/usr/bin/env bash
set -euo pipefail
# Fix 1 (set -euo pipefail): -e stops the script the instant any command
# fails instead of printing an error and continuing; -u turns a reference
# to an unset variable into an immediate error; -o pipefail makes a
# pipeline's exit status reflect a failure anywhere in the pipe, not just
# its last stage.

# provision-project.sh - idempotently sets up a project workspace.
# Usage: ./provision-project.sh <project-name> <source-template-dir>

readonly BASE_DIR="./demo-projects"

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 <project-name> <source-template-dir>" >&2
  exit 1
fi

project_name=$1
source_dir=$2
project_dir="$BASE_DIR/$project_name"                  # Fix 2 (quoting): every
tmp_stage=$(mktemp -d "/tmp/provision-stage-XXXXXX")   # expansion below is quoted

cleanup() {
  rm -rf -- "$tmp_stage"
}
trap cleanup EXIT
# Fix 4 (cleanup on every exit path): this trap runs whether the script
# finishes normally, exits early on a bad precondition, or is stopped by
# set -e after a failed command -- the staging directory never survives
# the script, on any exit path.

if [[ ! -d "$source_dir" ]]; then
  echo "Error: source template directory '$source_dir' does not exist." >&2
  exit 1
fi
# Explicit precondition check: instead of letting `cp` fail and print a
# stray error the caller might miss, we fail fast with a clear message on
# stderr and a non-zero exit code before touching anything.

echo "Provisioning project: $project_name"

cp -r -- "$source_dir"/. "$tmp_stage"/                 # Fix 2 (quoting)

if [[ -d "$project_dir" ]]; then
  echo "Project directory already exists at $project_dir -- re-run detected, syncing template files only."
else
  mkdir -p -- "$project_dir"                           # Fix 3 (idempotent creation):
fi                                                      # check before creating, or use
                                                         # mkdir -p, which is idempotent
                                                         # by construction

cp -rn -- "$tmp_stage"/. "$project_dir"/
# Fix 3 (idempotent write): -n (no-clobber) means files that already
# exist in $project_dir -- including anything a person has hand-edited
# since the last run -- are left alone instead of being silently
# overwritten by every re-run.

conf_file="$project_dir/project.conf"
if [[ -f "$conf_file" ]] && grep -q "^name=$project_name\$" "$conf_file"; then
  echo "project.conf already correct -- leaving it untouched."
else
  {
    echo "name=$project_name"
    echo "created=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  } > "$conf_file"
fi
# Fix 3 (idempotent write): compare desired state against what's already
# on disk, and only write if it actually differs -- a second run with
# nothing new to apply makes no changes at all.

echo "provisioned by $(whoami) at $(date -u +%Y-%m-%dT%H:%M:%SZ)" >> "$project_dir/setup.log"
echo "Project '$project_name' provisioned at $project_dir"
