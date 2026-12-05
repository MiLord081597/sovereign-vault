#!/usr/bin/env zsh
setopt local_options nobanghist

BAXTER_DIR="$HOME/projects/baxter_trading"
SOV_REPO="$HOME/projects/sovereign_node/sovereign-node-repo"
PYBIN="$BAXTER_DIR/baxter_env/bin/python"
LOG_FILE="$BAXTER_DIR/logs/watchdog.log"
mkdir -p "$BAXTER_DIR/logs"

ts() { date -u +%FT%TZ; }

# 1. Verify & auto-unseal HashiCorp Vault via existing preflight helper
if ! "$BAXTER_DIR/scripts/vault_preflight.sh" >/dev/null 2>&1; then
  echo "$(ts) [WARN] Vault preflight check failed" >> "$LOG_FILE"
else
  echo "$(ts) [OK] Vault online & unsealed" >> "$LOG_FILE"
fi

# 2. Verify FastAPI VR Telemetry Feed on :8000 (auto-restart locally if down)
if ! curl -sf "http://127.0.0.1:8000/health" >/dev/null 2>&1; then
  echo "$(ts) [HEAL] Restarting FastAPI VR Telemetry Feed on 127.0.0.1:8000" >> "$LOG_FILE"
  nohup "$PYBIN" -m uvicorn main_fastapi:app --app-dir "$SOV_REPO" --host 127.0.0.1 --port 8000 > "$BAXTER_DIR/logs/vr_feed_8000.log" 2>&1 &
  sleep 1
fi

# 3. Print live consolidated health summary
curl -sf "http://127.0.0.1:8000/vr/snapshot?top_movers=3&include_sandbox=false" | "$PYBIN" -c '
import json, sys
d = json.load(sys.stdin)
sec = d.get("security") or {}
print("[SOVEREIGN STACK HEALTH] market=%s | vault=%s | scan=%s | kill_switch=%s | nodes_healthy=%s | findings=%s" % (d.get("market_phase"), d.get("vault_status"), d.get("scan_status"), sec.get("kill_switch_active"), sec.get("nodes_healthy"), sec.get("packaged_findings_count")))
'
