"""Günlük çalışma: veriyi indir, tahmini ve kararı hesapla, çıktı klasörüne yaz, bildirim gönder."""
import sys, os, json, datetime as dt, urllib.request, pathlib
import numpy as np, pandas as pd
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import veri, model, kurallar, haber, olaylar, kaynak
from semboller import BIST, NDX, CIMENTO, TEKNO, CIP, YENILIK, KAT2, BUYUK, KUANTUM, ABD

KLASOR = pathlib.Path(__file__).parent
AY = json.loads((KLASOR / "ayarlar.json").read_text("utf-8"))
AD = {"NDX": "NASDAQ 100", "XU": "BIST 100", "GOLD": "Altın", "FON": "Para piyasası fonu", "BTC": "Bitcoin"}

def kapanmis(s, kapanis_utc):
    """Henüz kapanmamış bugünkü barı at."""
    simdi = dt.datetime.now(dt.timezone.utc)
    return s[:-1] if s.index[-1].date() == simdi.date() and simdi.hour < kapanis_utc else s

def deprem():
    """USGS: son 14 günde Türkiye ve çevresinde 6,5 ve üzeri."""
    b = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=14)).strftime("%Y-%m-%d")
    u = ("https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&minmagnitude=6.5&minlatitude=35.5&maxlatitude=42.5"
         f"&minlongitude=25.5&maxlongitude=45&starttime={b}")
    try: return [{"yer": f["properties"]["place"], "buyukluk": f["properties"]["mag"], "ms": f["properties"]["time"], "id": f["id"]} for f in json.loads(veri.indir(u, 2))["features"]]
    except Exception as e: print("deprem verisi yok:", e); return []

