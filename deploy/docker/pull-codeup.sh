#!/bin/sh
# Align the Codeup clone. Token and clone path come from the .env beside this
# script (Octop/deploy/docker/.env). First run from that directory installs a
# copy to /opt/teacherbuddy/shell and records where .env lives.
# Cron:
#   */5 * * * * /opt/teacherbuddy/shell/pull-codeup.sh
set -eu

dest_dir=/opt/teacherbuddy/shell
dest="$dest_dir/pull-codeup.sh"
here=$(CDPATH= cd -- "$(dirname "$0")" && pwd)/$(basename "$0")
script_dir=$(CDPATH= cd -- "$(dirname "$0")" && pwd)

if [ "$here" != "$dest" ]; then
  mkdir -p "$dest_dir"
  cp "$here" "$dest"
  chmod +x "$dest"
  if [ -f "$script_dir/.env" ]; then
    printf '%s\n' "$script_dir/.env" > "$dest_dir/env.path"
  fi
  echo "installed $dest"
  exec "$dest" "$@"
fi

env_file="${TeacherBuddy_ENV_FILE:-}"
if [ -z "$env_file" ] && [ -f "$script_dir/.env" ]; then
  env_file="$script_dir/.env"
elif [ -z "$env_file" ] && [ -f "$dest_dir/env.path" ]; then
  env_file=$(cat "$dest_dir/env.path")
fi

dotenv() {
  key=$1
  if [ -z "${env_file}" ] || [ ! -f "$env_file" ]; then
    return 0
  fi
  grep -E "^${key}=" "$env_file" | tail -n 1 | cut -d= -f2- | tr -d '\r' | sed 's/[[:space:]]#.*$//; s/^["'\'']//; s/["'\'']$//; s/[[:space:]]*$//'
}

token="${TeacherBuddy_CODEUP_TOKEN:-}"
if [ -z "$token" ]; then
  token=$(dotenv TeacherBuddy_CODEUP_TOKEN)
fi
if [ -z "$token" ]; then
  echo "TeacherBuddy_CODEUP_TOKEN is missing from the environment and .env" >&2
  exit 1
fi

root="${TeacherBuddy_CODEUP:-}"
if [ -z "$root" ]; then
  root=$(dotenv TeacherBuddy_CODEUP)
fi
root="${root:-/opt/teacherbuddy/codeup}"

remote="${TeacherBuddy_CODEUP_REMOTE:-}"
if [ -z "$remote" ]; then
  remote=$(dotenv TeacherBuddy_CODEUP_REMOTE)
fi
remote="${remote:-https://oauth2:${token}@codeup.aliyun.com/68a7cf8ea43bedd3ab436093/TeacherBuddy-Official.git}"

branch="${TeacherBuddy_CODEUP_BRANCH:-}"
if [ -z "$branch" ]; then
  branch=$(dotenv TeacherBuddy_CODEUP_BRANCH)
fi
branch="${branch:-master}"

log_dir="$dest_dir/logs"
mkdir -p "$log_dir"
log_file="$log_dir/$(date +%Y-%m-%d).log"
find "$log_dir" -type f -name '????-??-??.log' -mtime +30 -exec rm -f {} +

say() {
  printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" | tee -a "$log_file"
}

export GIT_TERMINAL_PROMPT=0

if [ ! -d "$root/.git" ]; then
  mkdir -p "$(dirname "$root")"
  git clone --branch "$branch" "$remote" "$root" >>"$log_file" 2>&1
  say "cloned $branch into $root"
  exit 0
fi

git -C "$root" remote set-url origin "$remote"
git -C "$root" fetch origin "$branch" >>"$log_file" 2>&1
local_commit="$(git -C "$root" rev-parse HEAD)"
remote_commit="$(git -C "$root" rev-parse "origin/$branch")"
if [ "$local_commit" = "$remote_commit" ]; then
  say "unchanged $local_commit"
  exit 0
fi

git -C "$root" reset --hard "origin/$branch" >>"$log_file" 2>&1
say "updated $local_commit -> $remote_commit"
