#!/bin/bash
# Update the relay on the VM to the latest code and restart it. From Oracle Cloud Shell:
#   ssh -i ~/.ssh/mem_relay ubuntu@$(cat ~/mem_relay_ip) 'bash millsdo/relay/update.sh'
set -e
cd ~/millsdo
git checkout -q -- relay/src            # setup.sh may have edited Relay.java for the jakarta package
git pull -q --depth 1 origin mem-approach-site || { git fetch -q --depth 1 origin mem-approach-site && git reset -q --hard FETCH_HEAD; }
cd relay
P=relay.properties
grep -q '^jms2.vpn=' $P || printf '\n# SFDPS flight plans from Memphis Center\njms2.vpn=FDPS\njms2.queue=millsdo.gmail.com.FDPS.e8234c90-a861-4847-b0bd-0f1c7c926a9b.OUT\ndump2=20\n' >> $P
if ls lib | grep -qi "jakarta.jms\|jakarta-jms\|jakarta.messaging"; then sed -i "s/javax\.jms/jakarta.jms/g" src/Relay.java; fi
rm -rf build && mkdir -p build && javac -cp "lib/*" -d build src/*.java
sudo systemctl restart mem-swim
echo "Restarted. Waiting 75 seconds for the first status line..."
sleep 75
journalctl -u mem-swim -n 12 --no-pager
free -m | head -2
