#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
fail() { printf '%s\n' "PaperClaw: $*" >&2; exit 1; }
case "$#" in
  0) ;;
  *) if [[ "$1" == "--help" && "$#" == 1 ]]; then
       echo 'Usage: paperclaw.cmd (Windows) or bash ./paperclaw.sh (Linux)'; exit 0
     fi
     fail "Unexpected argument: $1" ;;
esac

echo '[1/6] Checking Docker and published ports'
[[ "$(docker info --format '{{.OSType}}')" == linux ]] || fail 'Start Docker with Linux containers, then retry.'
envfile=.env.example
[[ ! -f .env ]] || envfile=.env
compose=(docker compose --env-file "$envfile" -f docker-compose.yml)
"${compose[@]}" -f tests/gate-ports.yml config --quiet 2>/dev/null || fail 'Check Docker Compose and the local configuration.'
case "$(uname -s)" in
  MINGW*|MSYS*) platform=windows; root="$(pwd -W)" ;;
  Linux) platform=linux; root="$PWD" ;;
  *) fail 'Supported platforms: Windows Git Bash and Linux Bash.' ;;
esac
normalize_path() {
  local path
  path="$(printf '%s' "$1" | tr '\\' '/' )"
  if [[ "$platform" == windows ]]; then path="${path,,}"; fi
  printf '%s' "$path"
}
# Fail before tool downloads even if the port belongs to a different checkout
# whose directory happens to give it the same Compose project name.
check_port() {
  local port="$1" service="$2" id owner mapped
  [[ "$port" =~ ^[1-9][0-9]{0,4}$ && "$port" -le 65535 ]] || fail "Invalid port: $port"
  id="$("${compose[@]}" ps -q "$service")"
  if [[ -n "$id" ]]; then
    owner="$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' "$id")"
    mapped="$(docker port "$id" "$3/tcp" || true)"
    if [[ "$(normalize_path "$owner")" == "$(normalize_path "$root")" && "$mapped" == *":$port" ]]; then
      return
    fi
  fi
  local published
  published="$(docker ps --format '{{.Ports}}')"
  if [[ "$published" == *":$port->"* ]] || ( : >/dev/tcp/127.0.0.1/"$port" ) 2>/dev/null; then
    fail "Port $port is in use outside this checkout. Choose a free deployment port and retry."
  fi
}
[[ "${PAPERCLAW_HTTP_PORT:-8000}" != "${PAPERCLAW_COMPANION_PORT:-8001}" ]] || fail 'The two deployment ports must be different.'
check_port "${PAPERCLAW_HTTP_PORT:-8000}" api 8000
check_port "${PAPERCLAW_COMPANION_PORT:-8001}" companion 8001

echo '[2/6] Preparing the project toolchain'
case "$(uname -m)" in
  x86_64|amd64) arch=x86_64 ;;
  aarch64|arm64) arch=aarch64 ;;
  *) fail 'Unsupported CPU architecture.' ;;
esac
source tools/startup-python.lock
suffix=unknown-linux-gnu
python_rel=python/bin/python3
if [[ "$platform" == windows ]]; then suffix=pc-windows-msvc; python_rel=python/python.exe; fi
digest_name="${platform}_${arch}"
digest="${!digest_name}"
cache="tmp/startup/${platform}-${arch}"
runtime="$cache/cpython-$digest"
mkdir -p "$cache"
if [[ ! -f "$runtime/$python_rel" ]]; then
  stage="$(mktemp -d "$cache/python-install.XXXXXXXX")"
  trap 'rm -rf -- "$stage"' EXIT
  url="https://github.com/astral-sh/python-build-standalone/releases/download/$release/cpython-$version%2B$release-$arch-$suffix-install_only_stripped.tar.gz"
  if command -v curl >/dev/null && command -v sha256sum >/dev/null && command -v tar >/dev/null; then
    curl --fail --silent --show-error --location --retry 3 --connect-timeout 20 --max-time 600 "$url" -o "$stage/archive"
    printf '%s  %s\n' "$digest" "$stage/archive" | sha256sum -c -
    tar -xzf "$stage/archive" -C "$stage"
    rm -- "$stage/archive"
  else
    MSYS_NO_PATHCONV=1 docker run --rm --user "$(id -u):$(id -g)" --mount "type=bind,source=$root/$stage,target=/out" alpine:3.22 sh -ec \
      'cd /out; wget -O archive "$1"; echo "$2  archive" | sha256sum -c -; tar -xzf archive; rm archive' sh "$url" "$digest"
  fi
  [[ -f "$stage/$python_rel" ]] || fail 'Python archive incomplete.'
  mv -T -- "$stage" "$runtime" || [[ -f "$runtime/$python_rel" ]]
fi
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1
unset PYTHONHOME PYTHONPATH VIRTUAL_ENV
exec "$runtime/$python_rel" -s -X utf8 tools/verified_start.py "$cache"
