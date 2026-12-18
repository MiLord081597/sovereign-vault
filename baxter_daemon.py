import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / 'projects/baxter_trading'))
from baxter_guardrails import TradingGuardrails, load_portfolio_secrets
from baxter_journal import BaxterJournal

guardrails = TradingGuardrails.from_env_and_args(live_flag=False)
import json
import os
import sys
import time
import uuid
from pathlib import Path

from webull.core.client import ApiClient
from webull.trade.trade_client import TradeClient

print("==================================================")
print("   BAXTER TRADING DAEMON: FRACTIONAL DEPLOYER ")
print("==================================================\n")

# 1. Fetch Credentials from Local Vault with GCP Secret Manager fallback
try:
    creds = load_portfolio_secrets()

    app_key = (
        creds.get("webull_api_key")
        or creds.get("webull_app_key")
        or creds.get("WEBULL_APP_KEY")
    )
    app_secret = (
        creds.get("webull_api_secret")
        or creds.get("webull_secret")
        or creds.get("WEBULL_APP_SECRET")
    )
    if not app_key or not app_secret:
        raise KeyError(f"Missing Webull credentials in secret keys: {list(creds.keys())}")
    print("[+] Credential Integration: SUCCESS (Vault/GCP loaded)")
except (RuntimeError, ValueError, KeyError, OSError) as e:
    print(f"[-] Credential Integration Error: {e}")
    sys.exit(1)

# 2. Initialize Webull Trade Client & Resolve Account ID
try:
    api_client = ApiClient(app_key, app_secret, "us")
    api_client.add_endpoint("us", "api.webull.com")
    trade_client = TradeClient(api_client)

    accounts_res = trade_client.account_v2.get_account_list()
    accounts_data = accounts_res.json()
    
    paper_account_id = None
    for acc in accounts_data:
        if acc.get('account_type') == 'CASH':
            paper_account_id = acc.get('account_id')
            break
    
    if not paper_account_id and accounts_data:
        paper_account_id = accounts_data[0].get('account_id')

    print("[+] Webull Trade Client Initialized.")
    print(f"[+] Active Account ID Resolved: {paper_account_id}\n")
except (RuntimeError, ValueError, KeyError, AttributeError, OSError) as e:
    print(f"[-] Webull Client Setup Error: {e}")
    sys.exit(1)

# 3. Technical Indicator Calculations
def calculate_indicators(prices):
    if len(prices) < 14:
        return 50.0, prices[-1], prices[-1]
    
    sma_fast = sum(prices[-5:]) / 5.0
    sma_slow = sum(prices[-14:]) / 14.0

    gains, losses = 0, 0
    for i in range(-14, -1):
        diff = prices[i+1] - prices[i]
        if diff > 0:
            gains += diff
        else:
            losses -= diff
    
    avg_gain = gains / 14.0
    avg_loss = losses / 14.0 if losses > 0 else 1e-6
    rs = avg_gain / avg_loss
    rsi = 100.0 - (100.0 / (1.0 + rs))
    
    return rsi, sma_fast, sma_slow

# 4. Price History Fetcher
def fetch_price_history(ticker):
    try:
        import re

        import requests
        if not re.fullmatch(r"[A-Za-z0-9.-]{1,12}", str(ticker)):
            return None
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&range=1mo"
        response = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)
        response.raise_for_status()
        data = response.json()
        prices = data['chart']['result'][0]['indicators']['quote'][0]['close']
        return [p for p in prices if p is not None]
    except (KeyError, IndexError, TypeError, ValueError, OSError):
        return None