PETROL = ["XOM", "CVX", "COP", "OXY"]
def vurkac(eski, yorum, dep):
    """Vur-kaç olayları (seçenek; cüzdanda kapalı başlar). Petrol bölgesinde yeni büyük saldırı: büyük petrol hisseleri. Türkiye'de 6,8 ve üzeri deprem: çimento.
    Aynı tür petrol olayı 30 günde bir kez sayılır. Alım ve satım kararını cuzdan.js verir."""
    simdi = dt.datetime.now(dt.timezone.utc).timestamp() // 60; o = [a for a in eski or [] if simdi - a["dk"] < 30 * 1440]
    p = (yorum or {}).get("petrol")
    if p and not any(a["tur"] == "petrol" for a in o):
        t = int(dt.datetime.fromisoformat(p["zaman"]).timestamp() // 60)
        o.append({"id": f"p{t}", "tur": "petrol", "dk": t, "ad": p["ozet"] or p["baslik"], "url": p["url"], "liste": ["N:" + k for k in PETROL]})
    for d in dep:
        if d["buyukluk"] >= 6.8 and d["yer"].endswith(("Turkey", "Türkiye", "Turkiye")) and not any(a["id"] == d["id"] for a in o):
            o.append({"id": d["id"], "tur": "deprem", "dk": int(d["ms"] // 60000), "ad": f"Türkiye'de {d['buyukluk']} büyüklüğünde deprem".replace(".", ","), "url": "", "liste": ["B:" + k for k in CIMENTO]})
    return o

def fon_endeksi(gunler, fon=None, onceki=None):
    """Para piyasası fonunun liradaki değeri, kazançtan %17,5 kesinti düşülmüş. Gerçek fon fiyatından, alınamazsa politika faizinden hesaplanır.
    Cüzdandaki fon adetleri bozulmasın diye düzey, önceki çalışmanın aynı gündeki düzeyine bağlanır."""
    if fon is not None: s = (1 + fon.pct_change().fillna(0) * AY["fon_net_orani"]).cumprod().reindex(gunler, method="ffill").bfill()
    else: s = pd.Series(np.power(1 + AY["politika_faizi"] / 100 * AY["fon_net_orani"] / 365, (gunler - gunler[0]).days.values), gunler)
    s = 100 * s / s.iloc[0]; o = onceki or {}
    for g, f, t in reversed(list(zip(o.get("gunler", []), o.get("s", {}).get("FON", []), o.get("s", {}).get("TRY", [])))[:-10]):
        if f and t and pd.Timestamp(g) in s.index: return s * (f * t / s[pd.Timestamp(g)])
    return s

ENDEKS_FON = "DZE"  # BIST 100 endeksini izleyen TEFAS fonu: endeks doğrudan alınamadığı için küçük cüzdanda bu alınır
def fon_oku(kod, dosya):
    """Fonun günlük fiyatı; TEFAS'a ulaşılamazsa son başarılı çalışmada saklanan fiyatlar (en çok 30 gün eski)."""
    try: return kaynak.fon_fiyat(kod)
    except Exception as e:
        x = max(oku(dosya, []), oku(pathlib.Path(__file__).with_name("tohum") / f"B_{kod}.json", []), key=lambda l: (len(l) >= 200, l[-1][0] if l else 0)); s = pd.Series({pd.Timestamp(m * 60, unit="s").normalize(): v for m, v in x}, dtype=float).sort_index()
        if len(s) < 200 or (pd.Timestamp.now() - s.index[-1]).days > 30: raise
        print("fon fiyatı saklanandan alındı:", kod, type(e).__name__, s.index[-1].date()); return s

def oku(p, yoksa):
    try: return json.loads(p.read_text("utf-8"))
    except Exception: return yoksa

def puanla(kayitlar, ndx):
    """Vadesi dolan canlı tahminleri gerçek sonuçla karşılaştır."""
    o = {}
    for v, h in model.VADELER.items():
        d = n = t = 0
        for k in kayitlar:
            i = ndx.index.searchsorted(pd.Timestamp(k["gun"]))
            if i + h >= len(ndx): continue
            y = ndx.iloc[i + h] > ndx.iloc[i]; n += 1; d += (k["p"][v] > 0.5) == y; t += bool(y)
        o[v] = {"n": n, "isabet": d / n if n else None, "hep_yukselir": t / n if n else None}
    return o

def bildir(baslik, metin):
    konu = os.environ.get("NTFY_TOPIC", "").strip()
    if not konu: print("bildirim kanalı yok"); return
    g = json.dumps({"topic": konu, "title": baslik, "message": metin, "click": AY["sayfa"]}).encode()
    try: urllib.request.urlopen(urllib.request.Request("https://ntfy.sh/", g, {"Content-Type": "application/json"}), timeout=20).read()
    except Exception as e: print("bildirim hatası:", type(e).__name__, getattr(e, "code", ""))

def main(cikti):
    cikti = pathlib.Path(cikti); cikti.mkdir(parents=True, exist_ok=True)
    onceki = oku(cikti / "veri.json", {}); kayit = oku(cikti / "gecmis.json", [])
    # Faiz, enflasyon, hisse listeleri, fonlar ve takvim kendiliğinden yenilenir; alınamayan son geçerli değerde kalır.
    KY = kaynak.yenile(oku(cikti / "kaynak.json", {})); kaynak.uygula(KY)
    if "faiz" in KY: AY["politika_faizi"] = KY["faiz"]["d"]["deger"]
    if "tufe" in KY: AY["yillik_enflasyon"] = KY["tufe"]["d"]["deger"]
    if "faiz" in KY and "tufe" in KY: AY["ayar_tarihi"] = min(KY["faiz"]["t"], KY["tufe"]["t"])
    ndx = kapanmis(veri.yahoo("^NDX"), 21); vix, tnx, irx = (veri.yahoo(s) for s in ("^VIX", "^TNX", "^IRX"))
    xu = kapanmis(veri.yahoo("XU100.IS"), 16); altin = veri.yahoo("GC=F"); kur = veri.yahoo("TRY=X")
    btcg, ethg = veri.yahoo("BTC-USD", 5.2), veri.yahoo("ETH-USD", 5.2)
    btc, eth = (kurallar.macd_karari(veri.aylik_kripto(c)) for c in ("BTC_USDT", "ETH_USDT"))
    bh = veri.toplu([k + ".IS" for k in sorted(set(BIST) | set(CIMENTO))], 5.2); nh = veri.toplu(NDX, 5.2)
    kesif = veri.kesif(); yh = veri.toplu(sorted((set(YENILIK) | set(kesif) | BUYUK | set(KUANTUM) | set(ABD) | set(PETROL)) - set(NDX)), 5.2)
    dar = set(YENILIK) | set(kesif) | BUYUK | set(KUANTUM) | set(PETROL)  # fiyatı her zaman sayfaya giden hisseler; kalan ABD hisselerinden büyükler ve seçilenler eklenir
    if len(bh) < 60 or len(nh) < 60: raise SystemExit(f"eksik hisse verisi: BIST {len(bh)}, NASDAQ {len(nh)}")
    B = pd.DataFrame({k[:-3]: kapanmis(s, 16) for k, s in bh.items()}).sort_index(); N, Y = (pd.DataFrame({k: kapanmis(s, 21) for k, s in h.items()}).sort_index() for h in (nh, yh))
    kh = veri.toplu(sorted(KAT2.values()), 5.2); K2 = pd.DataFrame({k: kapanmis(s, 21) for k, s in kh.items()}).sort_index()
    FN = {}; FAD = {}  # hisse yoğun fonlar: seçilenler ve son bir yılda seçilmiş olanlar (cüzdanda kalmış olabilir)
    # Listeden çıkan hisseler cüzdanda kalmış olabilir: önerilmez ama fiyatları 400 gün daha alınır.
    eski_fon = onceki.get("fonlar", {}); bg = dt.date.today(); gor = KY.setdefault("gorulen", {})
    for k in oku(cikti / "fiyat.json", {}).get("s", {}):
        if k[1:2] == ":" and k[2:] not in eski_fon and k[2:] not in KAT2.values(): gor.setdefault(k, bg.isoformat())
    gor |= {"N:" + k: bg.isoformat() for k in [*N, *(a for a in Y if a in dar)]} | {"B:" + k: bg.isoformat() for k in B}
    for k in [k for k, g in gor.items() if (bg - dt.date.fromisoformat(g)).days > 400]: del gor[k]
    es = veri.toplu(sorted({"QQQ"} | {k[2:] for k in gor if k[0] == "N" and k[2:] not in N and k[2:] not in Y and k[2:] not in K2}), 5.2); eb = veri.toplu(sorted(k[2:] + ".IS" for k in gor if k[0] == "B" and k[2:] not in B), 5.2)
    K2 = pd.concat([K2] + [kapanmis(s, 21).rename(k) for k, s in es.items()], axis=1).sort_index(); EB = {k[:-3]: kapanmis(s, 16) for k, s in eb.items()}; EAD = {k[:-3]: s.attrs["ad"][:28] for k, s in eb.items()}
    secili = (KY.get("fon") or {"d": []})["d"]
    for a in [{"kod": ENDEKS_FON, "ad": f"BIST 100 endeks fonu ({ENDEKS_FON})"}] + secili + [{"kod": k, "ad": v} for k, v in eski_fon.items() if k != ENDEKS_FON and k not in {x["kod"] for x in secili}][:15]:
        try: FN[a["kod"]] = fon_oku(a["kod"], cikti / f"b/B_{a['kod']}.json"); FAD[a["kod"]] = a["ad"]
        except Exception as e: print("fon fiyatı alınamadı:", a["kod"], type(e).__name__)
    FN = {k: s for k, s in FN.items() if len(s) > 200}; secili = [a["kod"] for a in secili if a["kod"] in FN]
    PF = None; pf = (KY.get("ppf") or {"d": None})["d"]
    try: PF = fon_oku(pf["kod"], cikti / "b/FON.json") if pf else None
    except Exception as e: print("para piyasası fonu fiyatı alınamadı:", type(e).__name__)
    ABD_AD = {k: s.attrs["ad"].split(",")[0].replace(" Inc.", "").replace(" Corporation", "").replace(" Holdings", "")[:28] for h in (es, nh, yh) for k, s in h.items()} | {"SPCX": "SpaceX", "IBM": "IBM", "GOOGL": "Google (Alphabet)", "TSM": "TSMC"}
    son2 = N.index[-1]  # fiyatı güncel olmayan (kapanmış olabilecek) 2x fonlar listeye girmez
    kat2 = {("NDX" if a == "NDX" else "N:" + a): "N:" + f for a, f in KAT2.items() if f in K2 and K2[f].last_valid_index() == son2 and (a == "NDX" or a in N or a in Y)}
    ABD_AD["QQQ"] = "NASDAQ 100 fonu (QQQ)"
    ABD_AD |= {f: f"{'NASDAQ 100' if a == 'NDX' else ABD_AD.get(a, a)} 2x" for a, f in KAT2.items()}

    X = model.ozellikler(ndx, vix, tnx, irx); p, sinav = {}, {}
    for v, h in model.VADELER.items():
        y = model.hedef(ndx, h).reindex(X.index).values[:len(X) - h]
        t = model.gecmis_sinav(ndx, X, h)
        mb, tb = ((t.p - t.y) ** 2).mean(), ((t.taban - t.y) ** 2).mean()
        # Model geçmişte düz ortalamayı geçemediyse ortalamayı kullan.
        p[v] = float(model.olasilik(X.values[:len(X) - h], y, X.values[-1:])[0]) if mb < tb else float(y.mean())
        sinav[v] = {"model": bool(mb < tb), "isabet": float(((t.p > .5) == t.y).mean()) if mb < tb else float(t.y.mean()), "hep_yukselir": float(t.y.mean()), "gun": len(t)}

    # NYSE dahil bütün ABD hisseleri taranır; güçlüler 50 milyar doların üstündekilerden seçilir (denemede 10 milyarın üstündeki hepsinden daha iyiydi).
    sektor = lambda k: ABD[k][0] if k in ABD else "Teknoloji" if k in TEKNO | BUYUK else "Diğer"
    BT = pd.concat([N, Y[[k for k in Y if k in BUYUK or ABD.get(k, ("", 0))[1] >= 50]]], axis=1)
    guclu = [{**a, "ad": ABD_AD[a["kod"]], "sektor": sektor(a["kod"]), "alan": "Çip ve donanım" if a["kod"] in CIP else sektor(a["kod"])} for a in kurallar.gucluler(BT, ndx, 99)]
    guclu_karar = {a["kod"]: a["karar"] for a in guclu}; tum_guclu = set(guclu_karar); guclu = kurallar.sektor_sinirla(guclu, 10)
    yenilik = [{**a, "ad": ABD_AD[a["kod"]], "alan": YENILIK.get(a["kod"], "Yeni keşif")} for a in kurallar.yenilikciler(Y[[k for k in Y if k in YENILIK or k not in BUYUK and kesif.get(k, 9e9) <= 8e9]], 12)] if len(Y.columns) else []
    # Büyüme taramasından geçenler + 5 yıldan yeni NASDAQ 100 teknoloji hisseleri (SpaceX, Arm gibi); 600 milyar doların üstü artık "yeni" sayılmaz.
    T = pd.concat([N[[k for k in N if kesif.get(k, 0) < 6e11 and (k in kesif or (k in TEKNO | {"SPCX", "ARM", "APP"} and N[k].count() < 1200))]], Y[[k for k in Y if k in kesif and kesif[k] < 6e11]]], axis=1)
    yildiz = [{**a, "ad": ABD_AD[a["kod"]], "alan": "Hızlı büyüyor" if a["kod"] in kesif else "Yeni şirket"} for a in kurallar.yildizlar(T, ndx, 14) if a["kod"] not in {b["kod"] for b in guclu}][:6]
    yenilik = [a for a in yenilik if a["kod"] not in {b["kod"] for b in yildiz}][:6]
    kk = {a["kod"]: a["karar"] for a in kurallar.yenilikciler(Y[[k for k in Y if k in KUANTUM and k not in BUYUK]], 20)} | guclu_karar
    kuantum = [{"kod": k, "ad": ABD_AD[k], "alan": "Büyük şirket" if k not in YENILIK else "Yüksek risk", "karar": kk.get(k, "BEKLE")} for k in KUANTUM if k in N or k in Y]
    bas = haber.basliklar(); yorum, gdurum = haber.yorumla(bas, haber.hisse_basliklari(guclu + yenilik + yildiz) if os.environ.get("GEMINI_API_KEY") else None)
    for a in guclu + yenilik + yildiz:
        y = (yorum or {}).get("hisseler", {}).get(a["kod"])
        if y:
            a["haber"] = y["neden"]
            if y["bozulma"]: a["karar"] = "UZAK DUR"
    # Hisse sayısı sabit değil: AL veren her güçlü ve hızlı büyüyen hisse, en çok 8 (denemede 5'ten sonrası kazancı ve riski değiştirmedi; cuzdan.js küçük cüzdanda azaltır).
    # 5'ten az AL varsa kalanı düşüş beklenmeden en güçlülerden tamamlanır (düşüşü beklemek denemede fark yaratmadı). + küçük payla farklı alanlardan 2 yenilikçi.
    # BIST'te en güçlü 10 (denemede 5 yerine 10 hisse aynı kazançla en kötü düşüşü %57'den %45'e indirdi).
    taranan = len(N.columns) + len(Y.columns)
    sec = lambda l, n, haric=(): [a for a in l if a["karar"] == "AL" and a["kod"] not in haric][:n]
    s2 = sec(guclu, 8); s1 = sec(yildiz, 8 - len(s2)); s3 = []
    s2 += [a for a in guclu if a["karar"] == "BEKLE"][:max(0, 5 - len(s2) - len(s1))]
    for a in sec(yenilik, 12, {a["kod"] for a in s1 + s2}):
        if len(s3) < 2 and a["alan"] not in {b["alan"] for b in s3}: s3.append(a)
    pay = dict(zip([a["kod"] for a in s2 + s1], kurallar.agirlik([a["g"][3] for a in s2 + s1])))  # 1 yılda daha güçlü olana daha çok
    oneri_genis = kurallar.hisse_onerileri(B[[k for k in BIST if k in B]], 20)
    sepet = {"NDX": [{"k": "N:" + a["kod"], "w": round(pay[a["kod"]] * (1 - 0.05 * len(s3)), 4), "n": "Hızlı büyüyor" if a in s1 else "Uzun vadede en güçlülerden" if a["karar"] != "AL" else "1, 3, 5 yılda güçlü, şimdi düşmüş" if a["g"][5] is not None else "1 ve 3 yılda güçlü, şimdi düşmüş"} for a in s2 + s1]
                    + [{"k": "N:" + a["kod"], "w": 0.05, "y": 1, "n": "Yenilikçi, yüksek risk"} for a in s3],
             "XU": [{"k": "B:" + a["kod"], "w": 0.1, "n": "12 aydır en güçlülerden"} for a in oneri_genis[:10]],
             "XUF": [{"k": "B:" + k, "w": round(1 / len(secili), 4), "n": "Hisse yoğun fon"} for k in secili] if len(secili) >= 3 else []}
    # Satılan hissenin yerine sıradaki aday
    var = {a["kod"] for a in s1 + s2 + s3}
    yedek = {"NDX": ["N:" + a["kod"] for a in sec(guclu + yildiz, 20, var)], "XU": ["B:" + a["kod"] for a in oneri_genis[10:]]}
    kal, _ = kurallar.alim_zamani(ndx)
    Y = Y[[k for k in Y if k in dar or k in tum_guclu or ABD.get(k, ("", 0))[1] >= 50 or "N:" + k in gor]]; gor |= {"N:" + k: bg.isoformat() for k in Y if k in dar or k in tum_guclu}
    getiri = {on + k: kurallar.getiriler(d[k].dropna()) for on, d in (("N:", N), ("N:", Y), ("N:", K2), ("B:", B)) for k in d if d[k].count() > 5} | {"B:" + k: kurallar.getiriler(s) for k, s in (FN | EB).items()}
    for q in kuantum:
        if any(a["kod"] == q["kod"] and a["karar"] == "UZAK DUR" for a in guclu + yenilik + yildiz): q["karar"] = "UZAK DUR"
    uzak = {a["kod"] for a in guclu + yenilik + yildiz if a["karar"] == "UZAK DUR"}
    genis = [{"kod": k} for k in sorted(tum_guclu)] + kurallar.yildizlar(T, ndx, 15) + kurallar.yenilikciler(Y[[k for k in Y if k in YENILIK or k not in BUYUK and kesif.get(k, 9e9) <= 8e9]], 15)
    kalir = ["N:" + k for k in sorted({a["kod"] for a in genis} - uzak)] + ["B:" + a["kod"] for a in oneri_genis] + ["B:" + k for k in secili]
    ek = (yorum or {}).get("genel", {}).get("NDX", 0)
    ham = dict(p)
    for v, k in (("gun", .01), ("hafta", .01), ("ay", .0075)): p[v] = min(.9, max(.1, p[v] + k * ek))

    bd = kurallar.bist_durumu(xu, kur); az = float(altin.iloc[-1] / altin.max() - 1); ag = kurallar.ay_ort_ustunde(altin)
    nz = kurallar.zirveden(ndx)
    w, neden = kurallar.dagilim(AY["temel_dagilim"], kal["acik"], ag, bd, btc["karar"], faiz=AY["politika_faizi"],
                                enflasyon=AY["yillik_enflasyon"],
                                ndx_pahali=kurallar.uc_yil_farki(ndx) > .30, altin_dondu=kurallar.uc_yil_farki(altin) > .20 and not ag)
    dep = deprem()
    hareket = [{**a, "ad": BIST.get(a["kod"], a["kod"]), "borsa": "BIST"} for a in kurallar.olagandisi(B)] + \
              [{**a, "ad": ABD_AD[a["kod"]], "borsa": "NASDAQ"} for a in kurallar.olagandisi(N) + kurallar.olagandisi(Y[[k for k in Y if k in dar or k in tum_guclu]])]
    oneri = [{**a, "ad": BIST[a["kod"]]} for a in oneri_genis[:10]]

    gun = ndx.index[-1].strftime("%Y-%m-%d")
    kayit = [k for k in kayit if k["gun"] != gun] + [{"gun": gun, "p": {k: round(v, 4) for k, v in p.items()}, "w": w}]
    simdi = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")

    # Uyarılar: karar değişiklikleri (son 30 kayıt saklanır)
    uy = onceki.get("uyarilar", []); yeni = []
    ow = onceki.get("dagilim", {}).get("hedef", {})
    yeniden = bool(ow) and onceki["dagilim"].get("temel") != AY["temel_dagilim"]
    if yeniden: yeni.append({"baslik": "Dağılım kuralları yenilendi", "etiket": "DİKKAT", "metin": " · ".join(f"{AD[k]} %{v}" for k, v in w.items() if v)})
    alim_degisti = "alim" in onceki and onceki["alim"]["acik"] != kal["acik"]
    for k in w:
        if not yeniden and k in ow and ow[k] != w[k] and not (alim_degisti and k in ("NDX", "FON")):
            yeni.append({"baslik": f"{AD[k]}: %{ow[k]} yerine %{w[k]}", "etiket": "ARTIR" if w[k] > ow[k] else "AZALT",
                         "metin": next((n["neden"] for n in neden if n["varlik"] == k), "Önceki artış nedeni ortadan kalktı ya da pay başka varlığa geçti.")})
    for ad, yk, d in (("Bitcoin", "btc", btc), ("Ethereum", "eth", eth)):
        e = onceki.get(yk, {}).get("karar")
        if e and e != d["karar"]: yeni.append({"baslik": f"{ad}: {e} yerine {d['karar']}", "etiket": d["karar"], "metin": d["neden"]})
    if onceki.get("bist") and onceki["bist"]["yukseliyor"] != bd["yukseliyor"]:
        yeni.append({"baslik": "BIST yükselişe geçti" if bd["yukseliyor"] else "BIST yükselişi bitti", "etiket": "HİSSELERE BAK" if bd["yukseliyor"] else "DİKKAT",
                     "metin": "Hızlı yükselebilecek hisseler Tahmin sayfasında." if bd["yukseliyor"] else "Hisse önerileri durdu."})
    if alim_degisti:
        yeni.append({"baslik": "NASDAQ'a fondan ekle" if kal["acik"] else "NASDAQ payını azalt", "etiket": "AL" if kal["acik"] else "AZALT", "metin": kal["neden"]})
    if dep and not onceki.get("deprem"):
        yeni.append({"baslik": "Büyük deprem: çimento hisselerine bak", "etiket": "DİKKAT", "metin": "2023 depreminden sonraki hafta çimento hisseleri ortalama %33 yükseldi, üç ayda çoğunu geri verdi."})
    uy = ([{**u, "zaman": simdi} for u in yeni] + uy)[:30]

    bil = olaylar.bilanco(onceki.get("bilanco"), set(N) | set(Y) | set(olaylar.DEVLER))
    # Ankete göre 1 yıllık dolar/TL artışı: beklenti, anketin yapıldığı günlerdeki (ayın ilk yarısı) ortalama kura bölünür. Eskiyse kullanılmaz, uygulama enflasyon farkına döner.
    ka = KY.get("kuranket", {}).get("d"); kur_anket = None
    if ka and (pd.Timestamp.now() - pd.Timestamp(ka["ay"] + "-01")).days < 110:
        o = kur[(kur.index >= ka["ay"] + "-01") & (kur.index <= ka["ay"] + "-17")]
        if len(o) > 5 and -.1 < ka["deger"] / o.mean() - 1 < 2: kur_anket = {"artis": float(ka["deger"] / o.mean() - 1), **ka}
    cik = {"surum": 1, "olaylar": olaylar.takvim(KY), "eskiyen": kaynak.eskiyen(KY) + ([{"ad": "fon fiyatları", "gun": None}] if any((pd.Timestamp.now() - s.index[-1]).days > 12 for s in FN.values()) else []), "fonlar": FAD, "endeks": {k: u for k, u in (("NDX", "N:QQQ"), ("XU", "B:" + ENDEKS_FON)) if (u[2:] in K2 if u[0] == "N" else u[2:] in FN)}, "vergi": {**kaynak.VERGI, "ufe": (KY.get("ufe") or {"d": {}})["d"]}, "bilanco": bil, "devler": olaylar.DEVLER, "zaman": simdi, "gun": {"NDX": gun, "XU": xu.index[-1].strftime("%Y-%m-%d")},
           "tahmin": {"p": p, "haber_oncesi": ham, "sinav": sinav, "canli": puanla(kayit, ndx)},
           "ndx": {"fiyat": float(ndx.iloc[-1]), "zirve": nz, "ort200": float(ndx.iloc[-1] / ndx.tail(200).mean() - 1), "faiz10": float(tnx.iloc[-1]), "vix": float(vix.iloc[-1])},
           "altin": {"fiyat": float(altin.iloc[-1]), "zirve": az, "guclu": ag}, "bist": {**bd, "fiyat": float(xu.iloc[-1])},
           "btc": btc, "eth": eth, "fon": {**(onceki.get("fon", {}) if PF is None else {"kod": pf["kod"], "ad": pf["ad"], "fiyat": float(PF.iloc[-1]), "gun": float(PF.iloc[-1] / PF.iloc[-2] - 1)}), "faiz": AY["politika_faizi"], "enflasyon": AY["yillik_enflasyon"], "tarih": AY["ayar_tarihi"], "kur_anket": kur_anket,
                                           "net_yil": (1 + AY["politika_faizi"] / 100 * AY["fon_net_orani"] / 365) ** 365 - 1},
           "dagilim": {"hedef": w, "temel": AY["temel_dagilim"], "nedenler": neden}, "oneriler": oneri, "guclu": guclu, "yenilik": yenilik, "yildiz": yildiz, "kuantum": kuantum, "alanlar": YENILIK, "sepet": sepet, "yedek": yedek, "getiri": getiri, "kat2": kat2, "kaldirac": {"acik": False}, "alim": kal, "kalir": kalir, "uzak": ["N:" + k for k in sorted(uzak)], "tarama": taranan, "hareketler": hareket,
           "deprem": dep, "vurkac": vurkac(onceki.get("vurkac"), yorum, dep), "cimento": [k for k in CIMENTO if k in B] if dep else [], "uyarilar": uy,
           "haber": {"durum": gdurum, "ozet": (yorum or {}).get("ozet", ""), "model": (yorum or {}).get("model"), "genel": (yorum or {}).get("genel"),
                     "liste": yorum["haberler"] if yorum else [{**b, "ozet": "", "etki": None} for b in bas if b["konu"]][::3][:12]}}

    # Cüzdan için dolar cinsinden son 1 yılın fiyatları
    son = max(ndx.index[-1], xu.index[-1]); G = ndx.index.union(xu.index); G = G[G <= son][-262:]
    dol = lambda s: s.reindex(G, method="ffill")
    k_ = dol(kur); S = {"NDX": dol(ndx), "XU": dol(xu) / k_, "GOLD": dol(altin), "FON": fon_endeksi(G, PF, oku(cikti / "fiyat.json", {})) / k_, "BTC": dol(btcg), "ETH": dol(ethg), "TRY": k_}
    for k in sorted(set(BIST) | set(CIMENTO)):
        if k in B: S["B:" + k] = dol(B[k].dropna()) / k_
    for k, s in (FN | EB).items(): S["B:" + k] = dol(s) / k_
    for T in (N, Y, K2):
        for k in T: S["N:" + k] = dol(T[k].dropna())
    fy = {"gunler": [g.strftime("%Y-%m-%d") for g in G], "adlar": {"B:" + k: v for k, v in (EAD | {k[:-3]: s.attrs["ad"][:28] for k, s in bh.items()} | BIST).items()} | {"B:" + k: v for k, v in FAD.items()} | {"N:" + k: v for k, v in ABD_AD.items()},
          "s": {k: [None if pd.isna(x) else float(f"{x:.6g}") for x in s] for k, s in S.items()}}
    def yaz(ad, x): (cikti / ad).write_text(json.dumps(x, ensure_ascii=False, separators=(",", ":"), allow_nan=False), "utf-8")
    # 5 yıllık grafikler: haftalık kapanış, varlığın kendi para biriminde, her varlık ayrı küçük dosya
    (cikti / "b").mkdir(exist_ok=True)
    uzun = {"NDX": ndx, "XU": xu, "GOLD": altin, "BTC": btcg, "ETH": ethg, "TRY": kur} | {"B_" + k: B[k] for k in B} | {"B_" + k: s for k, s in (FN | EB).items()} | {"N_" + k: T_[k] for T_ in (N, Y, K2) for k in T_}
    for k, s in uzun.items():
        s = s.dropna(); s = s[s.index >= s.index[-1] - pd.DateOffset(years=5)]
        q = s.groupby(s.index.to_period("W")).tail(1)
        if s.index[0] != q.index[0]: q = pd.concat([s.iloc[:1], q])
        yaz(f"b/{k}.json", [[int(t.timestamp() // 60) + 720, float(f"{v:.6g}")] for t, v in q.items()])
    for ad, s in ({"B_" + k: s for k, s in FN.items()} | ({} if PF is None else {"FON": PF})).items(): yaz(f"b/{ad}.json", [[int(t.timestamp() // 60) + 720, float(f"{v:.7g}")] for t, v in s.items()])  # günlük saklanır: kaynak kapalıyken buradan okunur
    yaz("veri.json", cik); yaz("fiyat.json", fy); yaz("gecmis.json", kayit); yaz("kaynak.json", KY)

    gm = [f"{a['ad']} {'+' if a['gun'] > 0 else '-'}%{abs(a['gun']) * 100:.1f}".replace(".", ",") for a in hareket if a["gun"] > 0][:5]
    yeni_gun = onceki.get("gun", {}) != cik["gun"]
    if yeni or (gm and yeni_gun):
        bildir(yeni[0]["baslik"] if yeni else "Normalden çok yükselen hisseler",
               "\n".join([f"{u['baslik']}. {u['metin']}" for u in yeni] + (["Çok yükselenler: " + ", ".join(gm) + ". Elinde varsa uygulamaya bak."] if gm else [])))
    print("tamam", gun, "p", {k: round(v, 3) for k, v in p.items()}, "hedef", w, "BTC", btc["karar"], btc["derinlik"], "ETH", eth["karar"],
          "haber", len(bas), gdurum, "uyarı", len(yeni), "hareket", len(hareket), "öneri", [o["kod"] for o in oneri])

if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else "cikti")
