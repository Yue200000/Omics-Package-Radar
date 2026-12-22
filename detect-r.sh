#!/usr/bin/env sh
# Read local R inventory only; no installation or state changes.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if command -v python3 >/dev/null 2>&1; then
  exec python3 "$HERE/scripts/manage.py" --global r-info
fi
printf '%s\n' 'Python 3.9+ required. Alternatively run R.version.string, R.home(), and .libPaths() in RStudio.' >&2
exit 1
