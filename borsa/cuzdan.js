// Sanal cüzdan hesapları. Her şey dolar cinsindendir ve yalnız bu telefonda saklanır.
(function (g) {
  const TEMEL = ["NDX", "XU", "GOLD", "FON", "BTC"];
  const kova = k => k.startsWith("B:") ? "XU" : k.startsWith("N:") ? "NDX" : k.startsWith("ETH") || k.startsWith("BTC") ? "BTC" : k;
  const seri = k => k.split("@")[0];
  // F.canli: gün içi dolar fiyatları {varlik: fiyat}; yoksa son kapanış kullanılır.
  const son = (F, k) => (F.canli && F.canli[seri(k)]) || kapanis(F, k);
  const bugun = F => F.canliGun || F.gunler[F.gunler.length - 1];
  const kapanis = (F, k) => { const s = F.s[seri(k)]; if (!s) return null; for (let i = s.length - 1; i >= 0; i--) if (s[i] != null) return s[i]; return null; };
  const abdMi = k => k === "NDX" || k === "GOLD" || k.startsWith("N:");
  const komisyon = (c, k) => abdMi(k) ? c.komAbd : k.startsWith("B:") || k === "XU" ? c.komBist : 0;
  const yeni = (ad, para) => ({ id: Date.now().toString(36) + Math.random().toString(36).slice(2, 7), ad, baslangic: para, nakit: para, v: {}, islem: [], iz: [], komAbd: 1.5, komBist: 0 });
  const deger1 = (F, k, h) => { const p = son(F, k); return p == null ? h.m : Math.max(0, h.u * p - h.b); };
  const deger = (F, c) => c.nakit + Object.entries(c.v).reduce((t, [k, h]) => t + deger1(F, k, h), 0);

  function al(F, c, k, tutar) { // tutar: komisyon dahil ödenecek dolar
    const kom = komisyon(c, k), p = son(F, k), x = +(k.split("@")[1] || 1);
    if (p == null) return "Bu varlığın fiyatı yok.";
    if (!(tutar > kom)) return "Tutar komisyondan büyük olmalı.";
    if (tutar > c.nakit + 0.005) return "Cüzdanda bu kadar nakit yok.";
    const net = tutar - kom, gun = F.gunler[F.gunler.length - 1], h = c.v[k] || { u: 0, b: 0, m: 0, ilk: bugun(F) };
    h.u += net * x / p; h.b += net * (x - 1); h.m += tutar; h.rg = gun; h.rp = kapanis(F, k);
    c.v[k] = h; c.nakit = Math.max(0, c.nakit - tutar);
    c.islem.unshift({ t: bugun(F), k, y: "AL", d: tutar }); return null;
  }
  function sat(F, c, k, oran) {
    const h = c.v[k]; if (!h) return "Bu varlık cüzdanda yok.";
    oran = Math.min(1, oran); const brut = deger1(F, k, h) * oran, net = Math.max(0, brut - komisyon(c, k));
    const kar = net - h.m * oran;
    c.nakit += net; h.u *= 1 - oran; h.b *= 1 - oran; h.m *= 1 - oran;
    if (oran > 0.999) delete c.v[k];
    c.islem.unshift({ t: bugun(F), k, y: "SAT", d: net, kar }); return null;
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
  function guncelle(F, c) {
    const G = F.gunler, sonG = G[G.length - 1], olay = [];
    for (const [k, h] of Object.entries(c.v)) {
      const s = F.s[seri(k)], i = G.indexOf(h.rg); if (!s) continue;
      if (i >= 0 && s[i] && (k.startsWith("B:") || k.startsWith("N:"))) { const o = h.rp / s[i]; if (Math.abs(o - 1) > 0.04) { h.u *= o; olay.push([k, "bölünme"]); } }
      if (h.b > 0 && i >= 0) for (let j = i + 1; j < G.length; j++) if (s[j] && h.u * s[j] <= h.b) { delete c.v[k]; c.islem.unshift({ t: G[j], k, y: "SIFIRLANDI", d: 0, kar: -h.m }); olay.push([k, "sıfırlandı"]); break; }
    }
    for (const [k, h] of Object.entries(c.v)) { const p = F.canli && F.canli[seri(k)]; if (h.b > 0 && p && h.u * p <= h.b) { delete c.v[k]; c.islem.unshift({ t: bugun(F), k, y: "SIFIRLANDI", d: 0, kar: -h.m }); olay.push([k, "sıfırlandı"]); } }
    while (c.iz.length > 1 && c.iz[c.iz.length - 1][2]) c.iz.pop(); // gün içi değerlerin yerini kesin kapanış alır
    const izSon = c.iz.length ? c.iz[c.iz.length - 1][0] : null;
    if (!izSon) c.iz.push([sonG, c.nakit + Object.entries(c.v).reduce((t, [k, h]) => t + Math.max(0, h.u * (kapanis(F, k) || 0) - h.b), 0)]);
    else for (let j = 0; j < G.length; j++) if (G[j] > izSon) {
      let t = c.nakit; for (const [k, h] of Object.entries(c.v)) { const s = F.s[seri(k)], p = s && s[j]; t += p ? Math.max(0, h.u * p - h.b) : deger1(F, k, h); }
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
  const ikiX = sec => sec && sec.kaldirac && sec.kaldirac.acik && sec.kat2 && sec.kat2.NDX; // 2x kararı açıksa endeksin 2x fonu
  const enAz = (c, k) => Math.max(20, komisyon(c, k) * 100); // komisyon bir alışın %1'ini geçmesin
  function bol(F, c, k, hedefTutar, sec, satilan = []) { // k payını hangi hisselere böleceğiz? Yetmiyorsa endeks.
    let l = ((sec && sec.sepet && sec.sepet[k]) || []).filter(x => son(F, x.k) != null);
    if (satilan.length) { // satılanın yerine sıradaki adayı koy
      const ay = new Set(l.map(x => x.k)), y = (((sec.yedek || {})[k]) || []).filter(a => son(F, a) != null && !ay.has(a) && !c.v[a] && !satilan.includes(a));
      l = l.filter(x => !satilan.includes(x.k));
      for (let i = 0; i < satilan.length && y.length && l.length < 8; i++) l.push({ k: y.shift(), w: k === "XU" ? 0.2 : 0.12, n: "Satılanın yerine" });
    }
    while (l.length) {
      const t = l.reduce((q, x) => q + x.w, 0), i = l.findIndex(x => hedefTutar * x.w / t < enAz(c, x.k)); if (i < 0) { l = l.map(x => ({ ...x, d: hedefTutar * x.w / t })); break; }
      let z = 0; l.forEach((x, j) => { if (x.w <= l[z].w) z = j; }); l = l.filter((_, j) => j !== z);
    }
    return l.length >= 3 ? l : [{ k, d: hedefTutar }];
  }
  function cikisNedeni(F, c, k, sec) {
    const x = c.v[k]; if (!x || !x.oto || k[1] !== ":") return null;
    const a = asil(sec, k), h = a || k;
    if (a && sec && sec.kaldirac && k !== ikiX(sec)) return "2x yerine düz almaya geçiliyor";
    if (sec && sec.uzak && sec.uzak.includes(h)) return "Haberler işinin kötüleştiğini söylüyor";
    if (deger1(F, k, x) < x.m * (1 - (a ? ZARAR2 : ZARAR))) return `%${a ? 35 : 20} zarar sınırını geçti`;
    const gun = (Date.parse(bugun(F)) - Date.parse(x.ilk)) / 864e5;
    if (gun >= SURE && sec && sec.kalir && sec.kalir.length && h !== "NDX" && !sec.kalir.includes(h)) return "Artık güçlü hisseler listesinde değil";
    return null;
  }
  function emirler(F, c, hedef, sec) {
    const V = deger(F, c), e = [], kalan = {}; if (V < 1) return e;
    for (const [k, h] of Object.entries(c.v)) kalan[k] = deger1(F, k, h);
    let bos = c.nakit;
    const satEkle = (k, x, n) => { const d = kalan[k]; x = Math.min(x, d); if (x <= komisyon(c, k)) return; e.push({ y: "SAT", k, d: x, oran: Math.min(1, x / deger1(F, k, c.v[k])), n }); bos += x - komisyon(c, k); kalan[k] = d - x; };
    const grup = k => Object.keys(kalan).filter(a => kova(a) === k && kalan[a] > 0), top = k => grup(k).reduce((t, a) => t + kalan[a], 0);
    const alis = [];
    for (const k of TEMEL) if (k !== "FON") {
      const T = V * (hedef[k] || 0) / 100, hisseli = k === "NDX" || k === "XU";
      const satilan = [];
      for (const a of grup(k)) { const n = cikisNedeni(F, c, a, sec); if (n) { satEkle(a, kalan[a], n); if (!n.includes("geçiliyor")) satilan.push(a); } }
      const fark = top(k) - T; // pay fazlaysa önce endeks, sonra en büyük satılır
      if (fark > V * 0.05 || (!hedef[k] && fark > 1)) { let f = fark; for (const a of grup(k).sort((a, b) => a === k ? -1 : b === k ? 1 : kalan[b] - kalan[a])) { if (f < Math.max(1, V * 0.01) && hedef[k]) break; const x = Math.min(kalan[a], f); satEkle(a, x, "Payı hedefin üstünde"); f -= x; } }
      let liste = [{ k, d: T }];
      if (hisseli && T > 0) {
        liste = bol(F, c, k, T, sec, satilan);
        // Eldeki endeksi hisselere çevir
        if (liste.length > 1 && kalan[k] > komisyon(c, k) * 10 && kalan[k] >= T * 0.2) satEkle(k, kalan[k], "Yerine hisseler alınacak");
        // 2x kararı yeni açıldıysa eldeki hisselerin yarısı 2x endekse geçer
        const iki = ikiX(sec); if (k === "NDX" && liste.some(x => x.k === iki) && !kalan[iki]) for (const a of grup(k)) if (c.v[a].oto && kalan[a] / 2 >= enAz(c, a) * 0.5) satEkle(a, kalan[a] / 2, "Yarısı 2x'e geçiliyor");
      }
      const acik = T - top(k);
      if (acik < 5 || !(top(k) < 0.01 || acik > V * 0.05 || e.some(a => a.y === "SAT" && kova(a.k) === k && a.n !== "Payı hedefin üstünde"))) continue;
      if (liste.length > 1) {
        let g = liste.map(x => ({ ...x, d: Math.max(0, x.d - (kalan[x.k] || 0)) })).filter(x => !e.some(a => a.k === x.k));
        for (let i = 0; i < 9; i++) { const t = g.reduce((q, x) => q + x.d, 0) || 1, o = Math.min(acik / t, 1.5), y = g.filter(x => x.d * o >= enAz(c, x.k) * 0.99); if (y.length === g.length) { g = g.map(x => ({ ...x, d: x.d * o })); break; } g = y; }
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
  g.Cuzdan = { TEMEL, kova, seri, son, kapanis, bugun, komisyon, yeni, deger1, deger, al, sat, alKaynakli, alinabilir, kaynaklar, guncelle, izle, emirler, uygula, asil };
})(typeof window === "undefined" ? globalThis : window);