# Main Execution Loop for Full Watchlist Fractional Deployment
if __name__ == "__main__":
    war_watchlist = [
        "IJR", "SCHA", "VIG", "SCHD", "VBK", "ADP", "FDVV", "VT",
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "BRK.B",
        "JPM", "V", "JNJ", "WMT", "XOM", "MA", "UNH", "PG", "HD", "CVX",
        "MRK", "ABBV", "COST", "PEP", "ADBE", "BAC", "NFLX", "PFE", "TMO",
        "CSCO", "AVGO", "MCD", "ABT", "DHR", "ACN", "LIN", "TXN", "NKE",
        "PM", "NEE", "AMD", "DIS", "QCOM", "UPS", "IBM", "MS", "INTC",
        "AMGN", "HON", "SPGI", "LOW", "INTU", "DE", "GE", "CAT",
        "PLD", "SBUX", "BKNG", "GILD", "MDLZ", "ADI", "LMT", "ISRG", "TJX",
        "C", "CB", "BLK", "ZTS", "PYPL", "MO", "REGN", "BDX", "GPN", "HUM",
        "SOFI", "SNAP", "PLTR", "COIN", "RBLX", "U", "HOOD", "DKNG", "RIVN",
        "LCID", "NIO", "XPEV", "LI", "BABA", "JD", "PDD", "SE", "MELI", "SHOP"
    ]
    
    journal = BaxterJournal(Path.home() / "projects/baxter_trading/logs")
    available_cash = 0.0
    env_cash = os.getenv("BAXTER_CASH_USD", "").strip()
    if env_cash:
        try:
            available_cash = max(0.0, float(env_cash))
        except ValueError:
            available_cash = 0.0
    else:
        try:
            bal_resp = trade_client.account_v2.get_account_balance(paper_account_id).json()
            bal_data = bal_resp.get("data", bal_resp) if isinstance(bal_resp, dict) else {}
            candidates_bal = []
            if isinstance(bal_data, dict):
                candidates_bal.append(bal_data)
                for row in bal_data.get("account_currency_assets", []) or []:
                    if isinstance(row, dict):
                        candidates_bal.append(row)
            for src_obj in candidates_bal:
                for k in ("buying_power", "settled_cash", "cash_balance", "total_cash_balance"):
                    val = src_obj.get(k)
                    if val is not None and str(val).strip() != "":
                        parsed_val = float(val)
                        if parsed_val > 0.0:
                            available_cash = parsed_val
                            break
                if available_cash > 0.0:
                    break
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as cash_err:
            print(f"[!] Could not read live balance (defaulting to $0.00): {cash_err}")
            available_cash = 0.0

    overrides_path = Path.home() / "projects/baxter_trading/conf/watchlist_overrides.json"
    blocked_symbols = {"SNAP"}
    risk_multiplier = 1.0
    regime_label = "NONE"

    if overrides_path.exists():
        try:
            ov = json.loads(overrides_path.read_text(encoding="utf-8"))
            regime_label = str(ov.get("regime", "NONE"))
            raw_mult = float(ov.get("risk_multiplier", 1.0))
            risk_multiplier = max(0.0, min(1.0, raw_mult))
            blocked_symbols.update(str(s).upper() for s in ov.get("blocked_symbols", []))
            print(f"[*] Loaded regime overrides: regime={regime_label}, risk_multiplier={risk_multiplier}, blocked_count={len(blocked_symbols)}")
        except (OSError, ValueError, KeyError, TypeError) as ov_err:
            print(f"[!] Failed reading {overrides_path}: {ov_err}")

    market_candidates_path = Path.home() / "projects/baxter_trading/conf/market_candidates.json"
    scan_universe = list(war_watchlist)
    scan_source = "War Portfolio fallback"
    if market_candidates_path.exists():
        try:
            mc = json.loads(market_candidates_path.read_text(encoding="utf-8"))
            mc_tickers = [str(c["ticker"]).upper() for c in mc.get("candidates", []) if c.get("ticker")]
            if mc_tickers:
                scan_universe = mc_tickers
                scan_source = f"Whole-Market Screener ({mc.get('matched_count', len(mc_tickers))} matches / {mc.get('scanned_count', '?')} US tickers)"
        except (OSError, ValueError, KeyError, TypeError) as mc_err:
            print(f"[!] Could not load market_candidates.json ({mc_err}); using fallback watchlist")

    deploy_amount = round(available_cash * risk_multiplier, 2)
    print(f"[*] Scanning {len(scan_universe)} tickers from {scan_source} against account {paper_account_id} (cash=${available_cash:.2f}, deploy=${deploy_amount:.2f})...")

    candidates = []

    for ticker in scan_universe:
        if ticker.upper() in blocked_symbols:
            continue

        prices = fetch_price_history(ticker)
        if not prices:
            continue
        
        current_price = prices[-1]
        rsi, sma_fast, sma_slow = calculate_indicators(prices)

        # Allow any asset in the watchlist to qualify if bullish momentum holds
        if sma_fast > sma_slow and rsi < 70:
            candidates.append({"ticker": ticker, "price": current_price, "rsi": rsi})
        
        time.sleep(0.05)

    if available_cash < 1.0 or deploy_amount < 1.0:
        print(f"[-] Available cash ${available_cash:.2f} / scaled deploy ${deploy_amount:.2f} below $1.00; no fractional deployment possible.")
        journal.record_execution(
            mode="dry_run" if not guardrails.live_enabled else "live",
            account_id=paper_account_id,
            symbol=None,
            side="BUY",
            amount_usd=deploy_amount,
            status="skipped_zero_or_low_cash",
            payload={"regime": regime_label, "risk_multiplier": risk_multiplier, "available_cash": available_cash},
            response={"skipped": True},
        )
    elif candidates:
        # Sort by lowest RSI to pick the most attractive momentum pullback or strongest trend
        candidates.sort(key=lambda x: x["rsi"])
        best_target = candidates[0]
        
        print(f"\n[+] Optimal Watchlist Target Selected: {best_target['ticker']} @ ${best_target['price']:.2f} (RSI: {best_target['rsi']:.2f})")
        
        if deploy_amount < 1.0:
            print(f"[!] Scaled deploy amount ${deploy_amount:.2f} is below $1.00 minimum; skipping order.")
            journal.record_execution(
                mode="dry_run" if not guardrails.live_enabled else "live",
                account_id=paper_account_id,
                symbol=best_target["ticker"],
                side="BUY",
                amount_usd=deploy_amount,
                status="skipped_below_min_amount",
                payload={"regime": regime_label, "risk_multiplier": risk_multiplier, "target": best_target},
                response={"skipped": True},
            )
        else:
            client_order_id = uuid.uuid4().hex
            # Fractional amount order placement via Webull V3 API
            new_orders = [{
                "combo_type": "NORMAL",
                "client_order_id": client_order_id,
                "symbol": best_target['ticker'],
                "instrument_type": "EQUITY",
                "market": "US",
                "order_type": "MARKET",
                "side": "BUY",
                "entrust_type": "AMOUNT",
                "total_cash_amount": str(deploy_amount),
                "time_in_force": "DAY",
                "support_trading_session": "CORE"
            }]

            try:
                guardrails.check_signal_freshness(overrides_path)
                guardrails.check_signal_freshness(market_candidates_path)
                guardrails.validate_order_intent(
                    symbol=best_target["ticker"],
                    amount_usd=deploy_amount,
                    blocked_symbols=blocked_symbols,
                    daily_deployed_usd=journal.daily_live_deployed_usd(),
                    last_traded_utc=journal.last_symbol_trade_utc(best_target["ticker"], modes=("live",)),
                )
                if not guardrails.can_place_order():
                    print(f"[DRY-RUN] Would place order for {new_orders}")
                    response = {"status": "dry_run"}
                    exec_mode = "dry_run"
                else:
                    response = trade_client.order_v3.place_order(paper_account_id, new_orders)
                    guardrails.record_order_placed()
                    exec_mode = "live"
                resp_data = response.json() if hasattr(response, 'json') else response
                print(f"[WEBULL API SUCCESS] Deployed ${deploy_amount:.2f} fractional amount into {best_target['ticker']}!")
                print(f"Response: {resp_data}")
                journal.record_execution(
                    mode=exec_mode,
                    account_id=paper_account_id,
                    symbol=best_target["ticker"],
                    side="BUY",
                    amount_usd=deploy_amount,
                    status="success",
                    payload={"regime": regime_label, "risk_multiplier": risk_multiplier, "orders": new_orders},
                    response=resp_data,
                )
            except (RuntimeError, ValueError, KeyError, TypeError, OSError) as order_err:
                guardrails.record_error()
                print(f"[-] Order Dispatch Error: {order_err}")
                journal.record_execution(
                    mode="live" if guardrails.live_enabled else "dry_run",
                    account_id=paper_account_id,
                    symbol=best_target["ticker"],
                    side="BUY",
                    amount_usd=deploy_amount,
                    status="error",
                    payload={"regime": regime_label, "risk_multiplier": risk_multiplier, "orders": new_orders},
                    response={"error": str(order_err)},
                )
    else:
        print("[-] No watchlist tickers met the bullish momentum criteria in this scan cycle.")
        journal.record_execution(
            mode="dry_run" if not guardrails.live_enabled else "live",
            account_id=paper_account_id,
            symbol=None,
            side=None,
            amount_usd=0.0,
            status="no_candidates",
            payload={"regime": regime_label, "risk_multiplier": risk_multiplier},
            response=None,
        )

    print("\n[+] Fractional watchlist deployment cycle complete.")
