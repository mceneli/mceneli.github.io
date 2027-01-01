"""Fiyat indirme: Yahoo (hisse, endeks, altın, kur) ve Gate.io (aylık kripto mumları)."""
import json, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

UA = {"User-Agent": "Mozilla/5.0"}

def indir(url, deneme=3, sure=25):
    for i in range(deneme):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=sure) as r:
                return r.read()
        except Exception as e:
            hata = e
            if getattr(e, "code", 0) == 404: break
            time.sleep(2 * (i + 1))
    raise hata

def yahoo(sembol, yil=None, duzeltilmis=False):
    """Günlük kapanış serisi. Tarih, borsanın kendi saat dilimindeki gündür."""
    son = int(time.time()) + 86400
    ilk = 0 if yil is None else son - int(yil * 365.25 * 86400)
    u = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sembol)}"
         f"?period1={ilk}&period2={son}&interval=1d&events=div")
    x = json.loads(indir(u))["chart"]["result"][0]
    g = x["meta"].get("gmtoffset", 0)
    i = (pd.to_datetime([t + g for t in x["timestamp"]], unit="s")).normalize()
    q = x["indicators"]
    c = q["adjclose"][0]["adjclose"] if duzeltilmis and "adjclose" in q else q["quote"][0]["close"]
    s = pd.Series(c, i, dtype=float).dropna()
    return s[~s.index.duplicated(keep="last")]

def toplu(semboller, yil, isci=6):
    def f(s):
        try: return s, yahoo(s, yil)
        except Exception as e: return s, None
    with ThreadPoolExecutor(isci) as p:
        return {s: v for s, v in p.map(f, semboller) if v is not None and len(v) > 5}

def aylik_kripto(cift):
    """[(ay başlangıcı, kapanış, tamamlandı mı)]; aylık mumlar TradingView/Gate ile aynıdır."""
    u = f"https://api.gateio.ws/api/v4/spot/candlesticks?currency_pair={cift}&interval=30d&limit=999"
    return [(pd.to_datetime(int(r[0]), unit="s"), float(r[2]), r[7] == "true") for r in json.loads(indir(u))]
