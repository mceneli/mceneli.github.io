"""Karar kuralları. Ağ erişimi yok; hepsi verilen serilerden hesaplar, bu yüzden test edilebilir."""
import numpy as np, pandas as pd

def macd_histogram(kapanis):
    c = pd.Series(kapanis, dtype=float)
    d = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()
    return d - d.ewm(span=9, adjust=False).mean()

DERIN = -0.15  # kırmızı çubuğun fiyata oranı; 2015, 2019 ve 2022 diplerinde -0,21 ile -0,24 arasındaydı
def macd_durumlari(c, h):
    """Her ay için AL / TUT / SAT / HAZIRLAN / BEKLE. Alış: derin kırmızı ilk kez kısalınca ya da yeşile dönünce. Satış: yeniden uzayınca ya da kırmızıya dönünce."""
    cik, icinde, derin = [], False, 0.0
    for i in range(len(h)):
        o, o2 = (h[i - 1] if i else 0.0), (h[i - 2] if i > 1 else 0.0)
        derin = min(derin if o <= 0 else 0.0, h[i] / c[i]) if h[i] <= 0 else 0.0
        if i < 2: cik.append("BEKLE"); continue
        if icinde and h[i] <= 0 and (o > 0 or h[i] < o): icinde = False; cik.append("SAT")
        elif icinde: cik.append("TUT")
        elif (h[i] > 0 and o <= 0) or (h[i] <= 0 and h[i] > o and derin <= DERIN): icinde = True; cik.append("AL")
        elif h[i] <= 0 and h[i] > o > o2: cik.append("HAZIRLAN")
        else: cik.append("BEKLE")
    return cik

def macd_karari(mumlar):
    """Yalnız TAMAMLANMIŞ aylık mumlarla karar verir; süren ay ayrıca gösterilir."""
    c = np.array([m[1] for m in mumlar]); h = macd_histogram(c).values
    tam = [i for i, m in enumerate(mumlar) if m[2]]
    i = tam[-1]; son, onceki = h[i], h[i - 1]; karar = macd_durumlari(c[:i + 1], h[:i + 1])[-1]
    derinlik = 0.0
    if son <= 0 or onceki <= 0:
        j = i if son <= 0 else i - 1
        b = j
        while b > 0 and h[b - 1] <= 0: b -= 1
        derinlik = float((h[b:j + 1] / c[b:j + 1]).min() * 100)
    neden = {"AL": "Aylık MACD kırmızıdan yeşile döndü." if son > 0 else "Kırmızı çubuklar dip seviyesine indi ve kısalmaya başladı.",
             "TUT": "Aylık MACD yükseliyor." if son > onceki else "Aylık MACD hâlâ yeşil.",
             "SAT": "Aylık MACD yeşilden kırmızıya döndü." if onceki > 0 else "Kırmızı çubuklar yeniden uzamaya başladı.",
             "HAZIRLAN": "Kırmızı çubuklar iki aydır kısalıyor ama dip seviyesine inmemişti; yeşile dönerse AL.",
             "BEKLE": "Kırmızı çubuklar uzuyor, düşüş sürüyor." if son <= onceki and son <= 0 else "Kırmızı çubuk kısaldı ama dip seviyesine inmemişti." if son <= 0 else "Alış anı geçti, yeni dönüşü bekle."}[karar]
    son24 = range(max(0, len(c) - 24), len(c))
    return {"karar": karar, "neden": neden, "derinlik": round(derinlik, 1), "fiyat": float(c[-1]),
            "cubuklar": [{"ay": mumlar[k][0].strftime("%Y-%m"), "h": round(float(h[k]), 1), "tamam": bool(mumlar[k][2])} for k in son24]}

def zirveden(s): return float(s.iloc[-1] / s.max() - 1)

def ay_ort_ustunde(s, ay=10):
    m = s.resample("ME").last(); return bool(m.iloc[-1] > m.tail(ay).mean())

def bist_durumu(xu, kur):
    usd = (xu / kur.reindex(xu.index, method="ffill")).dropna()
    m = usd.resample("ME").last(); ort5 = float(m.tail(60).mean())
    return {"usd": float(usd.iloc[-1]), "ort5_fark": float(usd.iloc[-1] / ort5 - 1), "zirve_usd": zirveden(usd),
            "zirve_tl": zirveden(xu), "ucuz": bool(usd.iloc[-1] < ort5), "yukseliyor": ay_ort_ustunde(xu)}

