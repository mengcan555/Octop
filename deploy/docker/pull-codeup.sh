#!/bin/sh
# 把阿里云 Codeup 上的官方目录对齐到本机克隆。TeacherBuddy 进程不跑这个脚本。
set -eu

dest_dir=/opt/teacherbuddy/shell
dest="$dest_dir/pull-codeup.sh"
script_dir=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
here="$script_dir/$(basename "$0")"

# compose 把间隔设成 300，容器就一直循环。没设这个变量时当成 0，只拉一次。
set +u
interval=$TeacherBuddy_CODEUP_INTERVAL
set -u
if [ -z "$interval" ]; then
  interval=0
fi

# 只拉一次、并且当前文件还不在安装位置时，先复制自己，记下旁边 .env 的路径，再执行那份副本。
if [ "$interval" = "0" ] && [ "$here" != "$dest" ]; then
  mkdir -p "$dest_dir"
  cp "$here" "$dest"
  chmod +x "$dest"
  if [ -f "$script_dir/.env" ]; then
    printf '%s\n' "$script_dir/.env" > "$dest_dir/env.path"
  fi
  echo "installed $dest"
  exec "$dest" "$@"
fi

# 先用脚本旁边的 .env。没有时再用安装副本记下的 env.path。
env_file=""
if [ -f "$script_dir/.env" ]; then
  env_file="$script_dir/.env"
elif [ -f "$dest_dir/env.path" ]; then
  env_file=$(cat "$dest_dir/env.path" | tr -d '\r')
fi

dotenv() {
  key=$1
  if [ -z "$env_file" ] || [ ! -f "$env_file" ]; then
    return 0
  fi
  grep -E "^${key}=" "$env_file" | tail -n 1 | cut -d= -f2- | tr -d '\r' | sed 's/[[:space:]]*$//'
}

# 令牌、目录、仓库地址、分支、超时都先读环境变量。空了再从 .env 读。
# 令牌仍然没有就退出。目录默认 /opt/teacherbuddy/codeup，分支默认 master，超时默认 120 秒。
# 仓库地址没写时，用令牌拼成 oauth2 的 HTTPS 地址。
set +u
token=$TeacherBuddy_CODEUP_TOKEN
root=$TeacherBuddy_CODEUP
remote=$TeacherBuddy_CODEUP_REMOTE
branch=$TeacherBuddy_CODEUP_BRANCH
git_timeout=$TeacherBuddy_CODEUP_TIMEOUT
set -u

if [ -z "$token" ]; then
  token=$(dotenv TeacherBuddy_CODEUP_TOKEN)
fi
if [ -z "$token" ]; then
  echo "TeacherBuddy_CODEUP_TOKEN is missing. Put it in the environment or .env." >&2
  exit 1
fi
if [ -z "$root" ]; then
  root=$(dotenv TeacherBuddy_CODEUP)
fi
if [ -z "$root" ]; then
  root=/opt/teacherbuddy/codeup
fi
if [ -z "$remote" ]; then
  remote=$(dotenv TeacherBuddy_CODEUP_REMOTE)
fi
if [ -z "$remote" ]; then
  remote="https://oauth2:${token}@codeup.aliyun.com/68a7cf8ea43bedd3ab436093/TeacherBuddy-Official.git"
fi
if [ -z "$branch" ]; then
  branch=$(dotenv TeacherBuddy_CODEUP_BRANCH)
fi
if [ -z "$branch" ]; then
  branch=master
fi
if [ -z "$git_timeout" ]; then
  git_timeout=$(dotenv TeacherBuddy_CODEUP_TIMEOUT)
fi
if [ -z "$git_timeout" ]; then
  git_timeout=120
fi

