import os, sys, pytest
if 'pytest' in sys.modules and not os.environ.get('RUN_LIVE_WEBULL_TESTS'):
    pytest.skip('Skipping live Webull credential test during pytest collection', allow_module_level=True)
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "projects/baxter_trading"))

from baxter_guardrails import load_portfolio_secrets
from webull.core.client import ApiClient
from webull.trade.trade_client import TradeClient

try:
    creds = load_portfolio_secrets()
    app_key = (
        creds.get("app_key")
        or creds.get("webull_api_key")
        or creds.get("webull_app_key")
        or creds.get("WEBULL_APP_KEY")
    )
    app_secret = (
        creds.get("app_secret")
        or creds.get("webull_api_secret")
        or creds.get("webull_secret")
        or creds.get("WEBULL_APP_SECRET")
    )
    if not app_key or not app_secret:
        raise KeyError(f"Missing Webull credentials in keys: {sorted(creds.keys())}")
except (RuntimeError, ValueError, KeyError, OSError) as e:
    print(f"[-] Credential Error: {e}")
    sys.exit(1)

print(f"[*] Initializing Webull API Client with App Key: {app_key[:6]}...")
try:
    api_client = ApiClient(app_key, app_secret, "us")
    api_client.add_endpoint("us", "api.webull.com")
    trade_client = TradeClient(api_client)
    res = trade_client.account_v2.get_account_list()
    print(f"[+] Webull API Connection Status: {res.status_code}")
except (RuntimeError, ValueError, KeyError, AttributeError, OSError) as e:
    print(f"[-] Webull API Handshake Error: {e}")
