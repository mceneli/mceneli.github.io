"""Gün içi fiyatlar. Yalnız standart kütüphane kullanır ki 10 dakikalık görev hızlı başlasın. Gemini'yi kullanmaz."""
import json, sys, time, pathlib, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

Y = "https://query1.finance.yahoo.com/v8/finance/"
SABIT = {"NDX": "^NDX", "XU": "XU100.IS", "GOLD": "GC=F", "TRY": "TRY=X", "BTC": "BTC-USD", "ETH": "ETH-USD"}
TAMGUN = {"GOLD", "TRY", "BTC", "ETH"}

def al(u):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as r: return json.loads(r.read())
        except Exception as e:
            hata = e; time.sleep(2 * (i + 1))
    raise hata

def sembol(k): return SABIT.get(k) or (k[2:] + ".IS" if k.startswith("B:") else k[2:])
def yuvarla(x): return float(f"{x:.6g}")

def ozet(k, zaman, kapanis, onceki, fiyat=None):
    """5 günlük 5 dakikalık veriden günlük ve haftalık çizgi. Zamanlar dakika cinsinden (epoch/60)."""
    n = [(t // 60, yuvarla(c)) for t, c in zip(zaman or [], kapanis or []) if c]
    if not n: return None
    son = n[-1][0]
    if k in TAMGUN: gun = [a for a in n if a[0] > son - 1440]
    else: gun = [a for a in n if a[0] // 1440 == son // 1440]
    hafta, yuva = [], None
    for a in n:
        if a[0] // 30 == yuva: hafta[-1] = a
        else: hafta.append(a); yuva = a[0] // 30
    return {"p": [yuvarla(fiyat or n[-1][1]), yuvarla(onceki) if onceki else None, son], "g": {"d": gun, "h": hafta}}

def parca(ks):
    o = {}
    try: x = al(Y + "spark?range=5d&interval=5m&symbols=" + urllib.parse.quote(",".join(sembol(k) for k in ks)))
    except Exception as e: print("parça alınamadı", ks[0], type(e).__name__, getattr(e, "code", "")); return o
    for k in ks:
        v = x.get(sembol(k))
        r = ozet(k, v.get("timestamp"), v.get("close"), v.get("previousClose")) if v else None
        if r: o[k] = r
    return o

def altin():
    for a in ("range=5d&interval=5m", "range=1mo&interval=30m"):  # Yahoo tatilde 5 dakikalık altın verisini boş döndürüyor
        r = al(Y + "chart/GC=F?" + a)["chart"]["result"][0]; t = r.get("timestamp")
        if t:
            b = [(x, c) for x, c in zip(t, r["indicators"]["quote"][0]["close"]) if x > t[-1] - 7 * 86400]
            return ozet("GOLD", [x for x, _ in b], [c for _, c in b], r["meta"].get("previousClose"), r["meta"].get("regularMarketPrice"))

def main(veri, cikti):
    F = json.loads(pathlib.Path(veri).read_text("utf-8")); cikti = pathlib.Path(cikti); (cikti / "g").mkdir(parents=True, exist_ok=True)
    fon = {"B:" + k for k in json.loads(pathlib.Path(veri).with_name("veri.json").read_text("utf-8")).get("fonlar", {})}  # fonların gün içi fiyatı yok
    ks = [k for k in F["s"] if k not in ("FON", "GOLD") and k not in fon]
    with ThreadPoolExecutor(4) as p: sonuc = {k: v for o in p.map(parca, [ks[i:i + 20] for i in range(0, len(ks), 20)]) for k, v in o.items()}
    try: sonuc["GOLD"] = altin() or {}
    except Exception as e: print("altın alınamadı", type(e).__name__)
    sonuc = {k: v for k, v in sonuc.items() if v}
    if len(sonuc) < len(ks) * 0.7 or "TRY" not in sonuc: raise SystemExit(f"eksik veri: {len(sonuc)}/{len(ks)}")
    yaz = lambda a, x: (cikti / a).write_text(json.dumps(x, separators=(",", ":")), "utf-8")
    for k, v in sonuc.items(): yaz("g/" + k.replace(":", "_") + ".json", v["g"])
    yaz("canli.json", {"zaman": int(time.time()), "f": {k: v["p"] for k, v in sonuc.items()}})
    print("tamam", len(sonuc), "/", len(ks) + 1)

if __name__ == "__main__": main(*sys.argv[1:3])
