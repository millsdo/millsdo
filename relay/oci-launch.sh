#!/bin/bash
# Run in Oracle Cloud Shell. Creates a small network and an Always Free VM that installs the relay by itself.
# Usage: bash oci-launch.sh SITE_TOKEN
set -e
TOKEN="$1"; [ -n "$TOKEN" ] || { echo "usage: bash oci-launch.sh SITE_TOKEN"; exit 1; }
C="$OCI_TENANCY"
q(){ "$@" --raw-output 2>/dev/null; }
VCN=$(q oci network vcn list -c $C --display-name mem-vcn --query 'data[0].id')
if [ -z "$VCN" ]; then
  echo "Creating network..."
  VCN=$(q oci network vcn create -c $C --cidr-block 10.0.0.0/16 --display-name mem-vcn --dns-label memvcn --wait-for-state AVAILABLE --query data.id)
  IGW=$(q oci network internet-gateway create -c $C --vcn-id $VCN --is-enabled true --display-name mem-igw --wait-for-state AVAILABLE --query data.id)
  RT=$(q oci network vcn get --vcn-id $VCN --query 'data."default-route-table-id"')
  oci network route-table update --rt-id $RT --force --route-rules "[{\"destination\":\"0.0.0.0/0\",\"destinationType\":\"CIDR_BLOCK\",\"networkEntityId\":\"$IGW\"}]" >/dev/null
  oci network subnet create -c $C --vcn-id $VCN --cidr-block 10.0.0.0/24 --display-name mem-subnet --dns-label sub --wait-for-state AVAILABLE >/dev/null
fi
SUB=$(q oci network subnet list -c $C --vcn-id $VCN --query 'data[0].id')
[ -f ~/.ssh/mem_relay ] || ssh-keygen -t rsa -b 4096 -N "" -f ~/.ssh/mem_relay -q
cat > /tmp/mem-ud.sh <<UD
#!/bin/bash
apt-get update -y && apt-get install -y git
sudo -u ubuntu git clone -b mem-approach-site --depth 1 https://github.com/millsdo/millsdo /home/ubuntu/millsdo
cd /home/ubuntu/millsdo/relay && sudo -u ubuntu USER=ubuntu bash setup.sh > /home/ubuntu/setup.log 2>&1
sed -i "s/PASTE_SITE_TOKEN_HERE/$TOKEN/" /home/ubuntu/millsdo/relay/relay.properties
touch /home/ubuntu/SETUP_DONE
UD
ID=""
for SHAPE in VM.Standard.E2.1.Micro VM.Standard.A1.Flex; do
  IMG=$(q oci compute image list -c $C --operating-system "Canonical Ubuntu" --operating-system-version "22.04" --shape $SHAPE --sort-by TIMECREATED --query 'data[0].id')
  EXTRA=""; [ "$SHAPE" = VM.Standard.A1.Flex ] && EXTRA='--shape-config {"ocpus":1,"memoryInGBs":6}'
  for AD in $(oci iam availability-domain list -c $C --query 'data[].name' --raw-output | tr -d '[]", '); do
    echo "Trying $SHAPE in $AD..."
    ID=$(oci compute instance launch -c $C --availability-domain $AD --shape $SHAPE $EXTRA --image-id $IMG --subnet-id $SUB \
      --assign-public-ip true --display-name mem-relay --ssh-authorized-keys-file ~/.ssh/mem_relay.pub \
      --user-data-file /tmp/mem-ud.sh --wait-for-state RUNNING --query data.id --raw-output 2>/tmp/mem-err) && break 2
    ID=""; grep -o '"message": "[^"]*"' /tmp/mem-err | head -1
  done
done
[ -n "$ID" ] || { echo "No free capacity right now. Try again in a while."; exit 1; }
IP=$(q oci compute instance list-vnics --instance-id $ID --query 'data[0]."public-ip"')
echo "$IP" > ~/mem_relay_ip
echo "VM running at $IP. It installs itself over the next ~5 minutes. Next: bash mem-pass.sh"
