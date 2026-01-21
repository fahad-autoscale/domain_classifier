#!/usr/bin/env bash
#
# Remove nodriver/Chromium temp files, free page-cache, kill stray chrome.
#
rm -rf /tmp/uc_*                           # nodriver temp dirs
echo 3 > /proc/sys/vm/drop_caches          # free page-cache (safe)
pkill -9 chrome || true                    # kill any orphaned chrome