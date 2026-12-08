#!/bin/sh
# Rebuild the site and make sure the local preview is running at http://localhost:8000
cd "$(dirname "$0")" || exit 1
python3 build.py || exit 1
if ! curl -s -o /dev/null http://localhost:8000/ 2>/dev/null; then
  (cd site && nohup python3 -m http.server 8000 >/dev/null 2>&1 &)
  sleep 1
fi
echo "Preview: http://localhost:8000  (hard-refresh: Cmd+Shift+R)"
