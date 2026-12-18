#!/bin/bash
# Run in Oracle Cloud Shell after oci-launch.sh. Asks for the SWIFT password (hidden), stores it on the VM, starts the relay.
IP=$(cat ~/mem_relay_ip); S="ssh -i $HOME/.ssh/mem_relay -o StrictHostKeyChecking=accept-new ubuntu@$IP"
echo "Waiting for the VM to finish installing..."
until $S test -f SETUP_DONE 2>/dev/null; do sleep 15; echo -n .; done; echo
$S tail -3 setup.log
read -rs -p "Paste the SWIFT connection password, then press Enter: " P </dev/tty; echo
printf '%s' "$P" | $S 'python3 millsdo/relay/set-password.py' && unset P
$S 'sudo systemctl enable --now mem-swim; sleep 20; journalctl -u mem-swim -n 30 --no-pager'
