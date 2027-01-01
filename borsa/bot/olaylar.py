"""Yaklaşan önemli olaylar. Merkez bankası ve veri günleri her yıl sonunda elle yenilenir; bilanço günleri her gün Yahoo'dan gelir.
Kaynaklar: federalreserve.gov (toplantılar bir önceki toplantıda kesinleşir), bls.gov, TCMB 2027 Para Politikası Metni.
TÜİK'in yalnız 4 Ocak tarihi kesin; sonrakiler ayın 3'ü ya da izleyen ilk iş günü olarak tahmin edildi."""
import datetime as dt, json
from zoneinfo import ZoneInfo
import veri
NY, TR = ZoneInfo("America/New_York"), ZoneInfo("Europe/Istanbul")
TAKVIM = [ # tür, saat dilimi, saat, ay-günler (2027)
    ("fed", NY, (14, 0), "01-27 03-17 04-28 06-09 07-28 09-15 10-27 11-17"),
    ("tufe_abd", NY, (8, 30), "01-13 02-11 03-10 04-13 05-12 06-10 07-14 08-11 09-14 10-14 11-10 12-10"),
    ("istihdam", NY, (8, 30), "01-08 02-05 03-05 04-02 05-07 06-04 07-02 08-06 09-03 10-08 11-05 12-03"),
    ("tcmb", TR, (14, 0), "01-21 03-18 04-22 06-10 07-22 09-16 10-21 12-16"),
    ("tufe_tr", TR, (10, 0), "01-04 02-03 03-03 04-05 05-03 06-03 07-05 08-03 09-03 10-04 11-03 12-03")]
DEVLER = "NVDA AAPL MSFT GOOGL AMZN META AVGO TSLA".split()

def takvim(simdi=None, gun=75):
    simdi = simdi or dt.datetime.now(dt.timezone.utc); o = []
    for tur, dilim, (s, d), gunler in TAKVIM:
        for g in gunler.split():
            t = dt.datetime(2027, int(g[:2]), int(g[3:]), s, d, tzinfo=dilim).astimezone(dt.timezone.utc)
            if simdi - dt.timedelta(hours=1) < t < simdi + dt.timedelta(days=gun):
                o.append({"t": t.strftime("%Y-%m-%dT%H:%MZ"), "tur": tur, "tahmini": tur == "tufe_tr" and g != "01-04"})
    return sorted(o, key=lambda a: a["t"])

def bilanco(onceki, kodlar, gun=75):
    """{kod: [New York günü, tahmini mi]}. Taramada o gün çıkmayan şirketin eski kaydı korunur."""
    bugun = dt.datetime.now(NY).date(); o = {}
    for ad in ("most_actives", "growth_technology_stocks"):
        try: q = json.loads(veri.indir(f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={ad}&count=250", 2))["finance"]["result"][0]["quotes"]
        except Exception as e: print("bilanço günleri yok:", type(e).__name__); continue
        for x in q:
            if x.get("earningsTimestampStart") and x["symbol"] in kodlar:
                o[x["symbol"]] = [dt.datetime.fromtimestamp(x["earningsTimestampStart"], NY).strftime("%Y-%m-%d"), bool(x.get("isEarningsDateEstimate", True))]
    o = {**(onceki or {}), **o}
    return {k: v for k, v in sorted(o.items()) if 0 <= (dt.date.fromisoformat(v[0]) - bugun).days <= gun}