# 克隆路径是 /、/opt、/data，或以斜杠结尾时，直接拒绝。
case "$root" in
  ""|/*/) echo "refuse clone path" >&2; exit 1 ;;
  /|/opt|/data) echo "refuse clone path" >&2; exit 1 ;;
esac

# 循环跑时日志在 /tmp，同时打到标准输出。只跑一次时日志按日期放在安装目录，超过 30 天删掉。
if [ "$interval" != "0" ]; then
  log_file=/tmp/pull-codeup.log
else
  log_dir="$dest_dir/logs"
  mkdir -p "$log_dir"
  log_file="$log_dir/$(date +%Y-%m-%d).log"
  find "$log_dir" -type f -name '????-??-??.log' -mtime +30 -exec rm -f {} +
fi

say() {
  printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" | tee -a "$log_file"
}

# 持续慢于 1000 字节/秒，并且慢了这么多秒，Git 自己中断。
export GIT_TERMINAL_PROMPT=0
export GIT_HTTP_LOW_SPEED_LIMIT=1000
export GIT_HTTP_LOW_SPEED_TIME="$git_timeout"

# 外层 timeout 默认 120 秒。超时退出码是 124 或 143。输出里的令牌换成 oauth2:***@。
run_git() {
  tmp=$(mktemp)
  set +e
  if command -v timeout >/dev/null 2>&1; then
    timeout "$git_timeout" "$@" >"$tmp" 2>&1
    code=$?
  else
    "$@" >"$tmp" 2>&1
    code=$?
  fi
  set -e
  sed 's/oauth2:[^@]*@/oauth2:***@/g' "$tmp" | tee -a "$log_file"
  rm -f "$tmp"
  if [ "$code" -eq 124 ] || [ "$code" -eq 143 ]; then
    say "git timed out after ${git_timeout}s"
    return 1
  fi
  if [ "$code" -ne 0 ]; then
    say "git failed"
    return 1
  fi
}

# 导入、发布写这把锁。超过 600 秒当成残留锁删掉。
# 锁还在就每 2 秒看一次，最多 120 秒。到点仍在就跳过这一轮，不 fetch，也不切换分支。
wait_codeup_lock() {
  lock="$root/.git/teacherbuddy-codeup.lock"
  if [ ! -f "$lock" ]; then
    return 0
  fi
  now=$(date +%s)
  mtime=$(stat -c %Y "$lock" 2>/dev/null || echo "$now")
  if [ $((now - mtime)) -ge 600 ]; then
    rm -f "$lock"
    say "removed stale codeup lock"
    return 0
  fi
  waited=0
  while [ -f "$lock" ]; do
    if [ "$waited" -ge 120 ]; then
      say "codeup lock held, skip this pull"
      return 1
    fi
    sleep 2
    waited=$((waited + 2))
  done
  return 0
}

# 还没有 .git 就 clone，失败或超时删掉半截目录。
# 已经是仓库就先改远端地址再 fetch。然后切到本环境的分支，并把这一支对齐到 origin。
# 不在当前碰巧检出的分支上 reset。fetch 或切换失败时，本地目录保持原样。
sync_once() {
  if [ ! -d "$root/.git" ]; then
    mkdir -p "$(dirname "$root")"
    if ! run_git git clone --branch "$branch" "$remote" "$root"; then
      rm -rf "$root"
      say "clone failed, removed incomplete directory"
      return 1
    fi
    say "cloned $branch into $root"
    return 0
  fi
  if ! wait_codeup_lock; then
    return 1
  fi
  git -C "$root" remote set-url origin "$remote"
  if ! run_git git -C "$root" fetch origin "$branch"; then
    say "fetch failed, local checkout unchanged"
    return 1
  fi
  local_commit="$(git -C "$root" rev-parse HEAD)"
  remote_commit="$(git -C "$root" rev-parse "origin/$branch")"
  current_branch="$(git -C "$root" rev-parse --abbrev-ref HEAD)"
  if [ "$local_commit" = "$remote_commit" ] && [ "$current_branch" = "$branch" ]; then
    say "unchanged $local_commit"
    return 0
  fi
  if ! git -C "$root" checkout -B "$branch" "origin/$branch"; then
    say "checkout failed, local checkout unchanged"
    return 1
  fi
  say "aligned $current_branch $local_commit -> $branch $remote_commit"
}

# 间隔大于 0：成功后睡满间隔再拉。失败后 30 秒重试，不等下一个间隔。
# 间隔为 0：只同步一次就结束。
set +u
retry_seconds=$TeacherBuddy_CODEUP_RETRY_SECONDS
set -u
if [ -z "$retry_seconds" ]; then
  retry_seconds=30
fi
if [ "$interval" != "0" ]; then
  say "codeup sync every ${interval}s, retry ${retry_seconds}s, timeout ${git_timeout}s"
  while true; do
    if sync_once; then
      sleep "$interval"
    else
      say "sync failed, retry in ${retry_seconds}s"
      sleep "$retry_seconds"
    fi
  done
fi

sync_once
