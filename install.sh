#!/usr/bin/env sh
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
find_python() {
  for p in python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3 python; do
    if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(sys.version_info < (3,9))' >/dev/null 2>&1; then
      PY="$p"; return 0
    fi
  done
  return 1
}
install=no
readonly_mode=no
for opt in "$@"; do
  case "$opt" in
    --install-missing) install=yes ;;
    --check-tools|--dry-run|--list-categories) readonly_mode=yes ;;
  esac
done
if ! find_python; then
  echo 'Python 3.9+ not found.'
  if [ "$readonly_mode" = yes ]; then exit 1; fi
  if [ "$install" != yes ] && [ -t 0 ]; then
    printf 'Install Python 3 via system package manager? [y/N] '
    read -r answer
    case "$answer" in y|Y|yes|YES) install=yes;; esac
  fi
  if [ "$install" = yes ]; then
    if [ "$(uname -s)" = Darwin ] && command -v brew >/dev/null 2>&1; then
      brew install python
    elif [ "$(uname -s)" = Linux ]; then
      tool=
      if command -v apt-get >/dev/null 2>&1; then tool=apt-get
      elif command -v dnf >/dev/null 2>&1; then tool=dnf; fi
      if [ -n "$tool" ]; then
        if [ "$(id -u)" = 0 ]; then "$tool" install python3; else sudo "$tool" install python3; fi
      fi
    fi
  fi
  find_python || { echo 'Install Python 3.9+ from https://www.python.org/downloads/ and rerun.' >&2; exit 1; }
fi
exec "$PY" "$HERE/scripts/bootstrap.py" "$@"