INDIRIM = 20  # NASDAQ yükselirken fondan eklenen puan; toplam ABD payı %50'yi geçmez
def alim_zamani(ndx):
    """Düşüş durdu mu? Yükselen trend (200 gün, %2 bant) VE sakin piyasa (21 günlük oynaklık 25 altına inince açılır, 30 üstünde kapanır)."""
    ort = ndx.rolling(200).mean(); oy = ndx.pct_change().rolling(21).std() * 252 ** .5 * 100
    trend = sakin = False; cik = []
    for f, o, v in zip(ndx, ort, oy):
        if o == o: trend = True if f > o * 1.02 else False if f < o * .98 else trend
        if v == v: sakin = True if v < 25 else False if v > 30 else sakin
        cik.append(trend and sakin)
    d = {"acik": bool(cik[-1]), "trend": bool(trend), "sakin": bool(sakin), "fark": round(float(ndx.iloc[-1] / ort.iloc[-1] - 1), 4), "oynak": round(float(oy.iloc[-1]), 1)}
    if d["acik"]: d["neden"] = "NASDAQ 200 günlük ortalamasının üstünde ve piyasa sakin."
    elif not trend and not sakin: d["neden"] = "NASDAQ yükseliş trendinde değil ve piyasa çok dalgalı."
    elif not trend: d["neden"] = "NASDAQ yükseliş trendinde değil."
    else: d["neden"] = "Trend yukarı ama piyasa çok dalgalı."
    return d, pd.Series(cik, ndx.index)

def dagilim(temel, ndx_acik, altin_guclu, bist, btc, eth_yok=None, faiz=36., enflasyon=31., savas=False, secim=False, ndx_pahali=False, altin_dondu=False):
    """Hedef yüzdeler ve her değişikliğin nedeni. Değişiklikler para piyasası fonundan karşılanır."""
    w = dict(temel); n = []
    def kaydir(k, puan, neden):
        puan = min(puan, w["FON"]); w[k] += puan; w["FON"] -= puan
        if puan: n.append({"varlik": k, "puan": puan, "neden": neden})
    if ndx_acik: kaydir("NDX", INDIRIM, "NASDAQ yükselişte ve piyasa sakin; fonda bekleyen para hisseye geçti.")
    if btc in ("AL", "TUT"): kaydir("BTC", 5, "Aylık MACD alış döneminde.")
    if altin_guclu and not altin_dondu: kaydir("GOLD", 10, "Altın 10 aylık ortalamasının üstünde.")
    if faiz < enflasyon and not altin_dondu: kaydir("GOLD", 10, "Faiz enflasyonun altında; fon para kaybettirir.")
    if bist["ucuz"] and bist["yukseliyor"]: kaydir("XU", 5, "BIST dolar bazında ucuz ve yükselişte.")
    if secim: kaydir("XU", 5, "Seçime 1 yıldan az kaldı.")
    if savas: kaydir("GOLD", 5, "Yeni ve büyük bir savaş haberi var.")
    # Çok yükseleni sat: kârı başka yere taşı
    def sat(k, hedef, puan, neden):
        puan = min(puan, w[k]); w[k] -= puan; w[hedef] += puan; n.append({"varlik": k, "puan": -puan, "neden": neden})
    if altin_dondu: sat("GOLD", "FON", 15, "Altın çok yükselmişti ve düşmeye başladı; kârı al, para fonda beklesin.")
    elif ndx_pahali: sat("NDX", "GOLD", 10, "NASDAQ 3 yıllık ortalamasının çok üstünde; kârın bir kısmını altına geçir.")
    return w, n

def uc_yil_farki(s):
    """Ay sonu fiyatının 36 aylık ortalamaya uzaklığı."""
    m = s.resample("ME").last(); return float(m.iloc[-1] / m.tail(36).mean() - 1)

def hisse_onerileri(P, adet=5):
    """Son 1 ayı atlayarak 12 aylık yükselişi en güçlü hisseler (geçmiş denemede en iyi sonuç veren ölçü)."""
    P = P.ffill(limit=5); r = P.pct_change(fill_method=None)
    temiz = P.columns[(P.notna().tail(253).sum() >= 250) & (r.tail(252).abs().max() < 0.35)]
    P = P[temiz]
    if len(P) < 253: return []
    g = (P.iloc[-22] / P.iloc[-253] - 1).sort_values(ascending=False).head(adet)
    return [{"kod": k, "yil": round(float(v), 4), "ay": round(float(P[k].iloc[-1] / P[k].iloc[-22] - 1), 4),
             "zirve": round(float(P[k].iloc[-1] / P[k].tail(252).max() - 1), 4)} for k, v in g.items()]

def olagandisi(P, esik=3.0, en_az=0.05):
    """Günlük hareketi kendi normalinin (60 günlük sapma) en az 3 katı olan hisseler."""
    cik = []
    for k in P:
        s = P[k].dropna()
        if len(s) < 62 or s.index[-1] != P.index[-1]: continue
        r = s.pct_change(); sd = float(r.iloc[-61:-1].std()); g = float(r.iloc[-1])
        if sd > 0 and abs(g) >= max(esik * sd, en_az) and abs(g) < 0.5:
            cik.append({"kod": k, "gun": round(g, 4), "normal": round(sd, 4)})
    return sorted(cik, key=lambda a: -abs(a["gun"]))

def _toparlandi(s):
    """Düşüş durdu mu: fiyat 20 günlük ortalamanın üstünde ve son 1 ay artıda."""
    return bool(s.iloc[-1] > s.tail(20).mean() and s.iloc[-1] > s.iloc[-22])

