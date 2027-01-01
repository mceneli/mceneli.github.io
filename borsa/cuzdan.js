// Sanal cüzdan hesapları. Her şey dolar cinsindendir ve yalnız bu telefonda saklanır.
(function (g) {
  const TEMEL = ["NDX", "XU", "GOLD", "FON", "BTC"];
  const kova = k => k.startsWith("B:") ? "XU" : k.startsWith("N:") ? "NDX" : k.startsWith("ETH") || k.startsWith("BTC") ? "BTC" : k;
  const seri = k => k.split("@")[0];
  const son = (F, k) => { const s = F.s[seri(k)]; if (!s) return null; for (let i = s.length - 1; i >= 0; i--) if (s[i] != null) return s[i]; return null; };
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
    const net = tutar - kom, gun = F.gunler[F.gunler.length - 1], h = c.v[k] || { u: 0, b: 0, m: 0, ilk: gun };
    h.u += net * x / p; h.b += net * (x - 1); h.m += tutar; h.rg = gun; h.rp = p;
    c.v[k] = h; c.nakit = Math.max(0, c.nakit - tutar);
    c.islem.unshift({ t: gun, k, y: "AL", d: tutar }); return null;
  }
  function sat(F, c, k, oran) {
    const h = c.v[k]; if (!h) return "Bu varlık cüzdanda yok.";
    oran = Math.min(1, oran); const brut = deger1(F, k, h) * oran, net = Math.max(0, brut - komisyon(c, k));
    const kar = net - h.m * oran;
    c.nakit += net; h.u *= 1 - oran; h.b *= 1 - oran; h.m *= 1 - oran;
    if (oran > 0.999) delete c.v[k];
    c.islem.unshift({ t: F.gunler[F.gunler.length - 1], k, y: "SAT", d: net, kar }); return null;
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
    const izSon = c.iz.length ? c.iz[c.iz.length - 1][0] : null;
    if (!izSon) c.iz.push([sonG, deger(F, c)]);
    else for (let j = 0; j < G.length; j++) if (G[j] > izSon) {
      let t = c.nakit; for (const [k, h] of Object.entries(c.v)) { const s = F.s[seri(k)], p = s && s[j]; t += p ? Math.max(0, h.u * p - h.b) : deger1(F, k, h); }
      c.iz.push([G[j], t]);
    }
    for (const [k, h] of Object.entries(c.v)) { const p = son(F, k); if (p != null) { h.rg = sonG; h.rp = p; } }
    return olay;
  }
  function izle(F, c) { const g1 = F.gunler[F.gunler.length - 1], d = deger(F, c), z = c.iz[c.iz.length - 1]; if (z && z[0] >= g1) z[1] = d; else c.iz.push([g1, d]); }

  // Hedef dağılıma göre yapılacak işlemler. Küçük sapmalar için işlem önermez.
  function emirler(F, c, hedef) {
    const V = deger(F, c), e = [], kovalar = {}; if (V < 1) return e;
    for (const k of TEMEL) kovalar[k] = 0;
    for (const [k, h] of Object.entries(c.v)) kovalar[kova(k)] += deger1(F, k, h);
    let bos = c.nakit;
    for (const k of TEMEL) if (k !== "FON") { // önce satışlar; fon yalnız alışa para gerekiyorsa bozulur
      let fark = kovalar[k] - V * (hedef[k] || 0) / 100;
      if (fark > V * 0.05 || (!hedef[k] && fark > 1)) {
        const ic = Object.entries(c.v).filter(([a]) => kova(a) === k).map(([a, h]) => [a, deger1(F, a, h)]).sort((a, b) => (a[0] === k ? -1 : b[0] === k ? 1 : b[1] - a[1]));
        for (const [a, d] of ic) { if (fark < 1 || d <= 0) break; const x = Math.min(d, fark); if (x <= komisyon(c, a)) continue; e.push({ y: "SAT", k: a, d: x, oran: x / d }); bos += x - komisyon(c, a); fark -= x; }
      }
    }
    const alis = [];
    for (const k of TEMEL) if (k !== "FON") {
      const acik = V * (hedef[k] || 0) / 100 - kovalar[k];
      if (acik > 0 && (kovalar[k] < 0.01 || acik > V * 0.05) && acik >= 5 && komisyon(c, k) <= acik * 0.02) alis.push({ y: "AL", k, d: acik });
    }
    const fonAcik = V * (hedef.FON || 0) / 100 - kovalar.FON;
    const ihtiyac = alis.reduce((t, a) => t + a.d, 0);
    // Nakit yetmiyorsa eksiği fondan karşıla
    if (ihtiyac > bos + V * 0.01 && c.v.FON && !e.some(a => a.k === "FON")) {
      const f = deger1(F, "FON", c.v.FON), x = Math.min(f, ihtiyac - bos); if (x > 1) { e.push({ y: "SAT", k: "FON", d: x, oran: x / f }); bos += x; }
    }
    const o = ihtiyac > bos ? bos / ihtiyac : 1;
    for (const a of alis) { a.d *= o; if (a.d > 5) { e.push(a); bos -= a.d; } }
    if (bos > Math.max(10, V * 0.01) && (fonAcik > 0 || c.nakit > V * 0.02) && !e.some(a => a.k === "FON")) e.push({ y: "AL", k: "FON", d: bos });
    return e;
  }
  function uygula(F, c, liste) {
    for (const a of liste) { const h = a.y === "SAT" ? sat(F, c, a.k, a.oran) : al(F, c, a.k, Math.min(a.d, c.nakit)); if (h) return h; }
    return null;
  }
  g.Cuzdan = { TEMEL, kova, seri, son, komisyon, yeni, deger1, deger, al, sat, alKaynakli, alinabilir, kaynaklar, guncelle, izle, emirler, uygula };
})(typeof window === "undefined" ? globalThis : window);
