SAMPLE_STOCKS = [
    {"t":"NVDA","p":905.12,"ma20":862.4,"ma50":805.9,"v":68200000,"av":41400000,"r":899,"atr":29.4,"m":"bull"},
    {"t":"META","p":517.62,"ma20":501.8,"ma50":486.1,"v":17700000,"av":13600000,"r":512.8,"atr":12.9,"m":"bull"},
    {"t":"SMCI","p":948.20,"ma20":891.7,"ma50":801.2,"v":12300000,"av":7100000,"r":932.5,"atr":51.2,"m":"bull"},
    {"t":"PLTR","p":24.82,"ma20":23.6,"ma50":22.1,"v":64800000,"av":44200000,"r":24.55,"atr":1.05,"m":"bull"},
    {"t":"COIN","p":236.42,"ma20":229.2,"ma50":211.9,"v":15100000,"av":9300000,"r":232.8,"atr":13.6,"m":"bull"},
    {"t":"AMD","p":164.88,"ma20":159.2,"ma50":151.7,"v":50100000,"av":37800000,"r":166.2,"atr":6.8,"m":"bull"},
    {"t":"MSFT","p":424.71,"ma20":417.8,"ma50":404.3,"v":23100000,"av":24900000,"r":422.9,"atr":7.2,"m":"neutral"},
    {"t":"SHOP","p":76.38,"ma20":74.9,"ma50":72.2,"v":11900000,"av":9800000,"r":77.1,"atr":2.7,"m":"neutral"},
    {"t":"AAPL","p":187.44,"ma20":190.1,"ma50":195.8,"v":39200000,"av":52400000,"r":193.4,"atr":4.6,"m":"neutral"},
    {"t":"TSLA","p":183.29,"ma20":181.1,"ma50":195.4,"v":86500000,"av":102000000,"r":191.8,"atr":8.7,"m":"choppy"}
]

def score_stock(s):
    score = 0
    reasons = []
    if s["p"] > s["ma20"]:
        score += 18
        reasons.append("Price above 20-day moving average")
    if s["p"] > s["ma50"]:
        score += 18
        reasons.append("Price above 50-day moving average")

    rel_volume = s["v"] / s["av"]
    if rel_volume >= 1.5:
        score += 22
        reasons.append("Relative volume surge")
    elif rel_volume >= 1.2:
        score += 12
        reasons.append("Volume building")

    if s["p"] > s["r"]:
        score += 22
        reasons.append("Breakout confirmed above resistance")
        setup_type = "Breakout"
    elif (s["r"] - s["p"]) / s["p"] < 0.015:
        score += 10
        reasons.append("Near breakout zone")
        setup_type = "Pre-breakout"
    else:
        setup_type = "Watch"

    if s["m"] == "bull":
        score += 15
        reasons.append("Market condition supportive")
    elif s["m"] == "neutral":
        score += 6
        reasons.append("Market condition neutral")
    else:
        score -= 8
        reasons.append("Market condition choppy")

    entry = round(s["p"], 2)
    entry_low = round(entry * 0.995, 2)
    entry_high = round(entry * 1.005, 2)
    stop = round(s["p"] - (s["atr"] * 1.25), 2)
    target = round(s["p"] + (s["atr"] * 2.75), 2)
    rr = round((target - entry) / max(entry - stop, 0.01), 2)

    if rr >= 2:
        score += 5
        reasons.append("Reward/risk is 2:1 or better")

    score = max(0, min(100, round(score)))
    status = "ELITE" if score >= 80 else "WATCH" if score >= 60 else "IGNORE"
    plan = "elite_ai" if status == "ELITE" else "pro" if status == "WATCH" else "free"
    hold_type = "3-10 day swing" if status == "ELITE" else "Watch 1-5 days"

    return {
        "ticker": s["t"], "status": status, "entry": entry,
        "entry_low": entry_low, "entry_high": entry_high,
        "stop": stop, "target": target, "rr": rr, "score": score,
        "plan": plan, "reasons": reasons, "hold_type": hold_type,
        "setup_type": setup_type
    }

def scan_market():
    return sorted([score_stock(s) for s in SAMPLE_STOCKS], key=lambda x: x["score"], reverse=True)

def find_signal(ticker):
    ticker = ticker.upper().strip()
    for s in scan_market():
        if s["ticker"] == ticker:
            return s
    return None
