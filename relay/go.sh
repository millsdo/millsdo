#!/bin/bash
# One command for Oracle Cloud Shell (works from a phone):
#   bash <(curl -fsSL https://raw.githubusercontent.com/millsdo/millsdo/mem-approach-site/relay/go.sh) SITE_TOKEN
# Creates the free server (retrying while Oracle is out of space), waits for it to install the relay,
# asks for the SWIFT password (hidden), and starts the relay.
TOKEN="$1"; [ -n "$TOKEN" ] || { echo "usage: bash <(curl ...go.sh) SITE_TOKEN"; exit 1; }
B=https://raw.githubusercontent.com/millsdo/millsdo/mem-approach-site/relay
cd ~ && curl -fsSLO $B/oci-launch.sh && curl -fsSLO $B/mem-pass.sh || exit 1
if [ ! -s ~/mem_relay_ip ]; then
  for i in $(seq 1 60); do
    echo "== try $i  $(date +%H:%M)"
    bash oci-launch.sh "$TOKEN" 2>&1 | grep -E "running|capacity|limit|Creating" | tail -2
    [ -s ~/mem_relay_ip ] && break
    sleep 30
  done
fi
[ -s ~/mem_relay_ip ] || { echo "Still no free server space. Run the same command again later."; exit 1; }
bash mem-pass.sh