DONEM = (("gun", 1), ("hafta", 5), ("ay", 21), ("yil", 252), ("yil3", 756), ("yil5", 1260))
def getiriler(s):
    """Son gün, hafta, ay, 1, 3 ve 5 yıl getirisi; geçmişi yetmeyen dönem None."""
    return [round(float(s.iloc[-1] / s.iloc[-1 - n] - 1), 4) if len(s) > n else None for _, n in DONEM]

def gucluler(P, ndx, adet=6):
    """1, 3 ve 5 yılın hepsinde güçlü, 1 ve 3 yılda NASDAQ 100'ü geçen hisseler. Son gün, hafta veya ayda düşenler önce gelir."""
    cik = []; ng = getiriler(ndx)
    for k in P:
        s = P[k].dropna()
        if len(s) <= 756 or s.index[-1] != P.index[-1]: continue
        g = getiriler(s); _, _, _, y1, y3, y5 = g
        if y1 < max(.2, ng[3]) or y3 < max(.5, ng[4]) or (y5 is not None and y5 < 1): continue
        dus = [(ad, x) for ad, x, e in (("bugün", g[0], -.03), ("bu hafta", g[1], -.04), ("bu ay", g[2], -.05)) if x <= e]
        en = min(dus, key=lambda a: a[1]) if dus else None
        cik.append({"kod": k, "g": g, "zirve": round(float(s.iloc[-1] / s.tail(252).max() - 1), 4), "dusus": list(en) if en else None,
                    "karar": "AL" if en and s.iloc[-1] > s.tail(200).mean() else "BEKLE"})
    return sorted(cik, key=lambda a: (a["karar"] != "AL", a["dusus"] is None, -a["g"][3]))[:adet]

def sektor_sinirla(l, adet, teknoloji="Teknoloji", tek_sinir=4, sinir=2):
    """Sıralı listeden en çok 4 teknoloji, diğer her sektörden en çok 2 hisse. Denemede kazanç aynı kaldı, son yıllardaki en kötü düşüş azaldı."""
    say, o = {}, []
    for a in l:
        s = a["sektor"]
        if say.get(s, 0) < (tek_sinir if s == teknoloji else sinir): o.append(a); say[s] = say.get(s, 0) + 1
        if len(o) == adet: break
    return o

def agirlik(yil, tavan=.20, taban=.07):
    """Hisse payları 1 yıllık getiriyle orantılı; tek hisse sepetin %20'sini geçmez (az hissede sınır gevşer)."""
    n = len(yil)
    if not n: return []
    var = sorted(x for x in yil if x is not None); orta = var[len(var) // 4] if var else 1.  # geçmişi olmayan yeni şirkete düşük pay
    w = np.array([max(.01, orta if x is None else x) for x in yil], float); w /= w.sum(); tavan, taban = max(tavan, 1.4 / n), min(taban, .5 / n)
    for _ in range(50): w = np.clip(w, taban, tavan); w /= w.sum()
    return [round(float(x), 4) for x in w]

def yenilikciler(P, adet=6):
    """Küçük yenilikçilerde yalnız yükselişe geçenler AL alır; sıralama son 3 aylık güce göredir."""
    cik = []
    for k in P:
        s = P[k].dropna()
        if len(s) < 64 or s.index[-1] != P.index[-1]: continue
        cik.append({"kod": k, "g": getiriler(s), "ay3": round(float(s.iloc[-1] / s.iloc[-64] - 1), 4), "ay": round(float(s.iloc[-1] / s.iloc[-22] - 1), 4),
                    "zirve": round(float(s.iloc[-1] / s.tail(252).max() - 1), 4), "oynak": round(float(s.pct_change().tail(60).std()), 4),
                    "karar": "AL" if _toparlandi(s) and s.iloc[-1] > s.tail(50).mean() else "BEKLE"})
    return sorted(cik, key=lambda a: (a["karar"] != "AL", -a["ay3"]))[:adet]

def yildizlar(P, ndx, adet=6):
    """Palantir gibi: NASDAQ 100'ü 3 ve 6 ayda geçen, 50 günlük ortalamasının üstündeki hisseler. Yeni halka arzda yalnız 3 ay aranır."""
    cik = []
    for k in P:
        s = P[k].dropna()
        if len(s) < 64 or s.index[-1] != P.index[-1]: continue
        x = ndx.reindex(s.index, method="ffill")
        g = lambda n: float((s.iloc[-1] / s.iloc[-1 - n]) / (x.iloc[-1] / x.iloc[-1 - n]) - 1)
        if len(s) > 252 and (s.iloc[-1] <= s.iloc[-253] or g(252) <= 0) or len(s) > 756 and s.iloc[-1] <= s.iloc[-757] or len(s) > 1260 and s.iloc[-1] <= s.iloc[-1261]: continue  # 1, 3, 5 yılda kaybettireni alma
        if g(63) <= 0 or (len(s) > 126 and g(126) <= 0) or s.iloc[-1] <= s.tail(50).mean(): continue
        cik.append({"kod": k, "g": getiriler(s), "fark3": round(g(63), 4), "zirve": round(float(s.iloc[-1] / s.tail(252).max() - 1), 4), "yeni": len(s) < 252, "karar": "AL"})
    return sorted(cik, key=lambda a: -a["fark3"])[:adet]
