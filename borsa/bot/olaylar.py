"""Yaklaşan önemli olaylar. Fed ve Merkez Bankası günleri kaynak.py ile sitelerinden, bilanço günleri Yahoo'dan her gün yenilenir.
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

def tahmini_gunler(yil):
    """Resmi takvimi okunamayan veriler için sonraki yılların yaklaşık günleri (uygulamada "tahmini" yazar)."""
    hafta_ici = lambda d: d + dt.timedelta(days=(7 - d.weekday()) if d.weekday() > 4 else 0); o = []
    for a in range(1, 13):
        ilk = dt.date(yil, a, 1); cuma = ilk + dt.timedelta(days=(4 - ilk.weekday()) % 7)
        if a == 1 and cuma.day < 4: cuma += dt.timedelta(days=7)
        o += [("istihdam", cuma), ("tufe_abd", hafta_ici(dt.date(yil, a, 12))), ("tufe_tr", hafta_ici(dt.date(yil, a, 4 if a == 1 else 3)))]
    return o

def takvim(kaynak=None, simdi=None, gun=365):
    """kaynak: Fed ve Merkez Bankası'nın her gün sitelerinden okunan günleri; yoksa bu dosyadaki 2027 günleri."""
    simdi = simdi or dt.datetime.now(dt.timezone.utc); g = {}
    for tur, dilim, saat, gunler in TAKVIM:
        d = [(dt.date(2027, int(x[:2]), int(x[3:])), tur == "tufe_tr" and x != "01-04") for x in gunler.split()]
        y = (kaynak or {}).get({"fed": "fed", "tcmb": "ppk"}.get(tur))
        if y: d = [(dt.date.fromisoformat(x), False) for x in y["d"]]
        if tur not in ("fed", "tcmb"): d += [(t, True) for yil in {simdi.year, simdi.year + 1} if yil > 2027 for a, t in tahmini_gunler(yil) if a == tur]
        for t, tah in d:
            z = dt.datetime(t.year, t.month, t.day, *saat, tzinfo=dilim).astimezone(dt.timezone.utc)
            if simdi - dt.timedelta(hours=1) < z < simdi + dt.timedelta(days=gun): g[(tur, t)] = {"t": z.strftime("%Y-%m-%dT%H:%MZ"), "tur": tur, "tahmini": tah}
    return sorted(g.values(), key=lambda a: a["t"])

def bilanco(onceki, kodlar, gun=75):
    """{kod: [New York günü, tahmini mi]}. Taramada o gün çıkmayan şirketin eski kaydı korunur."""
    bugun = dt.datetime.now(NY).date(); o = {}
    for ad in ("most_actives", "growth_technology_stocks"):
        try: q = json.loads(veri.indir(f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={ad}&count=250", 2))["finance"]["result"][0]["quotes"]
        except Exception as e: print("bilanço günleri yok:", type(e).__name__); continue
        for x in q:
            e = (onceki or {}).get(x["symbol"])
            if e and -4 <= (dt.date.fromisoformat(e[0]) - bugun).days < 0: continue  # yeni açıklanan bilançonun gününü hemen silme
            if x.get("earningsTimestampStart") and x["symbol"] in kodlar:
                o[x["symbol"]] = [dt.datetime.fromtimestamp(x["earningsTimestampStart"], NY).strftime("%Y-%m-%d"), bool(x.get("isEarningsDateEstimate", True))]
    o = {**(onceki or {}), **o}
    return {k: v for k, v in sorted(o.items()) if -4 <= (dt.date.fromisoformat(v[0]) - bugun).days <= gun}  # son günler, hareketin sebebi olabilir
