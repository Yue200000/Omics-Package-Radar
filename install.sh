#!/usr/bin/env sh
# macOS/Linux: sh install.sh [bootstrap options]. No sudo without explicit OS package-manager approval.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if command -v python3 >/dev/null 2>&1; then
  exec python3 "$HERE/scripts/bootstrap.py" "$@"
fi
printf '%s\n' 'Python 3.9+ is required. Install Python from your OS package manager or https://www.python.org/downloads/, then rerun install.sh.' >&2
exit 1
