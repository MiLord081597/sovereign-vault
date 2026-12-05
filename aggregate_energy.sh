#!/bin/zsh

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
SOURCE_1="Destiny_Howard_1999"
SOURCE_2="Node_02_Standby"
OUTPUT_NODE="Node_03_Nexus"
POOL_DIR="$SCRIPT_DIR/node_03_nexus/energy_pool"
OUTPUT_PATH="$POOL_DIR/nexus_state.log"

mkdir -p "$POOL_DIR"

echo "====================================="
echo " INITIATING MULTI-NODE AGGREGATION   "
echo "====================================="

echo "[*] Opening stream A from $SOURCE_1..."
sleep 1
echo "[+] Stream A active. Receiving input energy."

echo "[*] Opening stream B from $SOURCE_2..."
sleep 1
echo "[+] Stream B active. Receiving input energy."

echo "[*] Aggregating data streams..."
sleep 1
TIMESTAMP=$(date +"%Y-%m-%d %H:%M:%S")
ENERGY_PAYLOAD="[ TIMESTAMP: $TIMESTAMP | S1: ONLINE | S2: ONLINE | SYNC: 100% ]"

echo "[*] Routing aggregated payload to $OUTPUT_NODE..."
sleep 1
echo "$ENERGY_PAYLOAD" > "$OUTPUT_PATH"

echo "[+] SUCCESS: Energy successfully routed and stored in $OUTPUT_NODE ($OUTPUT_PATH)."
echo "====================================="
