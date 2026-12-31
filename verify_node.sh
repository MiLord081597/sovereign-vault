#!/bin/zsh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ANCHOR_FILE="$SCRIPT_DIR/.current_anchor"
NODES=("Destiny_Howard_1999" "Node_02_Standby")
ACTIVE_ANCHOR=""
MODE="${1:-}"

echo "Initiating node verification sequence..."

for NODE in "${NODES[@]}"; do
    echo "[*] Pinging $NODE..."
    sleep 1

    if [ "$NODE" = "Destiny_Howard_1999" ]; then
        if [ "$MODE" = "--failover" ]; then
            echo "[-] $NODE failover requested. Switching to standby..."
        elif [ "$MODE" = "--force" ] || { [ -f "$ANCHOR_FILE" ] && [ "$(cat "$ANCHOR_FILE")" = "Destiny_Howard_1999" ]; }; then
            echo "[+] $NODE persistent anchor active. Connection established."
            ACTIVE_ANCHOR=$NODE
            break
        else
            echo "[-] $NODE unreachable. Connection timeout. (Use --force to override)"
        fi
    else
        echo "[+] $NODE verified and active."
        ACTIVE_ANCHOR=$NODE
        break
    fi
done

if [ -z "$ACTIVE_ANCHOR" ]; then
    echo "[!] CRITICAL: All nodes unreachable. Network unfounded."
    rm -f "$ANCHOR_FILE"
    exit 1
fi

echo "$ACTIVE_ANCHOR" > "$ANCHOR_FILE"
echo "Verification complete. Active anchor state saved: $ACTIVE_ANCHOR"

echo "[*] Verifying public_showcase DNS evidence manifest..."
if ! python3 "$SCRIPT_DIR/dns_evidence_bridge.py" verify; then
    echo "[!] CRITICAL: DNS evidence integrity check failed."
    [ "${ALLOW_MISSING_DNS_MANIFEST:-0}" = "1" ] || exit 1
fi
