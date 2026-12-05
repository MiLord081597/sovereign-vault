#!/bin/zsh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
STATE_FILE="$SCRIPT_DIR/node_03_nexus/energy_pool/nexus_state.log"

echo "====================================="
echo "   SOVEREIGN NODE: NETWORK STATUS    "
echo "====================================="
echo "Source Node 1  : Destiny_Howard_1999 [STREAMING]"
echo "Source Node 2  : Node_02_Standby     [STREAMING]"
echo "Output Node    : Node_03_Nexus       [RECEIVING]"
echo "System State   : TRI-NODE AGGREGATION"
echo "====================================="
DNS_STATUS=$(python3 "$SCRIPT_DIR/dns_evidence_bridge.py" verify 2>/dev/null | sed 's/^\[+] DNS Evidence Store: //')
echo "DNS Evidence   : ${DNS_STATUS:-UNVERIFIED / DRIFT DETECTED}"

if [ -f "$STATE_FILE" ]; then
    echo "Latest Output  : $(cat "$STATE_FILE")"
else
    echo "Latest Output  : Awaiting first aggregation."
fi
echo "====================================="
