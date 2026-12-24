"""Download every input. Free, no accounts. Option files are checked against pinned SHA-256 hashes.

The other sources append daily, so later downloads give longer files; the analysis windows are fixed.
"""
import hashlib, re, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from prices import RAW
UA = {"User-Agent": "Mozilla/5.0"}
OPT = "https://github.com/lambdaclass/options_portfolio_backtester/releases/download/data-v1/"
HASH = {"SPY_options": "a7152991b45b81f090f970e945bf88def8093b8ecb9b250e9891cb6d88041f0a", "SPY_underlying": "847e60a441eb10969d87cd4a6da604257b782d9076168f68d5730b84096c79db",
        "QQQ_options": "1f831556cd87ec9d7af43d3b47a69a829ffb2fb199cfcef4ff55d289badf8734", "QQQ_underlying": "78c015fd7fa9d493cd798d5ae81b3c2ae6dc3b8176e25e7bb90cd4114b103351",
        "IWM_options": "d16a728116f8095c97c39ed66e75000bf66a0ab422b678002eb9f6086fd10ee5", "IWM_underlying": "e980f50473a8c346ba9ac8b05dcf3da691581dae742f649cb3608d0efe2ef940"}

def get(url, dest, data=None, headers={}):
    dest = RAW / dest
    if dest.exists(): return dest
    dest.parent.mkdir(parents=True, exist_ok=True); tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(urllib.request.Request(url, data, {**UA, **headers}), timeout=120) as r, open(tmp, "wb") as f:
        while b := r.read(1 << 20): f.write(b)
    tmp.rename(dest); return dest

def option(n):
    p = get(OPT + n + ".parquet", f"opt/{n}.parquet"); h = hashlib.file_digest(open(p, "rb"), "sha256").hexdigest()
    assert h == HASH[n], f"{n}: hash mismatch"

def histdata(y):
    if (RAW / f"hist/{y}.zip").exists(): return
    page = f"https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/spxusd/{y}"
    html = urllib.request.urlopen(urllib.request.Request(page, headers=UA), timeout=60).read().decode("utf8", "ignore")
    tk = re.search(r'id="tk" value="([^"]+)"', html)[1]
    body = urllib.parse.urlencode(dict(tk=tk, date=y, datemonth=y, platform="ASCII", timeframe="M1", fxpair="SPXUSD")).encode()
    get("https://www.histdata.com/get.php", f"hist/{y}.zip", body, {"Referer": page})

def main():
    jobs = [lambda n=n: option(n) for n in HASH] + [lambda y=y: histdata(y) for y in range(2010, 2026)]
    jobs += [lambda v=v: get(f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{v}_History.csv", f"cboe/{v}.csv") for v in "VIX SPX VVIX VIX3M VIX9D SKEW".split()]
    jobs += [lambda s=s, n=n: get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=0&period2=1800000000&interval=1d&events=div,splits", f"yahoo/{n}.json")
             for s, n in {"SPY": "SPY", "QQQ": "QQQ", "IWM": "IWM", "%5EGSPC": "GSPC", "%5ESP500TR": "SP500TR"}.items()]
    q = urllib.parse.urlencode({"$where": "cftc_contract_market_code in('13874A','13874+','138741')", "$select": "report_date_as_yyyy_mm_dd,market_and_exchange_names,cftc_contract_market_code,open_interest_all,dealer_positions_long_all,dealer_positions_short_all,dealer_positions_spread_all", "$limit": 50000, "$order": "report_date_as_yyyy_mm_dd"})
    jobs += [lambda: get("https://squeezemetrics.com/monitor/static/DIX.csv", "sq/DIX.csv"),
             lambda: get("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip", "ff/ff_daily.zip"),
             lambda: get("https://publicreporting.cftc.gov/resource/gpe5-46if.csv?" + q, "cftc/tff_sp500.csv")]
    with ThreadPoolExecutor(6) as p: [f.result() for f in [p.submit(j) for j in jobs]]
    print("all inputs present")
if __name__ == "__main__": main()
