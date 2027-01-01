"""Kendiliğinden yenilenen bilgiler: faiz, enflasyon, hisse listeleri, olay günleri, hisse yoğun fonlar.
Her kaynak ayrı denenir ve sonucu denetlenir. Alınamazsa son geçerli değer korunur, çok eskirse uygulama uyarı gösterir."""
import datetime as dt, html, json, pathlib, re, time, urllib.request
import numpy as np, pandas as pd
import semboller as S
from veri import indir

VERGI = json.loads(pathlib.Path(__file__).with_name("vergi.json").read_text("utf-8"))
TCMB = "https://www.tcmb.gov.tr/wps/wcm/connect/TR/TCMB+TR/Main+Menu/"
AYLAR = {a: i + 1 for i, a in enumerate("Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split())}
MONTHS = {a: i + 1 for i, a in enumerate("January February March April May June July August September October November December".split())}
# kaynak: [ekranda görünen ad, kaç gün alınamazsa uyarılır]
ADLAR = {"faiz": ("Merkez Bankası faizi", 14), "tufe": ("Türkiye enflasyonu", 14), "ppk": ("Merkez Bankası takvimi", 45), "fed": ("Fed takvimi", 45),
         "ufe": ("üretici fiyatları", 45), "bist": ("BIST 100 listesi", 30), "ndx": ("NASDAQ 100 listesi", 30), "tekno": ("teknoloji şirketleri listesi", 30), "fon": ("hisse yoğun fonlar", 45)}

def metin(u):
    t = indir(u, 2).decode("utf-8", "ignore")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<(script|style).*?</\1>|<[^>]+>", " ", t, flags=re.S)))

def faiz():
    t = metin(TCMB + "Temel+Faaliyetler/Para+Politikasi/Merkez+Bankasi+Faiz+Oranlari/1+Hafta+Repo")
    d = [(dt.date(int(y), int(a), int(g)), float(v)) for g, a, y, v in re.findall(r"(\d\d)\.(\d\d)\.(\d{4}) (?:- )?(\d{1,3}\.\d\d)", t)]
    g, v = max(d); assert 1 <= v <= 100 and g <= dt.date.today() + dt.timedelta(days=5)
    return {"deger": v, "gun": g.isoformat()}

def tufe():
    t = metin(TCMB + "Istatistikler/Enflasyon+Verileri/Tuketici+Fiyatlari")
    a, y, v = max(((int(a), int(y), float(v)) for a, y, v in re.findall(r"(\d\d)-(\d{4}) (-?\d+\.\d+) -?\d+\.\d+", t)), key=lambda x: (x[1], x[0]))
    assert -5 <= v <= 300 and (dt.date.today() - dt.date(y, a, 1)).days < 120
    return {"deger": v, "ay": f"{y}-{a:02d}"}

def ufe():
    """Aylık Yİ-ÜFE değişimleri: yurt dışı hisse vergisinde alış bedeli, artış %10'u geçerse bununla büyütülür."""
    t = metin(TCMB + "Istatistikler/Enflasyon+Verileri/Uretici+Fiyatlari")
    o = {f"{y}-{a}": float(v) for a, y, v in re.findall(r"(\d\d)-(20\d\d) -?\d+\.\d+ (-?\d+\.\d+)", t) if int(y) >= dt.date.today().year - 3}
    assert len(o) >= 24 and all(-10 < v < 40 for v in o.values()); return o

def ppk():
    """Takvim tablosunda her satırın ilk günü faiz kararı; 5 iş günü sonraki gün özet, diğerleri raporlardır. Karar günleri özetlerinden tanınır."""
    t = metin(TCMB + "Duyurular/Takvim"); i = t.index("PARA POLİTİKASI KURULU TOPLANTILARI")
    d = [dt.date(int(y), AYLAR[a], int(g)) for g, a, y in re.findall(r"(\d{1,2}) (" + "|".join(AYLAR) + r") (20\d\d)", t[i:])]
    o = sorted({a.isoformat() for a, b in zip(d, d[1:]) if 4 <= (b - a).days <= 8 and a.weekday() < 5})
    assert 6 <= len(o) <= 20; return o

def fed():
    t = metin("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm"); o = []
    for y, b in re.findall(r"(20\d\d) FOMC Meetings (.*?)(?=20\d\d FOMC Meetings|Back to Top|$)", t):
        for a1, a2, g in re.findall(r"(" + "|".join(MONTHS) + r")(?:/(\w+))? \d{1,2}-(\d{1,2})", b.split("Note:")[0]):
            a2 = next((m for m in MONTHS if a2 and m.startswith(a2[:3])), a1)
            try: o.append(dt.date(int(y), MONTHS[a2], int(g)).isoformat())
            except ValueError: pass
    o = sorted({g for g in o if g >= dt.date.today().isoformat()}); assert 1 <= len(o) <= 20; return o

def bist():
    r = indir("https://www.kap.org.tr/tr/Endeksler", 2, 60).decode("utf-8", "ignore").replace('\\"', '"')
    b = next(m[1] for m in re.finditer(r'"code":"XU100","content":\[(.*?)\],"explanation"', r))
    o = dict(re.findall(r'"stockCode":"([A-Z0-9]{4,6})","title":"(.*?)"', b)); assert 95 <= len(o) <= 105
    return o

def kisa_ad(t):
    """KAP unvanını okunur kısa ada çevir: 'AKBANK T.A.Ş.' -> 'Akbank'."""
    t = re.split(r" (?:SANAY|TİCARET|A\.Ş|T\.A\.Ş|ANONİM|VE TİC|PAZARLAMA|İŞLETME|YATIRIM(?! HOLDİNG))", t)[0].strip(" ,")
    return " ".join(w if "." in w else w[0] + w[1:].replace("I", "ı").replace("İ", "i").lower() for w in t.split())[:28]

def ndx():
    """Temel liste 21 Aralık 2026 tarihli; sonraki giriş ve çıkışlar Vikipedi'deki değişiklik tablosundan uygulanır."""
    t = indir("https://en.wikipedia.org/wiki/Historical_components_of_the_Nasdaq-100", 2).decode("utf-8", "ignore"); l = list(S.NDX_TEMEL); d = []
    for satir in re.findall(r"<tr.*?</tr>", t, re.S):
        h = [re.sub(r"\[.*?\]", "", html.unescape(re.sub("<[^>]+>", "", c))).strip() for c in re.findall(r"<t[hd].*?</t[hd]>", satir, re.S)]
        d.append(h)
    gun = None; degisim = []
    for h in d:
        if h and re.fullmatch(r"\w+ \d{1,2}, 20\d\d", h[0]): gun = dt.datetime.strptime(h[0], "%B %d, %Y").date(); h = h[1:]
        elif gun is None: continue
        if len(h) >= 4: degisim.append((gun, h[0], h[2]))
    assert len(degisim) > 100
    for g, e, c in sorted(degisim):
        if dt.date(2026, 12, 21) < g <= dt.date.today():
            if c in l: l.remove(c)
            if re.fullmatch(r"[A-Z]{1,5}", e) and e not in l: l.append(e)
    assert 90 <= len(l) <= 112; return l

def tekno():
    """Yahoo'nun teknoloji ve çip taramaları: yeni giren şirketlerin alanı ve NASDAQ 100 dışındaki büyükler (60 milyar doların üstü)."""
    def al(ad): return json.loads(indir(f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={ad}&count=250", 2))["finance"]["result"][0]["quotes"]
    q = [x for x in al("ms_technology") if x.get("quoteType") == "EQUITY" and x["symbol"].isalpha() and x.get("exchange") in ("NMS", "NYQ", "NGM")]
    c = [x["symbol"] for x in al("semiconductors") if x["symbol"].isalpha()]; assert len(q) > 80 and len(c) > 20
    return {"hepsi": [x["symbol"] for x in q], "buyuk": [x["symbol"] for x in q if (x.get("marketCap") or 0) >= 6e10], "cip": c}

# ---- hisse senedi yoğun fonlar (TEFAS) ----
def tefas(yol, govde):
    for i in range(3):
        try:
            r = urllib.request.Request("https://www.tefas.gov.tr/api/funds/" + yol, json.dumps({"dil": "TR", **govde}).encode(),
                                       {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json", "Accept": "application/json"})
            with urllib.request.urlopen(r, timeout=40) as y: return json.loads(y.read()).get("resultList") or []
        except Exception as e:
            hata = e; time.sleep(25 if getattr(e, "code", 0) == 429 else 2)
    raise hata

def fon_fiyat(kod):
    s = pd.Series({a["tarih"]: a["fiyat"] for a in tefas("fonFiyatBilgiGetir", {"fonKodu": kod, "periyod": 60})}, dtype=float); s.index = pd.to_datetime(s.index)
    return s[s > 0].sort_index()

def fon():
    """5 fon: TEFAS'ta açık, 3 yıldan eski, serbest olmayan hisse yoğun fonların sakin yarısından son 12 ayda en iyiler, her kurucudan bir tane.
    Deneme (2023-2026): yılda %31, en kötü düşüş %22; en güçlü 10 hisse %15 ve %45. Kısa dönem; kapanan fonlar listede olmadığı için iyimser."""
    q = {"fonTipi": "YAT", "kurucuKodu": None, "sfonTurKod": None, "fonTurAciklama": None, "islem": 1, "fonTurKod": None, "fonGrubu": None,
         **{"donemGetiri" + x: "1" for x in ("1a", "3a", "6a", "1y", "yb", "3y", "5y")}, "basTarih": None, "bitTarih": None, "calismaTipi": 2, "getiriOrani": "1"}
    l = [x for x in tefas("fonGetiriBazliBilgiGetir", q) if "YOĞUN" in (x.get("fonUnvan") or "") and "SERBEST" not in x["fonUnvan"] and x.get("tefasDurum") and x.get("getiri3y") is not None and x.get("getiri1y") is not None]
    assert len(l) > 20; o = []
    for x in l:
        time.sleep(.7)
        try: s = fon_fiyat(x["fonKodu"])
        except Exception: continue
        r = s.pct_change()
        if len(s) < 700 or r.abs().max() > .2 or (pd.Timestamp.now() - s.index[-1]).days > 10: continue
        o.append((x["fonKodu"], x["fonUnvan"], float(r.tail(250).std()), float(s.iloc[-1] / s.iloc[-251] - 1)))
    assert len(o) > 15; orta = float(np.median([a[2] for a in o])); sec, kurucu = [], set()
    for k, ad, _, g in sorted((a for a in o if a[2] <= orta), key=lambda a: -a[3]):
        m = re.split(r" PORTFÖY| PYŞ", ad)[0]
        if m in kurucu: continue
        kurucu.add(m); sec.append({"kod": k, "ad": fon_ad(ad), "yil": round(g, 4)})
        if len(sec) == 5: break
    assert len(sec) >= 3; return sec

def fon_ad(t):
    t = re.sub(r"\(.*", "", t).replace(" PORTFÖY", "").replace(" PYŞ", "").replace("HİSSE SENEDİ", "HİSSE").strip()
    return " ".join(w[0] + w[1:].replace("I", "ı").replace("İ", "i").lower() for w in t.split()).replace("Bıst", "BIST")[:40]

def yenile(eski, aylik=("fon",)):
    """{kaynak: {"d": değer, "t": son başarılı gün}}. Fon taraması uzun sürdüğü için 30 günde bir yapılır."""
    bugun = dt.date.today(); o = dict(eski or {})
    for ad in ADLAR:
        e = o.get(ad)
        if ad in aylik and e and (bugun - dt.date.fromisoformat(e["t"])).days < 30: continue
        try: o[ad] = {"d": globals()[ad](), "t": bugun.isoformat()}
        except Exception as h: print("kaynak alınamadı:", ad, type(h).__name__, str(h)[:80], flush=True)
    return o

def eskiyen(k):
    """Uygulamada gösterilecek uyarı: uzun süredir yenilenemeyen kaynaklar."""
    bugun = dt.date.today()
    o = [{"ad": f"{VERGI['yil']} vergi dilimleri", "gun": None}] if bugun.year > VERGI["yil"] else []  # her yıl elle yenilenir
    return o + [{"ad": a, "gun": k[n]["t"] if n in k else None} for n, (a, g) in ADLAR.items() if n not in k or (bugun - dt.date.fromisoformat(k[n]["t"])).days > g]

def uygula(k):
    """Yeni listeleri semboller modülüne yerinde işler (diğer modüller aynı nesneleri kullanır)."""
    d = lambda n: k[n]["d"] if n in k else None
    if d("bist"):
        y = {c: S.BIST.get(c) or kisa_ad(t) for c, t in d("bist").items()}; S.BIST.clear(); S.BIST.update(y)
    if d("ndx"): S.NDX[:] = d("ndx")
    if d("tekno"):
        t = d("tekno"); S.TEKNO |= set(t["hepsi"]) & set(S.NDX); S.CIP |= set(t["cip"]); S.BUYUK |= set(t["buyuk"]) - set(S.YENILIK)
    S.TEKNO &= set(S.NDX); S.BUYUK -= set(S.NDX)
