#!/bin/bash
# renders every film listed in queue.txt whose master doesn't exist yet
cd "$(dirname "$0")"
while true; do
  next=""
  while read -r f slug; do
    [ -z "$f" ] && continue
    if [ ! -f "../films/$slug.mp4" ] && [ ! -f "../logs/$slug.running" ]; then next="$f $slug"; break; fi
  done < queue.txt
  [ -z "$next" ] && { sleep 20; continue; }
  set -- $next
  touch "../logs/$2.running"
  python3 make.py "$1" final > "../logs/$2.log" 2>&1
  rm -f "../logs/$2.running"
done
