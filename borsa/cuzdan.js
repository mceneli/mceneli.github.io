// Sanal cüzdan hesapları. Her şey dolar cinsindendir ve yalnız bu telefonda saklanır.
(function (g) {
  const TEMEL = ["NDX", "XU", "GOLD", "FON", "BTC"];
  const vk = k => k.endsWith("#v"); // vur-kaç alımı: ana portföyden ayrı tutulur
  const kova = k => vk(k) ? "VK" : k.startsWith("B:") ? "XU" : k.startsWith("N:") ? "NDX" : k.startsWith("ETH") || k.startsWith("BTC") ? "BTC" : k;
  const seri = k => k.split(/[@#]/)[0];
  // F.canli: gün içi dolar fiyatları {varlik: fiyat}; yoksa son kapanış kullanılır.
  const son = (F, k) => (F.canli && F.canli[seri(k)]) || kapanis(F, k);
  const bugun = F => F.canliGun || F.gunler[F.gunler.length - 1];
  const kapanis = (F, k) => { const s = F.s[seri(k)]; if (!s) return null; for (let i = s.length - 1; i >= 0; i--) if (s[i] != null) return s[i]; return null; };
  const abdMi = k => k === "NDX" || k === "GOLD" || k.startsWith("N:");
  const komisyon = (c, k) => abdMi(k) ? c.komAbd : k.startsWith("B:") || k === "XU" ? c.komBist : 0;
  const yeni = (ad, para) => ({ id: Date.now().toString(36) + Math.random().toString(36).slice(2, 7), ad, baslangic: para, nakit: para, v: {}, islem: [], iz: [], emir: [], bildir: [], komAbd: 1.5, komBist: 0 });
  const deger1 = (F, k, h) => { const p = son(F, k); return p != null ? Math.max(0, h.u * p - h.b) : h.rp > 0 ? Math.max(0, h.u * h.rp - h.b) : h.m; }; // fiyat alınamıyorsa son bilinen fiyat
  // Sonradan eklenen (ya da çekilen) para kâr sayılmaz.
  function paraEkle(F, c, d) {
    if (!isFinite(d) || !d) return "Bir tutar yaz."; if (d < 0 && -d > c.nakit + 0.005) return "Çekmek için cüzdanda bu kadar nakit yok. Önce bir şey sat.";
    if (c.baslangic + d < 1) return "Bu kadar para çekilemez."; c.nakit = Math.max(0, c.nakit + d); c.baslangic += d; const z = c.iz[c.iz.length - 1]; if (z && z[0] >= bugun(F)) z[1] += d; /* günün değeri zaten yazıldıysa eklenen para kâr gibi görünmesin */ c.giris = (c.giris || []).concat([[bugun(F), d]]); return null;
  }
  const girisSonra = (c, gun) => (Array.isArray(c.giris) ? c.giris : []).reduce((t, [g, d]) => t + (g > gun ? d : 0), 0);
  const bagli = c => (c.emir || []).reduce((t, e) => t + (e.y === "AL" ? e.d : 0), 0); // bekleyen alış emirlerine ayrılan para
  const deger = (F, c) => c.nakit + bagli(c) + Object.entries(c.v).reduce((t, [k, h]) => t + deger1(F, k, h), 0);

  const tlMi = k => k === "XU" || k === "FON" || k.startsWith("B:");
  const kendi = (F, k, p) => tlMi(k) ? p * son(F, "TRY") : p; // dolar fiyatı -> varlığın kendi para birimi
  const dolar = (F, k, p) => tlMi(k) ? p / son(F, "TRY") : p;
  const simdi = () => Math.floor(Date.now() / 6e4), gunu = dk => new Date(dk * 6e4).toISOString().slice(0, 10);
  // o: bekleyen emir gerçekleşirken { p: dolar fiyatı, dk: an, tip }
  function al(F, c, k, tutar, o = {}) { // tutar: komisyon dahil ödenecek dolar
    const kom = komisyon(c, k), p = o.p || son(F, k), x = +(k.split("@")[1] || 1);
    if (p == null) return "Bu varlığın fiyatı yok.";
    if (!(tutar > kom)) return "Tutar komisyondan büyük olmalı.";
    if (tutar > c.nakit + 0.005) return "Cüzdanda bu kadar nakit yok.";
    const net = tutar - kom, gun = F.gunler[F.gunler.length - 1], h = c.v[k] || { u: 0, b: 0, m: 0, ilk: o.dk ? gunu(o.dk) : bugun(F), tl: 0 };
    const g0 = Date.parse(o.dk ? gunu(o.dk) : bugun(F)) / 864e5; h.at = h.m > 0 ? ((h.at || Date.parse(h.ilk) / 864e5) * h.m + g0 * tutar) / (h.m + tutar) : g0; // ağırlıklı alış günü
    h.u += net * x / p; h.b += net * (x - 1); h.m += tutar; h.tl = (h.tl || 0) + tutar * son(F, "TRY"); h.sa = o.dk || simdi(); h.rg = gun; h.rp = kapanis(F, k);
    c.v[k] = h; c.nakit = Math.max(0, c.nakit - tutar);
    c.islem.unshift({ t: o.dk ? gunu(o.dk) : bugun(F), k, y: "AL", d: tutar, p: kendi(F, k, p), u: net * x / p, kom, sa: o.dk || simdi(), tip: o.tip }); return null;
  }
  function sat(F, c, k, oran, o = {}) {
    const h = c.v[k]; if (!h) return "Bu varlık cüzdanda yok.";
    oran = Math.min(1, oran); const p = o.p || son(F, k), kom = komisyon(c, k), u = h.u * oran, brut = (o.p ? Math.max(0, h.u * p - h.b) : deger1(F, k, h)) * oran, net = Math.max(0, brut - kom);
    const kar = net - h.m * oran, T = son(F, "TRY"), vg = { mtl: (h.tl || h.m * T) * oran, stl: net * T, at: h.at || Date.parse(h.ilk) / 864e5 }; // vergi hesabı için lira tutarları
    c.nakit += net; h.u *= 1 - oran; h.b *= 1 - oran; h.m *= 1 - oran; if (h.tl) h.tl *= 1 - oran;
    if (oran > 0.999) { delete c.v[k]; temizle(c); }
    c.islem.unshift({ t: o.dk ? gunu(o.dk) : bugun(F), k, y: "SAT", d: net, kar, ...vg, p: p == null ? null : kendi(F, k, p), u, kom, sa: o.dk || simdi(), tip: o.tip }); return null;
  }
  // Varlık bittiyse ona bağlı satış emirleri de düşer.
  function temizle(c) { for (const e of c.emir || []) if (e.y === "SAT" && !c.v[e.k]) c.bildir.unshift({ k: e.k, tur: "düştü", sa: simdi() }); c.emir = (c.emir || []).filter(e => e.y === "AL" || c.v[e.k]); }

  // ---- bekleyen emirler: {id, k, y: AL|SAT, tip: limit|stop, f: kendi para biriminde fiyat, d: ayrılan dolar | u: satılacak adet, son: bakılan son an} ----
  const asagiMi = (y, tip) => (y === "AL") === (tip === "limit"); // alış limiti ve zarar durdurma fiyat düşünce çalışır
  const hemen = (F, k, y, tip, f) => { const p = kendi(F, k, son(F, k)); return asagiMi(y, tip) ? p <= f : p >= f; };
  const ayrilabilir = (F, c, k) => c.nakit + (k !== "FON" && c.v.FON ? deger1(F, "FON", c.v.FON) : 0);
  function emirVer(F, c, { k, y, tip, f, d, u }) {
    if (son(F, k) == null || k === "FON") return "Bu varlıkta bekleyen emir verilemez.";
    if (!(f > 0)) return "Bir fiyat yaz.";
    if (hemen(F, k, y, tip, f)) return tip === "stop" ? (y === "SAT" ? "Stop fiyatı güncel fiyatın altında olmalı." : "Stop fiyatı güncel fiyatın üstünde olmalı.") : "Bu fiyat zaten geçerli, piyasa emri kullan.";
    const e = { id: simdi().toString(36) + Math.random().toString(36).slice(2, 7), k, y, tip, f, ver: simdi(), son: simdi(), rg: F.gunler[F.gunler.length - 1], rp: kapanis(F, k) };
    if (y === "AL") {
      if (!(d > komisyon(c, k))) return "Tutar komisyondan büyük olmalı."; if (d > ayrilabilir(F, c, k) + 0.005) return "Cüzdanda bu kadar para yok.";
      if (d > c.nakit + 0.005) sat(F, c, "FON", Math.min(1, (d - c.nakit) / deger1(F, "FON", c.v.FON)));
      e.d = Math.min(d, c.nakit); c.nakit -= e.d;
    } else { if (!c.v[k]) return "Bu varlık cüzdanda yok."; if (!(u > 0)) return "Satılacak miktarı yaz."; e.u = Math.min(u, c.v[k].u); }
    c.emir.unshift(e); return null;
  }
  function emirIptal(c, id) { const e = c.emir.find(a => a.id === id); if (!e) return; if (e.y === "AL") c.nakit += e.d; c.emir = c.emir.filter(a => a !== e); }
  // barlar: { seri: [[dakika, en düşük, en yüksek], ...] } eskiden yeniye, kendi para biriminde
  function emirIsle(F, c, barlar) {
    c.emir = c.emir || []; c.bildir = c.bildir || [];
    for (const [t, b] of Object.entries(barlar)) {
      for (const [dk, lo, hi] of b) {
        for (const e of c.emir.filter(e => seri(e.k) === t && dk > e.son)) {
          if (!c.emir.includes(e)) continue;
          const asagi = asagiMi(e.y, e.tip); if (asagi ? lo > e.f : hi < e.f) { e.gor = dk; continue; }
          // Limit kendi fiyatından gerçekleşir; arada boşluk varsa (gece, tatil) açılan fiyattan. Stop ise görülen ilk fiyattan, daha kötü olabilir.
          const acilan = asagi ? Math.min(e.f, hi) : Math.max(e.f, lo), pk = e.tip === "limit" && dk - (e.gor || e.son) <= 60 ? e.f : acilan, o = { p: dolar(F, e.k, pk), dk, tip: e.tip };
          c.emir = c.emir.filter(a => a !== e);
          if (e.y === "AL") { c.nakit += e.d; al(F, c, e.k, e.d, o); } else sat(F, c, e.k, e.u / c.v[e.k].u > 0.999 ? 1 : e.u / c.v[e.k].u, o);
          c.bildir.unshift({ k: e.k, tur: e.y, tip: e.tip, p: pk, sa: dk });
        }
        for (const k of Object.keys(c.v)) { const h = c.v[k]; if (h.b > 0 && seri(k) === t && dk > (h.sa || Infinity) && h.u * lo <= h.b) { delete c.v[k]; c.islem.unshift({ t: gunu(dk), k, y: "SIFIRLANDI", d: 0, kar: -h.m, sa: dk }); temizle(c); } }
      }
      if (b.length) for (const e of c.emir) if (seri(e.k) === t) e.son = Math.max(e.son, b[b.length - 1][0] - 10);
    }
    c.bildir = c.bildir.slice(0, 20);
  }
  // Nakit yetmezse eksik, aynı gruptaki endeksten, sonra fondan karşılanır.
  const kaynaklar = (c, k) => [kova(k), "FON"].filter((a, i, l) => a !== k && a !== "BTC" && c.v[a] && l.indexOf(a) === i);
  const alinabilir = (F, c, k) => c.nakit + kaynaklar(c, k).reduce((t, a) => t + Math.max(0, deger1(F, a, c.v[a]) - komisyon(c, a)), 0);
  function alKaynakli(F, c, k, tutar) {
    if (!(tutar > komisyon(c, k))) return "Tutar komisyondan büyük olmalı.";
    if (tutar > alinabilir(F, c, k) + 0.005) return "Cüzdanda bu kadar para yok.";
    for (const a of kaynaklar(c, k)) { const ek = tutar - c.nakit; if (ek <= 0.005) break; sat(F, c, a, Math.min(1, (ek + komisyon(c, a)) / deger1(F, a, c.v[a]))); }
    return al(F, c, k, Math.min(tutar, c.nakit));
  }
  // Açılışta: bölünme/bedelsiz düzeltmesi, kaldıraçlı pozisyonun sıfırlanması, günlük değer izi.
  // atla: bekleyen emirlerinin fiyat geçmişi alınamayan varlıklar; stop emri çalışmış olabilir, şimdilik sıfırlama yapılmaz.
  // Endeks doğrudan alınamaz: eldeki endeks (ve emirleri, geçmişi) aynı değerle onu izleyen gerçek ürüne çevrilir.
  function urune(F, c, endeks) {
    for (const [e, y] of Object.entries(endeks || {})) {
      const a = son(F, e), b = son(F, y); if (!(a > 0 && b > 0)) continue; const o = a / b, h = c.v[e];
      for (const i of c.islem) if (i && i.k === e) { i.k = y; if (i.u) i.u *= o; if (i.p) i.p /= o; }
      for (const i of Array.isArray(c.emir) ? c.emir : []) if (i && i.k === e) { i.k = y; i.f /= o; if (i.u) i.u *= o; i.rg = F.gunler[F.gunler.length - 1]; i.rp = kapanis(F, y); }
      if (!h) continue; const z = c.v[y]; h.u *= o; h.oto = 1;
      if (z) { z.u += h.u; z.b += h.b; z.m += h.m; z.tl = (z.tl || 0) + (h.tl || h.m * son(F, "TRY")); if (h.ilk < z.ilk) z.ilk = h.ilk; } else c.v[y] = { ...h, rg: F.gunler[F.gunler.length - 1], rp: kapanis(F, y) };
      delete c.v[e];
    }
  }
  function guncelle(F, c, atla = []) {
    const G = F.gunler, sonG = G[G.length - 1], olay = [];
    c.bildir = Array.isArray(c.bildir) ? c.bildir : []; c.emir = (Array.isArray(c.emir) ? c.emir : []).filter(e => e && typeof e.k === "string" && F.s[seri(e.k)] && e.f > 0 && isFinite(e.son) && (e.y === "AL" ? e.d > 0 : e.y === "SAT" && e.u > 0) && (e.tip === "limit" || e.tip === "stop"));
    for (const h of Object.values(c.v)) if (!isFinite(Date.parse(h.ilk))) h.ilk = sonG;
    for (const h of Object.values(c.v)) if (h.tl == null) h.tl = h.m * (F.s.TRY[G.indexOf(h.ilk)] || son(F, "TRY"));
    for (const e of c.emir) { const s = F.s[seri(e.k)], i = G.indexOf(e.rg), o = i >= 0 && s[i] && e.k[1] === ":" ? e.rp / s[i] : 1; if (Math.abs(o - 1) > 0.04) { e.f /= o; if (e.u) e.u *= o; } e.rg = sonG; e.rp = kapanis(F, e.k); }
    for (const [k, h] of Object.entries(c.v)) {
      const s = F.s[seri(k)], i = G.indexOf(h.rg); if (!s) continue;
      if (i >= 0 && s[i] && (k.startsWith("B:") || k.startsWith("N:"))) { const o = h.rp / s[i]; if (Math.abs(o - 1) > 0.04) { h.u *= o; olay.push([k, "bölünme"]); } }
      if (h.b > 0 && i >= 0 && !atla.includes(seri(k))) for (let j = i + 1; j < G.length; j++) if (s[j] && h.u * s[j] <= h.b) { delete c.v[k]; c.islem.unshift({ t: G[j], k, y: "SIFIRLANDI", d: 0, kar: -h.m }); olay.push([k, "sıfırlandı"]); break; }
    }
    for (const [k, h] of Object.entries(c.v)) { const p = F.canli && F.canli[seri(k)]; if (h.b > 0 && p && h.u * p <= h.b && !atla.includes(seri(k))) { delete c.v[k]; c.islem.unshift({ t: bugun(F), k, y: "SIFIRLANDI", d: 0, kar: -h.m }); olay.push([k, "sıfırlandı"]); } }
    temizle(c);
    while (c.iz.length > 1 && c.iz[c.iz.length - 1][2]) c.iz.pop(); // gün içi değerlerin yerini kesin kapanış alır
    const izSon = c.iz.length ? c.iz[c.iz.length - 1][0] : null;
    if (!izSon) c.iz.push([sonG, c.nakit + bagli(c) + Object.entries(c.v).reduce((t, [k, h]) => t + Math.max(0, h.u * (kapanis(F, k) || 0) - h.b), 0)]);
    else for (let j = 0; j < G.length; j++) if (G[j] > izSon) {
      let t = c.nakit + bagli(c); for (const [k, h] of Object.entries(c.v)) { const s = F.s[seri(k)], p = s && s[j]; t += p ? Math.max(0, h.u * p - h.b) : deger1(F, k, h); }
      c.iz.push([G[j], t]);
    }
    for (const [k, h] of Object.entries(c.v)) { const p = kapanis(F, k); if (p != null) { h.rg = sonG; h.rp = p; } }
    return olay;
  }
  function izle(F, c) { const g1 = bugun(F), d = deger(F, c), z = c.iz[c.iz.length - 1], y = g1 > F.gunler[F.gunler.length - 1] ? [g1, d, 1] : [g1, d]; if (z && z[0] >= g1) c.iz[c.iz.length - 1] = [z[0], d, ...y.slice(2)]; else c.iz.push(y); }

  // Hedef dağılıma göre yapılacak işlemler. NASDAQ ve BIST payı, tutar yetiyorsa hisselere bölünür.
  // sec = { sepet: {NDX:[{k,w}], XU:[...]}, kalir: [...], uzak: [...] }
  const ZARAR = 0.20, ZARAR2 = 0.35, SURE = 30;
  const asil = (sec, k) => { for (const [a, f] of Object.entries((sec && sec.kat2) || {})) if (f === k) return a; return null; }; // 2x fonun asıl hissesi
  const enAz = (c, k) => Math.max(k.startsWith("B:") ? 10 : 20, komisyon(c, k) * 100); // komisyon bir alışın %1'ini geçmesin
  // Ana para büyüdükçe risk azalır: 10.000 dolarda 0, 100.000 dolarda 1, arası yavaş yavaş.
  const buyukluk = V => Math.max(0, Math.min(1, Math.log10(Math.max(1, V) / 1e4)));
  function hedefle(h, V) { // NASDAQ payının beşte birine kadarı altın ve fona, Bitcoin payının yarısına kadarı fona geçer
    const s = buyukluk(V), w = { ...h }, n = Math.round((h.NDX || 0) * 0.2 * s), b = Math.round((h.BTC || 0) * 0.5 * s), a = Math.floor(n / 2);
    w.NDX = (h.NDX || 0) - n; w.BTC = (h.BTC || 0) - b; w.GOLD = (h.GOLD || 0) + a; w.FON = (h.FON || 0) + n - a + b; return w;
  }
  function sepetle(sec, k, V) {
    const s = buyukluk(V), l = (sec && sec.sepet && sec.sepet[k]) || [], f = k === "XU" && sec && sec.sepet && sec.sepet.XUF || [];
    if (k === "NDX") return l.map(x => x.y ? { ...x, w: x.w * (1 - s / 2) } : x); // yenilikçi küçük şirketlerin payı yarıya kadar iner
    return f.length && s > 0 ? [...l.map(x => ({ ...x, w: x.w * (1 - s) })), ...f.map(x => ({ ...x, w: x.w * s }))].filter(x => x.w > 1e-6) : l;
  }
  const urun = (F, sec, k) => { const y = sec && sec.endeks && sec.endeks[k]; return y && son(F, y) != null ? y : k; }; // endeksi izleyen alınabilir ürün
  function bol(F, c, k, hedefTutar, sec, satilan = []) { // k payını hangi hisselere böleceğiz? Yetmiyorsa endeks.
    let l = sepetle(sec, k, deger(F, c)).filter(x => son(F, x.k) != null);
    if (satilan.length) { // satılanın yerine sıradaki adayı koy
      const ay = new Set(l.map(x => x.k)), y = (k === "XU" && buyukluk(deger(F, c)) >= 0.5 ? [] : ((sec.yedek || {})[k]) || []).filter(a => son(F, a) != null && !ay.has(a) && !c.v[a] && !satilan.includes(a));
      l = l.filter(x => !satilan.includes(x.k));
      for (let i = 0; i < satilan.length && y.length && l.length < 10; i++) l.push({ k: y.shift(), w: k === "XU" ? 0.1 : 0.12, n: "Satılanın yerine" });
    }
    if (k === "NDX") { // her 500 dolara bir hisse, 5 ile 8 arası: küçük cüzdanda fazla hisse yalnız komisyonu artırıyor
      const n = Math.max(5, Math.min(8, Math.floor(hedefTutar / 500))), ana = l.filter(x => !x.y).sort((a, b) => b.w - a.w).slice(0, n); l = l.filter(x => x.y || ana.includes(x));
    }
    while (l.length) {
      const t = l.reduce((q, x) => q + x.w, 0), i = l.findIndex(x => hedefTutar * x.w / t < enAz(c, x.k)); if (i < 0) { l = l.map(x => ({ ...x, d: hedefTutar * x.w / t })); break; }
      let z = 0; l.forEach((x, j) => { if (x.w <= l[z].w) z = j; }); l = l.filter((_, j) => j !== z);
    }
    return l.length >= 3 ? l : [{ k: urun(F, sec, k), d: hedefTutar }];
  }
  function cikisNedeni(F, c, k, sec) {
    const x = c.v[k]; if (!x || !x.oto || k[1] !== ":") return null;
    if (sec && Object.values(sec.endeks || {}).includes(k)) return null; // endeks fonu: hisse kuralları uygulanmaz
    const a = asil(sec, k), h = a || k;
    if (a) return "2x yerine düz almaya geçiliyor";
    if (sec && sec.uzak && sec.uzak.includes(h)) return "Haberler işinin kötüleştiğini söylüyor";
    if (deger1(F, k, x) < x.m * (1 - (a ? ZARAR2 : ZARAR))) return `%${a ? 35 : 20} zarar sınırını geçti`;
    const gun = (Date.parse(bugun(F)) - Date.parse(x.ilk)) / 864e5;
    if (gun >= SURE && sec && sec.kalir && sec.kalir.length && h !== "NDX" && !sec.kalir.includes(h)) return "Artık güçlü hisseler listesinde değil";
    return null;
  }
  function emirler(F, c, hedef, sec) {
    const V = deger(F, c), e = [], kalan = {}; if (V < 1) return e; hedef = hedefle(hedef, V);
    for (const [k, h] of Object.entries(c.v)) kalan[k] = deger1(F, k, h);
    let bos = c.nakit;
    const satEkle = (k, x, n) => { const d = kalan[k]; x = Math.min(x, d); if (x <= komisyon(c, k)) return; e.push({ y: "SAT", k, d: x, oran: Math.min(1, x / deger1(F, k, c.v[k])), n }); bos += x - komisyon(c, k); kalan[k] = d - x; };
    const grup = k => Object.keys(kalan).filter(a => kova(a) === k && kalan[a] > 0), top = k => grup(k).reduce((t, a) => t + kalan[a], 0);
    const alis = [];
    for (const k of TEMEL) if (k !== "FON") {
      const T = V * (hedef[k] || 0) / 100, hisseli = k === "NDX" || k === "XU", pk = urun(F, sec, k);
      const satilan = [];
      for (const a of grup(k)) { const n = cikisNedeni(F, c, a, sec); if (n) { satEkle(a, kalan[a], n); if (!n.includes("geçiliyor")) satilan.push(a); } }
      const bant = V * (k === "BTC" ? 0.05 : Math.min(0.05, (hedef[k] || 0) / 200)); // küçük paylarda sapma sınırı payın yarısı
      const fark = top(k) - T; // pay fazlaysa önce endeks, sonra en büyük satılır
      if ((hedef[k] && fark > bant) || (!hedef[k] && fark > 1)) { let f = fark; for (const a of grup(k).sort((a, b) => a === k || a === pk ? -1 : b === k || b === pk ? 1 : kalan[b] - kalan[a])) { if (f < Math.max(1, V * 0.01) && hedef[k]) break; const x = Math.min(kalan[a], f); satEkle(a, x, (((sec && sec.dagilim && sec.dagilim.nedenler) || []).find(q => q.varlik === k && q.puan < 0) || {}).neden || "Payı hedefin üstünde"); e.length && (e[e.length - 1].fazla = 1); f -= x; } }
      let liste = [{ k: k === "BTC" ? "BTC@2" : k, d: T }]; // Bitcoin 2x alınır
      if (k === "BTC" && T > 0 && c.islem.some(i => i.y !== "AL" && kova(i.k) === "BTC" && Date.parse(bugun(F)) - Date.parse(i.t) < 30 * 864e5)) continue; // yeni satıldıysa hemen geri alma
      if (hisseli && T > 0) {
        liste = bol(F, c, k, T, sec, satilan);
        // Eldeki endeksi hisselere çevir
        for (const q of new Set([k, pk])) if (liste.length > 1 && kalan[q] > komisyon(c, q) * 10 && kalan[q] >= T * 0.2) satEkle(q, kalan[q], "Yerine hisseler alınacak");
      }
      const acik = T - top(k) - (c.emir || []).reduce((t, a) => t + (a.y === "AL" && kova(a.k) === k ? a.d : 0), 0);
      if (acik < 5.5 || !(top(k) < 0.01 || acik > bant || e.some(a => a.y === "SAT" && kova(a.k) === k && !a.fazla))) continue;
      if (liste.length > 1) {
        let g = liste.map(x => ({ ...x, d: Math.max(0, x.d - (kalan[x.k] || 0)) })).filter(x => !e.some(a => a.k === x.k));
        for (; g.length;) { // tutar herkese yetmiyorsa en az eksiği olandan başlayarak listeyi kısalt
          const t = g.reduce((q, x) => q + x.d, 0) || 1, o = Math.min(acik / t, 2.5); if (g.every(x => x.d * o >= enAz(c, x.k) * 0.99)) { g = g.map(x => ({ ...x, d: x.d * o })); break; }
          const z = g.reduce((m, x) => (x.d < m.d ? x : m)); g = g.filter(x => x !== z);
        }
        for (const x of g) alis.push({ y: "AL", k: x.k, d: x.d, n: x.n, oto: 1 });
      } else if (komisyon(c, k) <= acik * 0.02) alis.push({ y: "AL", k: liste[0].k, d: acik });
    }
    const ihtiyac = alis.reduce((t, a) => t + a.d, 0);
    if (ihtiyac > bos + V * 0.01 && kalan.FON > 0) satEkle("FON", ihtiyac - bos, "Alışlar için");
    const fonBozuldu = e.some(a => a.k === "FON"), o = ihtiyac > bos ? bos / ihtiyac : 1;
    for (const a of alis) { a.d *= o; if (a.d > 5) { e.push(a); bos -= a.d; } }
    if (bos > Math.max(10, V * 0.01) && !fonBozuldu) e.push({ y: "AL", k: "FON", d: bos });
    return e;
  }
  function uygula(F, c, liste) {
    for (const a of liste) { const h = a.y === "SAT" ? sat(F, c, a.k, a.oran) : al(F, c, a.k, Math.min(a.d, c.nakit)); if (a.oto && c.v[a.k]) c.v[a.k].oto = 1; if (h) return h; }
    return null;
  }
  // ---- otomatik yönetim: c.oto = { acik, son: son işlem günü, hedef, giris, rapor } ----
  // Değecekse uygular: zarar sınırı ya da kötü haber, önerilen dağılımın değişmesi ve eklenen para beklemez; kalan düzeltmeler en çok haftada bir ve masrafı tutarın %1'ini geçmiyorsa.
  function otoKarar(F, c, hedef, sec) {
    const o = c.oto || {}, e = emirler(F, c, hedef, sec); if (!e.length) return { e, yap: false, neden: "Portföyün önerilen dağılımda." };
    if (sec && sec.zaman && Date.now() - Date.parse(sec.zaman) > 4 * 864e5) return { e, yap: false, neden: "Öneriler 4 günden eski. Yenileri gelene kadar işlem yapılmıyor." };
    const kom = e.reduce((t, a) => t + komisyon(c, a.k), 0), tutar = e.reduce((t, a) => t + a.d, 0);
    if (!o.son || o.hedef !== JSON.stringify(hedef) || (c.giris || []).length !== (o.giris || 0) || e.some(a => a.y === "SAT" && cikisNedeni(F, c, a.k, sec))) return { e, yap: true };
    if ((Date.parse(bugun(F)) - Date.parse(o.son)) / 864e5 < 7) return { e, yap: false, neden: "Küçük sapmalar için haftada en çok bir kez işlem yapılır." };
    return kom > tutar * 0.01 ? { e, yap: false, neden: "Masrafı faydasından büyük olacağı için beklemede." } : { e, yap: true };
  }
  function otoUygula(F, c, hedef, sec) {
    if (!c.oto || !c.oto.acik) return null; if (!(sec && sec.zaman && Date.now() - Date.parse(sec.zaman) > 4 * 864e5)) vkUygula(F, c, vkEmirler(F, c, sec).e); const k = otoKarar(F, c, hedef, sec); if (!k.yap) return null;
    const n0 = c.islem.length, h = uygula(F, c, k.e), y = c.islem.slice(0, c.islem.length - n0); for (const i of y) i.tip = "oto";
    c.oto = { acik: true, son: bugun(F), hedef: JSON.stringify(hedef), giris: (c.giris || []).length, rapor: { sa: simdi(), n: y.length, kom: y.reduce((t, i) => t + (i.kom || 0), 0) } }; return h || y.length;
  }
  // ---- vur-kaç (seçenek, kapalı başlar): c.vk = { acik, olay: {olay kimliği: alış günü} }. Pay en çok paranın %2'si; iki yönlü komisyon işlemin %2'sini geçerse alınmaz. ----
  const VK_PAY = 0.02, VK_GUN = 21, VK_PENCERE = 96 * 60;
  const vkEnAz = (c, k) => Math.max(10, 2 * komisyon(c, k) / 0.02);
  // Son 7 günlük kapanışın logaritmasına parabol oturtulur: b bugünkü eğim, a eğimin değişimi (eksiyse yükseliş yavaşlıyor).
  function parabol(f) {
    const n = f.length, x = f.map((_, i) => i - n + 1), y = f.map(Math.log), t = p => x.reduce((q, v) => q + v ** p, 0), ty = p => x.reduce((q, v, i) => q + v ** p * y[i], 0);
    const M = [[t(4), t(3), t(2), ty(2)], [t(3), t(2), t(1), ty(1)], [t(2), t(1), n, ty(0)]];
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) if (j !== i) { const o = M[j][i] / M[i][i]; for (let k = i; k < 4; k++) M[j][k] -= o * M[i][k]; }
    return { a: M[0][3] / M[0][0], b: M[1][3] / M[1][1] };
  }
  // Satış kuralı. f: kapanışlar (alıştan önceki günler dahil), i0: alıştan sonraki ilk kapanışın sırası, oran: güncel fiyat / alış fiyatı.
  function vkCikis(f, i0, oran) {
    if (oran <= 0.9) return "Alış fiyatının %10 altına indi";
    let tepe = 0; for (let i = Math.max(i0, 6); i < f.length; i++) { // arada uygulama açılmadıysa kaçan satış işareti de geçerlidir
      const { a, b } = parabol(f.slice(i - 6, i + 1)); tepe = Math.max(tepe, b);
      if (b <= 0) return "Yükseliş bitti, yön aşağı döndü"; if (a < 0 && b < tepe / 2) return "Yükseliş yavaşladı, tepeye yakın";
    }
    return f.length - i0 >= VK_GUN ? "21 işlem günü doldu" : null;
  }
  function vkEmirler(F, c, sec) {
    const o = c.vk || {}, V = deger(F, c), e = [], G = F.gunler, bu = bugun(F); let elde = 0, not = null;
    for (const [k, h] of Object.entries(c.v)) if (vk(k)) {
      const s = F.s[seri(k)], d = deger1(F, k, h); elde += d; if (!s) continue; const T = F.s.TRY, tl = tlMi(k), f = []; let i0 = null;
      for (let i = 0; i < G.length; i++) if (s[i] != null) { const p = tl ? s[i] * T[i] : s[i]; if (f.length && Math.abs(p / f[f.length - 1] - 1) < 1e-4) continue; /* tatil günü tekrar eden fiyat */ if (i0 == null && Date.parse(G[i]) / 6e4 + (tl ? 900 : 1260) > h.sa) i0 = f.length; f.push(p); }
      const n = vkCikis(f, i0 == null ? f.length : i0, d / Math.max(0.01, h.m - komisyon(c, k))); if (n) e.push({ y: "SAT", k, d, oran: 1, n });
    }
    if (o.acik) for (const a of (sec && sec.vurkac) || []) {
      const dk = simdi(); if ((o.olay || {})[a.id] || dk < a.dk || dk > a.dk + VK_PENCERE) continue;
      let l = a.liste.filter(k => son(F, k) != null && !c.v[k + "#v"]); if (!l.length) continue;
      const bos = Math.min(V * VK_PAY - elde, ayrilabilir(F, c, "")), n = Math.min(l.length, Math.floor(bos / vkEnAz(c, l[0]) + 1e-9));
      if (n < 1) { not = { olay: a, tur: "küçük", gerek: vkEnAz(c, l[0]) / VK_PAY }; continue; }
      const acik = l.filter(k => F.canliDk && F.canliDk[k] > a.dk); if (!acik.length) { not = { olay: a, tur: "bekle" }; continue; } // olaydan sonraki ilk fiyat beklenir
      l = acik.filter(k => { const q = kapanis(F, k); return !(k[0] === "B" && F.canli && F.canli[k] && q && F.canli[k] / q > 1.095); }).slice(0, n); // tavandaki hisse alınamaz
      for (const k of l) e.push({ y: "AL", k: k + "#v", d: bos / l.length, n: a.ad, olay: a.id }); elde += l.length ? bos : 0;
    }
    return { e, not, elde };
  }
  function vkUygula(F, c, l) {
    for (const a of l) {
      const h = a.y === "SAT" ? sat(F, c, a.k, 1) : alKaynakli(F, c, a.k, a.d); if (h) return h; c.islem[0].tip = "vk";
      if (a.olay) c.vk = { ...c.vk, olay: { ...(c.vk.olay || {}), [a.olay]: bugun(F) } };
    }
    return null;
  }
  // ---- gün içi fiyatlar: P = canli.json { f: { varlık: [fiyat, önceki kapanış, dakika] } } ----
  const GRAM = 31.1034768;
  function canliKur(F, P) { // gün içi fiyatları dolar fiyatına çevir
    F.s.GRAM = F.s.GOLD.map(x => x && x / GRAM); if (P && P.f.GOLD && P.f.TRY) { const a = P.f.GOLD, b = P.f.TRY; P.f.GRAM = [a[0] * b[0] / GRAM, a[1] && b[1] ? a[1] * b[1] / GRAM : null, a[2]]; }
    delete F.canli; delete F.canliGun; const gunS = kapanis(F, "TRY"), sg = F.gunler[F.gunler.length - 1], o = {}; let g = sg;
    if (P && P.f.TRY) {
      const T = P.f.TRY[0];
      for (const [k, v] of Object.entries(P.f)) if (F.s[k] && v[0] > 0 && gunu(v[2]) >= sg) { o[k] = tlMi(k) || k === "GRAM" ? v[0] / T : v[0]; if (!["TRY", "BTC", "ETH"].includes(k) && gunu(v[2]) > g) g = gunu(v[2]); }
      o.FON = kapanis(F, "FON") * gunS / T;
    }
    F.canli = o; F.canliGun = g; F.canliDk = Object.fromEntries(Object.entries(P ? P.f : {}).map(([k, v]) => [k, v[2]]));
  }
  // ---- birden çok cihaz ve sunucu: cüzdanın özü değişince damgası (c.deg) yenilenir, eşitlemede damgaya bakılır. ----
  const oz = c => JSON.stringify([c.ad, c.baslangic, Math.round(c.nakit * 100), c.islem.length, (c.islem[0] || {}).sa, (c.emir || []).map(e => e.id), c.komAbd, c.komBist, c.kurF, (c.giris || []).length, c.oto, c.vk, Object.entries(c.v).map(([k, h]) => [k, Math.round(h.m * 100)])]);
  function damgala(c) { const s = oz(c); let t = 5381; for (let i = 0; i < s.length; i++) t = (t * 33 ^ s.charCodeAt(i)) >>> 0; if (c.oz !== t) { c.oz = t; c.deg = Math.max(Date.now(), (c.deg || 0) + 1); } }
  // taban: son eşitlemedeki damgalar. Yalnız bir taraf değiştiyse o kalır; ikisi de değiştiyse internetteki kalır (sunucu o gün işlem yapmış olabilir), ilk eşitlemede yenisi kalır.
  function birlestir(yerel, uzak, taban = {}) {
    const u = uzak || { sira: [], silinen: [] }, silinen = [...new Set([...(u.silinen || []), ...(yerel.silinen || [])])].slice(-100), sira = [], gelen = [], cakisan = [];
    const ul = new Map(u.sira.map(c => [c.id, c])), sec = (y, z) => {
      const a = y.deg !== taban[y.id], b = z.deg !== taban[y.id]; if (y.deg === z.deg) return (z.iz || []).length > (y.iz || []).length ? z : y;
      if (!a) return z; if (!b) return y; if (taban[y.id] === undefined) return (z.deg || 0) > (y.deg || 0) ? z : y; cakisan.push(y.id); return z;
    };
    for (const y of yerel.sira) { if (silinen.includes(y.id)) continue; const z = ul.get(y.id); ul.delete(y.id); const s = z ? sec(y, z) : y; if (s !== y) gelen.push(y.id); sira.push(s); }
    for (const z of ul.values()) if (!silinen.includes(z.id)) { sira.push(z); gelen.push(z.id); }
    return { kayit: { sira, silinen }, gelen, cakisan, ayni: !!uzak && JSON.stringify({ sira, silinen }) === JSON.stringify({ sira: u.sira, silinen: u.silinen || [] }) };
  }
  // ---- vergi ve masraf tahmini. ABD hissesi (ve ABD fonuyla alınan altın) kazancı lira üstünden yıllık beyan edilir; BIST hissesi ve hisse yoğun fon %0, kripto için özel vergi yok, para piyasası fonunun stopajı getirisinden düşülmüş. ----
  const ayi = g => new Date(g * 864e5).toISOString().slice(0, 7), ayEk = (a, n) => { const [y, m] = a.split("-").map(Number); return new Date(Date.UTC(y, m - 1 + n, 1)).toISOString().slice(0, 7); };
  function endeks(ufe, al, sat) { // alıştan önceki aydan satıştan önceki aya Yİ-ÜFE artışı; %10'un altındaysa uygulanmaz
    let e = 1; for (let a = ayi(al), s = ayi(sat); a < s; a = ayEk(a, 1)) e *= 1 + ((ufe || {})[a] || 0) / 100;
    return e >= 1.1 ? e : 1;
  }
  const dilimle = (x, d) => { let t = 0, alt = 0; for (const [ust, o] of d) { if (x <= alt) break; t += (Math.min(x, ust || Infinity) - alt) * o; alt = ust; if (!ust) break; } return t; };
  function gercek(F, c, vergi) {
    const T = son(F, "TRY"), bu = bugun(F), g0 = Date.parse(bu) / 864e5, yil = {}, kazanc = (mtl, stl, al, sat) => stl - mtl * (stl > mtl ? Math.min(endeks(vergi.ufe, al, sat), stl / mtl) : 1);
    for (const i of c.islem) if (i.y === "SAT" && abdMi(i.k)) { const y = i.t.slice(0, 4); yil[y] = (yil[y] || 0) + (i.stl ? kazanc(i.mtl, i.stl, i.at, Date.parse(i.t) / 864e5) : (i.kar || 0) * T); }
    const y0 = bu.slice(0, 4); let maliyet = 0, abd = 0, kom = 0;
    for (const [k, h] of Object.entries(c.v)) { const d = deger1(F, k, h); kom += komisyon(c, k); if (abdMi(k)) { abd += d; maliyet += h.m; yil[y0] = (yil[y0] || 0) + kazanc(h.tl || h.m * T, d * T, h.at || Date.parse(h.ilk) / 864e5, g0); } }
    const vTL = Object.values(yil).reduce((t, x) => t + dilimle(Math.max(0, x), vergi.dilim), 0), kur = (c.kurF || 0) / 100 * (maliyet + abd), brut = deger(F, c) - c.baslangic;
    return { brut, vergi: vTL / T, kur, kom, net: brut - vTL / T - kur - kom };
  }
  // ---- ileriye dönük tahmini kâr/zarar (dolar). Aralık: eldeki varlıkların son 1 yıldaki günlük hareketi bugünkü ağırlıklarla birlikte işletilir (birlikte hareket böyle hesaba girer);
  // geçmiş denemede gerçek sonuç 10 seferin yaklaşık 8'inde aralıkta kaldı. Orta değer geçmiş getiriden değil, temkinli uzun dönem varsayımlarından gelir.
  const BEKLENTI = { NDX: .08, XU: .05, GOLD: .04, BTC: 0 }, UFUK = { gun: 1, hafta: 5, ay: 21, ay3: 63, ay6: 126, yil: 252 };
  // Dolar/TL yıllık artış beklentisi: Merkez Bankası anketindeki 12 ay sonrası beklenti ile son 1 yıldaki gerçek artışın ortası; anket alınamazsa onun yerine Türkiye-ABD enflasyon farkı (ABD %2,5 sayılır).
  // 2013-2026 denemesinde 1 yıllık ortalama hata: sabit kur %25, faiz farkı %19, enflasyon farklı eski karışım %17, bu karışım %15; 2023 sonbaharından beri %8 (kur3.py, kur4.py).
  const KUR_HATA = .1; // uzun vadede beklentinin yıllık yanılma payı; aralık böylece geçmişin yaklaşık 10'da 8'ini kapsar
  const gecenYil = F => { const s = F.s.TRY.filter(x => x); return Math.exp(Math.log(son(F, "TRY") / s[0]) * 261 / (F.gunler.length - 1)) - 1; };
  const artis = (F, fon) => { return Math.exp((Math.log(1 + gecenYil(F)) + (fon.kur_anket ? Math.log(1 + fon.kur_anket.artis) : Math.log((1 + fon.enflasyon / 100) / 1.025))) / 2) - 1; };
  function kurBeklenti(F, fon) {
    const s = F.s.TRY.filter(x => x), r = s.slice(1).map((x, i) => Math.log(x / s[i])), o = r.reduce((a, b) => a + b, 0) / r.length, v = r.reduce((a, b) => a + (b - o) ** 2, 0) / r.length * 252, k = son(F, "TRY"), m = Math.log(1 + artis(F, fon));
    return Object.entries(UFUK).map(([ad, g]) => { const T = g / 252, e = 1.28 * Math.sqrt(v * T + (KUR_HATA * T) ** 2); return { ad, d: k, kotu: k * Math.exp(m * T - e), orta: k * Math.exp(m * T), iyi: k * Math.exp(m * T + 1.5 * e) }; }); // sert hareketler hep yukarı olduğundan üst uç daha geniş
  }
  function beklenti(F, c, fon, tl) { // tl: kazanç liradan hesaplanır, sonuç yine bugünkü kurla dolar karşılığıdır
    const d = deger(F, c); if (!(d > 0) || !Object.keys(c.v).length) return null;
    const getiri = k => { const s = F.s[k] || [], r = []; let o = null, n = 0; for (const p of s) { r.push(o && p ? (n++, p / o - 1) : 0); if (p) o = p; } return [r, n]; };
    const top = [], kur = F.s.TRY.map((x, i, a) => i && x && a[i - 1] ? x / a[i - 1] - 1 : 0), ar = artis(F, fon); const pay = {}; let mu = 0, dis = 0, toplamW = 0; // dis: kurdaki sürprizden etkilenen pay
    for (const [k, h] of Object.entries(c.v)) {
      const t = seri(k), w = (deger1(F, k, h) + h.b) / d, kv = k.startsWith("N:") || vk(k) && !t.startsWith("B:") ? "NDX" : vk(k) ? "XU" : kova(k); let [r, n] = getiri(t);
      if (n < 120 && t !== kv) { const kat = kv === "NDX" ? 2.5 : 1.5; r = getiri(kv)[0].map(x => x * kat); } // yeni halka açılan: geçmişi kısa, endeksten oynak sayılır
      r.forEach((x, i) => { top[i] = (top[i] || 0) + w * (tl ? (1 + x) * (1 + (kur[i] || 0)) - 1 : x); }); toplamW += w; if ((kv === "FON") !== !!tl) dis += w;
      const y = kv === "FON" ? (1 + fon.net_yil) / (1 + ar) - 1 : BEKLENTI[kv] ?? 0; mu += w * (tl ? (1 + y) * (1 + ar) - 1 : y); const q = pay[kv] ||= { d: 0, y }; q.d += w * d; // pay: anlatımdaki örnek için, hep dolar
    }
    if (tl) { const n = 1 - toplamW; kur.forEach((x, i) => { top[i] = (top[i] || 0) + n * x; }); mu += n * ar; dis += n; } // nakit dolar durur; kaldıraç borcu da dolardır
    const r = top.slice(1), ort = r.reduce((a, b) => a + b, 0) / r.length, v = r.reduce((a, b) => a + (b - ort) ** 2, 0) / r.length * 252;
    return Object.assign(Object.entries(UFUK).map(([ad, g]) => { const T = g / 252, m = (Math.log(1 + mu) - v / 2) * T, s = 1.28 * Math.sqrt(v * T + (.05 * T) ** 2 + (dis * KUR_HATA * T) ** 2), q = x => Math.exp(x) - 1; return { ad, orta: d * q(m + v * T / 2), kotu: d * q(m - s), iyi: d * q(m + s), d }; }), { pay, ar });
  }
  // ---- aylık özet: ay "2027-01". Değer izi (c.iz), eklenen para ve o ayın işlemlerinden hesaplanır; her şey dolar. ----
  function ayOzet(F, c, ay) {
    const ic = c.iz.filter(z => z[0].slice(0, 7) === ay), once = c.iz.filter(z => z[0].slice(0, 7) < ay).pop(); if (!ic.length) return null;
    const bitti = ay < bugun(F).slice(0, 7), ilkG = once ? once[0] : ic[0][0], sonG = bitti ? ic[ic.length - 1][0] : bugun(F), giris = (Array.isArray(c.giris) ? c.giris : []).reduce((t, [g, d]) => t + (g > ilkG && g <= sonG ? d : 0), 0);
    const bas = once ? once[1] : c.baslangic - girisSonra(c, ic[0][0]) , son1 = bitti ? ic[ic.length - 1][1] : deger(F, c), kar = son1 - bas - giris, G = F.gunler;
    const fiyat = (k, g) => { const s = F.s[seri(k)]; if (!s) return null; for (let i = G.length - 1; i >= 0; i--) if (G[i] <= g && s[i] != null) return s[i]; return null; }, sonP = k => bitti ? fiyat(k, sonG) : son(F, k);
    const l = {}, ayIs = c.islem.filter(i => (once ? i.t > ilkG : i.t >= ilkG) && i.t <= sonG), sonra = c.islem.filter(i => i.t > sonG);
    for (const k of new Set([...Object.keys(c.v), ...c.islem.map(i => i.k)])) {
      if (k.includes("@")) continue; // kaldıraçlı Bitcoin'in ay içi payı ayrılamaz, toplamda yer alır
      let u = c.v[k] ? c.v[k].u : 0; const net = (q, n) => q.filter(i => i.k === k).reduce((t, i) => t + (i.y === "AL" ? 1 : -1) * (n === "u" ? i.u || 0 : i.d), 0);
      u -= net(sonra, "u"); const u0 = Math.max(0, u - net(ayIs, "u")), p0 = fiyat(k, ilkG), p1 = sonP(k); if (p1 == null || (u0 > 1e-9 && p0 == null)) continue;
      const x = Math.max(0, u) * p1 - u0 * (p0 || 0) - net(ayIs, "d"); if (Math.abs(x) > 0.01) l[k] = x;
    }
    const s = Object.entries(l).sort((a, b) => b[1] - a[1]), nd = [fiyat("NDX", ilkG), sonP("NDX")];
    return { ay, bitti, bas, son: son1, giris, kar, oran: kar / Math.max(1, bas + giris), ndx: nd[0] ? nd[1] / nd[0] - 1 : null, iyi: s.filter(a => a[1] > 0).slice(0, 3), kotu: s.filter(a => a[1] < 0).slice(-3).reverse(), islem: ayIs.length, kom: ayIs.reduce((t, i) => t + (i.kom || 0), 0) };
  }
  g.Cuzdan = { canliKur, damgala, birlestir, gercek, endeks, dilimle, ayOzet, beklenti, kurBeklenti, gecenYil, buyukluk, hedefle, TEMEL, kova, seri, son, kapanis, bugun, komisyon, yeni, deger1, deger, al, sat, alKaynakli, alinabilir, kaynaklar, urune, guncelle, izle, emirler, uygula, otoKarar, otoUygula, vk, parabol, vkCikis, vkEmirler, vkUygula, asil, bagli, kendi, dolar, hemen, asagiMi, ayrilabilir, emirVer, emirIptal, paraEkle, girisSonra, emirIsle };
})(typeof window === "undefined" ? globalThis : window);
