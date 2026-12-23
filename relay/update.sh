#!/bin/bash
# Update the relay on the VM to the latest code and restart it. From Oracle Cloud Shell:
#   ssh -i ~/.ssh/mem_relay ubuntu@$(cat ~/mem_relay_ip) 'bash millsdo/relay/update.sh'
# To add the SFDPS flight-plan feed the first time, pass its queue name:
#   ... 'SFDPS_QUEUE=<your FDPS queue name> bash millsdo/relay/update.sh'
set -euo pipefail
cd ~/millsdo

# This copy on the VM only ever runs the published code. Refuse to update over local edits to tracked files
# (anything other than relay/src, which setup.sh adjusts for the jakarta package and we re-apply below).
git checkout -q -- relay/src
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "Local changes in ~/millsdo would be overwritten; stopping. See: git status" >&2; exit 1
fi
git fetch -q --depth 1 origin mem-approach-site
git reset -q --hard FETCH_HEAD        # depth-1 history can't fast-forward, so move to the fetched commit (no local work to lose: checked above)

cd relay
P="relay.properties"
if [ ! -f "$P" ]; then
  echo "$P is missing: copy relay.properties.example to $P and fill it in first (setup.sh does this)." >&2; exit 1
fi
if ! grep -q '^jms2.queue=' "$P"; then
  if [ -n "${SFDPS_QUEUE:-}" ]; then
    printf '\n# SFDPS flight plans from Memphis Center\njms2.vpn=FDPS\njms2.queue=%s\n' "$SFDPS_QUEUE" >> "$P"
    echo "Added the SFDPS feed ($SFDPS_QUEUE)."
  else
    echo "Note: no SFDPS feed configured (set SFDPS_QUEUE to add one)."
  fi
fi

if ls lib | grep -qi "jakarta.jms\|jakarta-jms\|jakarta.messaging"; then sed -i "s/javax\.jms/jakarta.jms/g" src/Relay.java; fi

# build into a new folder and only swap it in once it compiles, so a failed build never leaves the relay without one
rm -rf build.new && mkdir -p build.new
if ! javac -cp "lib/*" -d build.new src/*.java; then
  rm -rf build.new; echo "Build failed; the running relay was left as it was." >&2; exit 1
fi
rm -rf build.old; [ -d build ] && mv build build.old; mv build.new build; rm -rf build.old

sudo systemctl restart mem-swim
echo "Restarted. Waiting 75 seconds for the first status line..."
sleep 75
journalctl -u mem-swim -n 12 --no-pager
free -m | head -2
