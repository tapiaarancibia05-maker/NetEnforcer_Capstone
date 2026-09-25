#!/bin/bash
# IPsec IKEv2 en netenforcer-lab para que el MX (detrás de NAT) llegue a
# Containerlab (172.20.20.0/24). La IP elástica ya debe estar asociada.
# La PSK se genera en la EC2 y no se imprime. No guarda secretos en git.

set -eu

APP_ENV="/opt/netenforcer/app/.env"
PSK_FILE="/etc/ipsec.d/netenforcer-meraki.psk"
ORG_ID="1795736"
NET_ID="N_3893924827815219885"

if [ ! -f "${APP_ENV}" ]; then
  echo "Falta ${APP_ENV}" >&2
  exit 1
fi
# shellcheck disable=SC1090
set -a
. "${APP_ENV}"
set +a
if [ -z "${MERAKI_API_KEY:-}" ]; then
  echo "Falta MERAKI_API_KEY" >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq strongswan strongswan-swanctl libcharon-extra-plugins >/dev/null

TOKEN="$(curl -fsS -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 60")"
EIP="$(curl -fsS -H "X-aws-ec2-metadata-token: ${TOKEN}" http://169.254.169.254/latest/meta-data/public-ipv4)"
IFACE="$(ip -4 route show default | awk '{print $5; exit}')"
install -d -m 700 /etc/ipsec.d
if [ ! -s "${PSK_FILE}" ] && [ -s /etc/swanctl/netenforcer-meraki.psk ]; then
  cp /etc/swanctl/netenforcer-meraki.psk "${PSK_FILE}"
  chmod 600 "${PSK_FILE}"
fi
if [ ! -s "${PSK_FILE}" ]; then
  openssl rand -base64 32 > "${PSK_FILE}"
  chmod 600 "${PSK_FILE}"
fi
PSK="$(tr -d '\n' < "${PSK_FILE}")"

cat > /etc/sysctl.d/99-netenforcer-vpn.conf <<'EOF'
net.ipv4.ip_forward=1
net.ipv4.conf.all.rp_filter=2
net.ipv4.conf.default.rp_filter=2
net.ipv4.conf.all.disable_policy=0
net.ipv4.conf.default.disable_policy=0
EOF
sysctl --system >/dev/null

cat > /etc/ipsec.conf <<EOF
config setup
    uniqueids=no

conn meraki-mx
    keyexchange=ikev2
    authby=secret
    left=%defaultroute
    leftid=${EIP}
    leftsubnet=172.20.20.0/24
    right=%any
    rightsubnet=192.168.128.0/24,192.168.10.0/24
    ike=aes256-sha256-modp2048,aes128-sha1-modp1024,3des-sha1-modp1024
    esp=aes256-sha256-modp2048,aes128-sha1,3des-sha1
    ikelifetime=28800s
    lifetime=28800s
    fragmentation=yes
    forceencaps=yes
    if_id_in=42
    if_id_out=42
    auto=add
    dpdaction=clear
    dpddelay=30s
EOF

cat > /etc/ipsec.secrets <<EOF
${EIP} %any : PSK "${PSK}"
EOF
chmod 600 /etc/ipsec.secrets

ip link del ipsec0 2>/dev/null || true
ip link add ipsec0 type xfrm dev "${IFACE}" if_id 42
ip link set ipsec0 up
ip route replace 192.168.128.0/24 dev ipsec0
ip route replace 192.168.10.0/24 dev ipsec0

apply_forward() {
  local src="$1" dst="$2"
  iptables -C DOCKER-USER -s "${src}" -d "${dst}" -j ACCEPT 2>/dev/null \
    || iptables -I DOCKER-USER 1 -s "${src}" -d "${dst}" -j ACCEPT
}
apply_forward 192.168.128.0/24 172.20.20.0/24
apply_forward 192.168.10.0/24 172.20.20.0/24
apply_forward 172.20.20.0/24 192.168.128.0/24
apply_forward 172.20.20.0/24 192.168.10.0/24

cat > /usr/local/sbin/netenforcer-vpn-routes.sh <<EOF
#!/bin/bash
set -eu
ip link show ipsec0 >/dev/null 2>&1 || ip link add ipsec0 type xfrm dev ${IFACE} if_id 42
ip link set ipsec0 up
ip route replace 192.168.128.0/24 dev ipsec0
ip route replace 192.168.10.0/24 dev ipsec0
EOF
chmod 755 /usr/local/sbin/netenforcer-vpn-routes.sh

