"""Rozana Rates fetcher — gold, dollar, petrol, prize bonds for Pakistan.
Free public sources only. Writes data/rates.json."""
import json, re, urllib.request, datetime, pathlib

OUT = pathlib.Path(__file__).parent / "data" / "rates.json"
HEADERS = {"User-Agent": "Mozilla/5.0 RozanaRates"}

def get(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "ignore")

rates = {"updated": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).strftime("%d %b %Y, %I:%M %p PKT")}

# Dollar + currencies (free, no key)
try:
    d = json.loads(get("https://open.er-api.com/v6/latest/USD"))
    pkr = d["rates"]["PKR"]
    rates["usd"] = round(pkr, 2)
    rates["eur"] = round(pkr / d["rates"]["EUR"], 2)
    rates["gbp"] = round(pkr / d["rates"]["GBP"], 2)
    rates["sar"] = round(pkr / d["rates"]["SAR"], 2)
    rates["aed"] = round(pkr / d["rates"]["AED"], 2)
    for code in ["CAD","AUD","CNY","JPY","KWD","QAR","OMR","BHD","CHF","MYR","SGD","THB","INR","BDT"]:
        if code in d["rates"]:
            rates[code.lower()] = round(pkr / d["rates"][code], 2)
    # Gold from gold-api.com (free, no key): USD per troy ounce -> PKR per tola/10g/gram
    g = json.loads(get("https://api.gold-api.com/price/XAU"))
    per_gram_pkr = g["price"] / 31.1035 * pkr
    rates["gold_tola"] = round(per_gram_pkr * 11.664)
    rates["gold_10g"] = round(per_gram_pkr * 10)
    rates["gold_gram"] = round(per_gram_pkr)
    for karat, purity in [(22, 22/24), (21, 21/24), (18, 18/24)]:
        rates[f"gold_{karat}k_tola"] = round(per_gram_pkr * 11.664 * purity)
    s = json.loads(get("https://api.gold-api.com/price/XAG"))
    silver_gram = s["price"] / 31.1035 * pkr
    rates["silver_tola"] = round(silver_gram * 11.664)
    rates["silver_10g"] = round(silver_gram * 10)
except Exception as e:
    print("currency/gold failed:", e)

# Petrol/diesel from PSO, matched by product name (not position: the page
# also lists kerosene and jet fuel, which are not petrol/diesel)
try:
    html = get("https://www.psopk.com/en/fuels/fuel-prices")
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
    petrol = re.search(r"PREMIER EURO 5\s*Rs\.?\s*(\d+(?:\.\d+)?)", text, re.I)
    diesel = re.search(r"HI-CETANE DIESEL EURO 5\s*Rs\.?\s*(\d+(?:\.\d+)?)", text, re.I)
    if petrol:
        rates["petrol"] = float(petrol.group(1))
    if diesel:
        rates["diesel"] = float(diesel.group(1))
except Exception as e:
    print("petrol failed:", e)

# Prize bonds — next draw info is schedule-based; keep denominations static
rates["prize_bonds"] = [100, 200, 750, 1500, 25000, 40000]

OUT.parent.mkdir(exist_ok=True)
old = {}
if OUT.exists():
    try: old = json.loads(OUT.read_text())
    except Exception: pass
for k, v in old.items():
    rates.setdefault(k, v)
# Keep a daily gold history so the page can show yesterday and a graph
hist_path = OUT.parent / "history.json"
history = []
if hist_path.exists():
    try: history = json.loads(hist_path.read_text())
    except Exception: history = []
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).strftime("%Y-%m-%d")
entry = {"date": today, "gold_tola": rates.get("gold_tola"), "usd": rates.get("usd"), "petrol": rates.get("petrol")}
history = [h for h in history if h.get("date") != today] + [entry]
history = sorted(history, key=lambda h: h["date"])[-90:]
hist_path.write_text(json.dumps(history, indent=2))

OUT.write_text(json.dumps(rates, indent=2))
print(json.dumps(rates, indent=2))
