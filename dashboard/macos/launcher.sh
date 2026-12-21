#!/bin/bash
# Hardfence.app launcher (copied to Contents/MacOS/Hardfence by build_app.py).
#
# Finds a Python 3.9+ interpreter, starts the dashboard server in the background
# (bound to 127.0.0.1 only) and opens it in the default browser. If the dashboard
# is already running it just reopens the page. The launcher exits immediately so
# macOS lets you double-click the app again later.
set -u

HERE="$(cd "$(dirname "$0")" && pwd)"
APP_SRC="$HERE/../Resources/app"
LOG_DIR="$HOME/Library/Logs/Hardfence"
mkdir -p "$LOG_DIR" 2>/dev/null || true

python_ok() {
  "$1" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1
}

find_python() {
  local cand
  for cand in \
    "${HARDFENCE_PYTHON:-}" \
    /opt/homebrew/bin/python3 \
    /usr/local/bin/python3 \
    /Library/Frameworks/Python.framework/Versions/Current/bin/python3 \
    "$HOME/.pyenv/shims/python3" \
    /opt/local/bin/python3; do
    if [ -n "$cand" ] && [ -x "$cand" ] && python_ok "$cand"; then
      echo "$cand"
      return 0
    fi
  done
  # Apple's /usr/bin/python3 is a stub that pops up an installer unless the
  # Command Line Tools are present, so only try it when they are.
  if /usr/bin/xcode-select -p >/dev/null 2>&1 && [ -x /usr/bin/python3 ] && python_ok /usr/bin/python3; then
    echo /usr/bin/python3
    return 0
  fi
  return 1
}

PY="$(find_python)" || {
  /usr/bin/osascript -e 'display dialog "Hardfence needs Python 3.9 or newer.\n\nInstall it from python.org (macOS installer) or with Homebrew (brew install python), then open Hardfence again." buttons {"OK"} default button "OK" with title "Hardfence" with icon caution' >/dev/null 2>&1
  echo "$(date) no suitable python3 found" >>"$LOG_DIR/launcher.log"
  exit 1
}

echo "$(date) launching with $PY" >>"$LOG_DIR/launcher.log"
exec "$PY" -B -s -E "$APP_SRC/dashboard/__main__.py" --detach --from-app >>"$LOG_DIR/launcher.log" 2>&1