cat > /etc/systemd/system/netenforcer-vpn-routes.service <<'EOF'
[Unit]
Description=Rutas del tunel Meraki hacia Containerlab
After=network-online.target strongswan-starter.service
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/netenforcer-vpn-routes.sh
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable netenforcer-vpn-routes.service >/dev/null
systemctl enable strongswan-starter.service >/dev/null
systemctl restart strongswan-starter.service
systemctl start netenforcer-vpn-routes.service

export MERAKI_EIP="${EIP}"
export MERAKI_PSK="${PSK}"
export MERAKI_ORG="${ORG_ID}"
export MERAKI_NET="${NET_ID}"
python3 - <<'PY'
import json
import os
import urllib.error
import urllib.request

base = "https://api.meraki.com/api/v1"
key = os.environ["MERAKI_API_KEY"]
org = os.environ["MERAKI_ORG"]
net = os.environ["MERAKI_NET"]
eip = os.environ["MERAKI_EIP"]
psk = os.environ["MERAKI_PSK"]


def call(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(
        base + path,
        data=data,
        method=method,
        headers={
            "X-Cisco-Meraki-API-Key": key,
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode()
            return resp.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode(errors="replace")
        detail = detail.replace(psk, "***")
        raise SystemExit(f"Meraki HTTP {exc.code} {path} {detail[:500]}") from exc


status, peers = call("GET", f"/organizations/{org}/appliance/vpn/thirdPartyVPNPeers")
if isinstance(peers, dict):
    print("peers_keys", sorted(str(key) for key in peers.keys()), flush=True)
    peers = peers.get("peers") or peers.get("items") or []
if not isinstance(peers, list):
    peers = []
peers = [item for item in peers if isinstance(item, dict)]

def slim(item):
    fields = (
        "name",
        "publicIp",
        "privateSubnets",
        "secret",
        "ikeVersion",
        "ipsecPolicies",
        "ipsecPoliciesPreset",
        "localId",
        "remoteId",
    )
    return {key: item[key] for key in fields if item.get(key) not in (None, "")}

peer = {
    "name": "netenforcer-lab",
    "publicIp": eip,
    "privateSubnets": ["172.20.20.0/24"],
    "secret": psk,
    "ikeVersion": "2",
    "ipsecPolicies": {
        "ikeCipherAlgo": ["aes256"],
        "ikeAuthAlgo": ["sha256"],
        "ikePrfAlgo": ["prfsha256"],
        "ikeDiffieHellmanGroup": ["group14"],
        "ikeLifetime": 28800,
        "childCipherAlgo": ["aes256"],
        "childAuthAlgo": ["sha256"],
        "childPfsGroup": ["group14"],
        "childLifetime": 28800,
    },
}
kept = [slim(item) for item in peers if item.get("name") != "netenforcer-lab"]
for item in kept:
    item.pop("secret", None)
try:
    call(
        "PUT",
        f"/organizations/{org}/appliance/vpn/thirdPartyVPNPeers",
        {"peers": kept + [peer]},
    )
    print("peer netenforcer-lab actualizado", flush=True)
except SystemExit as exc:
    print(str(exc), flush=True)
    peer.pop("ipsecPolicies", None)
    peer["ipsecPoliciesPreset"] = "default"
    call(
        "PUT",
        f"/organizations/{org}/appliance/vpn/thirdPartyVPNPeers",
        {"peers": kept + [peer]},
    )
    print("peer netenforcer-lab con politica default", flush=True)

_, vpn = call("GET", f"/networks/{net}/appliance/vpn/siteToSiteVpn")
if not isinstance(vpn, dict):
    vpn = {}
subnets = []
seen = set()
for item in vpn.get("subnets") or []:
    if not isinstance(item, dict):
        continue
    cidr = item.get("localSubnet")
    if cidr in ("192.168.128.0/24", "192.168.10.0/24"):
        item["useVpn"] = True
    if cidr:
        seen.add(cidr)
    subnets.append(item)
for cidr in ("192.168.128.0/24", "192.168.10.0/24"):
    if cidr not in seen:
        subnets.append({"localSubnet": cidr, "useVpn": True})
body = {"mode": "hub", "hubs": vpn.get("hubs") or [], "subnets": subnets}
call("PUT", f"/networks/{net}/appliance/vpn/siteToSiteVpn", body)
print("site-to-site mode hub")
print("eip", eip)
PY

echo "strongswan $(systemctl is-active strongswan-starter)"
ip -br addr show ipsec0 || true
ipsec status || true
