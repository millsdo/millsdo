#!/bin/bash
# One-time setup on the Oracle Cloud VM (Ubuntu or Oracle Linux). Run: bash setup.sh
set -e
cd "$(dirname "$0")"
if command -v apt-get >/dev/null; then sudo apt-get update -y && sudo apt-get install -y openjdk-17-jdk-headless curl tar; else sudo dnf install -y java-17-openjdk-devel curl tar; fi
# FAA jumpstart kit: contains the Solace JMS libraries
mkdir -p lib jumpstart
curl -fsSL https://files.swim.faa.gov/jumpstart/jumpstart-latest.tar.gz -o jumpstart.tar.gz
tar -xzf jumpstart.tar.gz -C jumpstart
find jumpstart -name '*.jar' -exec cp {} lib/ \;
ls lib | head -50
CP="lib/*"
# newer kits use the renamed Jakarta messaging package
if ls lib | grep -qi "jakarta.jms\|jakarta-jms\|jakarta.messaging"; then sed -i "s/javax\.jms/jakarta.jms/g" src/Relay.java; fi
mkdir -p build
javac -cp "$CP" -d build src/*.java
[ -f relay.properties ] || cp relay.properties.example relay.properties
chmod 600 relay.properties
sudo tee /etc/systemd/system/mem-swim.service >/dev/null <<UNIT
[Unit]
Description=MEM Approach FAA SWIM relay
After=network-online.target
[Service]
WorkingDirectory=$PWD
ExecStart=/usr/bin/java -Xmx256m -cp "build:lib/*" Relay relay.properties
Restart=always
RestartSec=10
User=$USER
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
echo "Setup done. Put the SWIFT password and site token in relay.properties, then: sudo systemctl enable --now mem-swim && journalctl -u mem-swim -f"
