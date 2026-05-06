from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from .database import init_db, get_db
from .models import LoginRequest, RiskSettings, BrokerSettings, PaperTradeCreate, PaperTradeClose
from .auth import create_token, get_current_user
from .signal_engine import scan_market, find_signal

app = FastAPI(title="Precision Alpha AI Backend", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_db()

@app.get("/")
def home():
    return {"app": "Precision Alpha AI Backend", "status": "running", "mode": "paper-only", "docs": "/docs"}

@app.post("/auth/login")
def login(payload: LoginRequest):
    conn = get_db()
    user = conn.execute("SELECT id, email, password, plan FROM users WHERE email = ?", (payload.email.strip().lower(),)).fetchone()
    conn.close()
    if not user or user["password"] != payload.password:
        raise HTTPException(status_code=401, detail="Invalid login")
    return {"token": create_token(user["id"]), "email": user["email"], "plan": user["plan"]}

@app.get("/me")
def me(user=Depends(get_current_user)):
    return user

@app.get("/signals")
def signals(user=Depends(get_current_user)):
    return {"signals": scan_market()}

@app.get("/risk")
def get_risk(user=Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT account_size, risk_percent, daily_loss_percent, max_open_trades FROM risk_settings WHERE user_id = ?", (user["id"],)).fetchone()
    conn.close()
    return dict(row) if row else {"account_size": 500, "risk_percent": 1, "daily_loss_percent": 3, "max_open_trades": 3}

@app.post("/risk")
def save_risk(payload: RiskSettings, user=Depends(get_current_user)):
    conn = get_db()
    conn.execute("""
        INSERT INTO risk_settings (user_id, account_size, risk_percent, daily_loss_percent, max_open_trades)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
        account_size=excluded.account_size,
        risk_percent=excluded.risk_percent,
        daily_loss_percent=excluded.daily_loss_percent,
        max_open_trades=excluded.max_open_trades,
        updated_at=CURRENT_TIMESTAMP
    """, (user["id"], payload.account_size, payload.risk_percent, payload.daily_loss_percent, payload.max_open_trades))
    conn.commit()
    conn.close()
    return {"saved": True, "risk": payload.model_dump()}

@app.get("/paper-trades")
def list_paper_trades(user=Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute("SELECT * FROM paper_trades WHERE user_id = ? ORDER BY id DESC", (user["id"],)).fetchall()
    conn.close()
    return {"trades": [dict(r) for r in rows]}

@app.post("/paper-trades")
def create_paper_trade(payload: PaperTradeCreate, user=Depends(get_current_user)):
    signal = find_signal(payload.ticker)
    if not signal:
        raise HTTPException(status_code=404, detail="Ticker not found")
    conn = get_db()
    risk = conn.execute("SELECT * FROM risk_settings WHERE user_id = ?", (user["id"],)).fetchone()
    open_count = conn.execute("SELECT COUNT(*) AS count FROM paper_trades WHERE user_id = ? AND status = 'OPEN'", (user["id"],)).fetchone()["count"]
    if open_count >= (risk["max_open_trades"] if risk else 3):
        conn.close()
        raise HTTPException(status_code=400, detail="Risk Lock blocked trade: max open trades reached")

    account_size = risk["account_size"] if risk else 500
    risk_percent = risk["risk_percent"] if risk else 1
    per_share_risk = max(signal["entry"] - signal["stop"], 0.01)
    shares = max(1, int((account_size * (risk_percent / 100)) // per_share_risk))
    risk_amount = round(shares * per_share_risk, 2)

    cur = conn.execute("""
        INSERT INTO paper_trades (user_id, ticker, entry, stop, target, shares, risk_amount, score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (user["id"], signal["ticker"], signal["entry"], signal["stop"], signal["target"], shares, risk_amount, signal["score"]))
    conn.commit()
    trade = conn.execute("SELECT * FROM paper_trades WHERE id = ?", (cur.lastrowid,)).fetchone()
    conn.close()
    return {"created": True, "trade": dict(trade)}

@app.post("/paper-trades/{trade_id}/close")
def close_paper_trade(trade_id: int, payload: PaperTradeClose, user=Depends(get_current_user)):
    result = payload.result.upper().strip()
    if result not in ["WIN", "LOSS"]:
        raise HTTPException(status_code=400, detail="Result must be WIN or LOSS")
    conn = get_db()
    trade = conn.execute("SELECT * FROM paper_trades WHERE id = ? AND user_id = ?", (trade_id, user["id"])).fetchone()
    if not trade:
        conn.close()
        raise HTTPException(status_code=404, detail="Trade not found")
    if trade["status"] != "OPEN":
        conn.close()
        raise HTTPException(status_code=400, detail="Trade already closed")

    pnl = round((trade["target"] - trade["entry"]) * trade["shares"], 2) if result == "WIN" else round((trade["stop"] - trade["entry"]) * trade["shares"], 2)
    conn.execute("UPDATE paper_trades SET status=?, pnl=?, closed_at=CURRENT_TIMESTAMP WHERE id=? AND user_id=?", (result, pnl, trade_id, user["id"]))
    conn.commit()
    updated = conn.execute("SELECT * FROM paper_trades WHERE id = ?", (trade_id,)).fetchone()
    conn.close()
    return {"closed": True, "trade": dict(updated)}

@app.get("/performance")
def performance(user=Depends(get_current_user)):
    conn = get_db()
    rows = conn.execute("SELECT * FROM paper_trades WHERE user_id = ?", (user["id"],)).fetchall()
    conn.close()
    trades = [dict(r) for r in rows]
    closed = [t for t in trades if t["status"] in ["WIN", "LOSS"]]
    wins = [t for t in closed if t["status"] == "WIN"]
    open_trades = [t for t in trades if t["status"] == "OPEN"]
    return {
        "total_trades": len(trades),
        "closed_trades": len(closed),
        "open_trades": len(open_trades),
        "win_rate": round((len(wins) / len(closed)) * 100, 2) if closed else 0,
        "simulated_pnl": round(sum(t["pnl"] or 0 for t in closed), 2),
        "open_risk": round(sum(t["risk_amount"] or 0 for t in open_trades), 2)
    }

@app.get("/broker")
def get_broker(user=Depends(get_current_user)):
    conn = get_db()
    row = conn.execute("SELECT broker_name, api_key_saved, api_secret_saved, paper_only FROM broker_settings WHERE user_id = ?", (user["id"],)).fetchone()
    conn.close()
    if not row:
        return {"broker_name": "Alpaca Paper", "api_key_saved": False, "api_secret_saved": False, "paper_only": True}
    data = dict(row)
    data["api_key_saved"] = bool(data["api_key_saved"])
    data["api_secret_saved"] = bool(data["api_secret_saved"])
    data["paper_only"] = bool(data["paper_only"])
    return data

@app.post("/broker")
def save_broker(payload: BrokerSettings, user=Depends(get_current_user)):
    conn = get_db()
    conn.execute("""
        INSERT INTO broker_settings (user_id, broker_name, api_key_saved, api_secret_saved, paper_only)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
        broker_name=excluded.broker_name,
        api_key_saved=excluded.api_key_saved,
        api_secret_saved=excluded.api_secret_saved,
        paper_only=excluded.paper_only,
        updated_at=CURRENT_TIMESTAMP
    """, (user["id"], payload.broker_name, int(bool(payload.api_key)), int(bool(payload.api_secret)), int(payload.paper_only)))
    conn.commit()
    conn.close()
    return {"saved": True, "execution_enabled": False, "paper_only": payload.paper_only}

@app.post("/execute")
def execute_trade_blocked(user=Depends(get_current_user)):
    return {"execution_enabled": False, "message": "Real execution is disabled. Validate paper results first."}
