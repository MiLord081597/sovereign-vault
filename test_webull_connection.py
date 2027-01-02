import os
import sys
from pathlib import Path
import pytest

if "pytest" in sys.modules and not os.environ.get("RUN_LIVE_WEBULL_TESTS"):
    pytest.skip("Skipping live Webull credential test during pytest collection", allow_module_level=True)

sys.path.insert(0, str(Path.home() / "projects/baxter_trading"))

from baxter_guardrails import load_portfolio_secrets
from webull.core.client import ApiClient
from webull.trade.trade_client import TradeClient

try:
    from webull.core.exception.exceptions import ServerException as WebullServerException
except ImportError:
    WebullServerException = Exception

try:
    creds = load_portfolio_secrets(allow_gcp_fallback=False)
    use_live = os.environ.get("USE_LIVE_WEBULL", "").strip().lower() in {"1", "true", "yes"}
    use_paper = not use_live and (
        os.environ.get("USE_PAPER_WEBULL", "1").strip().lower() in {"1", "true", "yes"}
    )
    if use_live:
        app_key = creds.get("webull_app_key") or creds.get("app_key") or creds.get("WEBULL_APP_KEY")
        app_secret = creds.get("webull_app_secret") or creds.get("app_secret") or creds.get("WEBULL_APP_SECRET")
        default_endpoint = "api.webull.com"
        mode_label = "live"
    else:
        app_key = creds.get("webull_paper_app_key") or creds.get("webull_app_key")
        app_secret = creds.get("webull_paper_secret") or creds.get("webull_app_secret")
        default_endpoint = "api.sandbox.webull.com"
        mode_label = "paper"
    if not app_key or not app_secret:
        raise KeyError(f"Missing Webull credentials in keys: {sorted(creds.keys())}")
except (RuntimeError, ValueError, KeyError, OSError) as e:
    print(f"[-] Credential Error: {e}")
    sys.exit(1)

endpoint = os.environ.get("WEBULL_ENDPOINT", default_endpoint).strip()
print(f"[*] Initializing Webull API Client ({mode_label}, {endpoint}) with App Key: {app_key[:6]}...")

try:
    api_client = ApiClient(app_key, app_secret, "us")
    api_client.add_endpoint("us", endpoint)
    trade_client = TradeClient(api_client)
    res = trade_client.account_v2.get_account_list()
    print(f"[+] Webull API Connection Status: {res.status_code}")
except WebullServerException as e:
    status = getattr(e, "status_code", None) or getattr(e, "http_status", "unknown")
    code = getattr(e, "error_code", None) or getattr(e, "code", "unknown")
    req_id = getattr(e, "request_id", None) or "unknown"
    print(f"[-] Webull ServerException: status={status} code={code} request_id={req_id} msg={e}")
    sys.exit(2)
except (RuntimeError, ValueError, KeyError, AttributeError, OSError) as e:
    print(f"[-] Webull API Handshake Error: {type(e).__name__}: {e}")
    sys.exit(1)
