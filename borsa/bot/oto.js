// Otomatik yönetimi açık cüzdanları uygulama kapalıyken günde bir kez işler. Kullanım: node oto.js <veri klasörü> <canlı klasörü>
// Anahtar yalnız FIREBASE_KEY gizli ayarından gelir. Günlükler herkese açık olduğundan yalnız sayılar yazılır, cüzdan bilgisi asla.
// Çıkış: 0 = bugünlük tamam (ya da kurulum yok), 3 = ABD borsası kapalı, sonra yeniden bak, 1 = hata.
const fs = require("fs"), crypto = require("crypto"); require("../cuzdan.js"); const C = globalThis.Cuzdan;

const PROJE = "borsa-45bc0", HESAP = ""; // gizli değildir
// Telefonda kopyalanırken bozulmuş olabilir (eksik süslü ayraç, kıvrık tırnak, gerçek satır sonu): gereken üç alan ayıklanır.
function anahtar(s) {
  try { const a = JSON.parse(s); if (a.private_key && a.client_email) return a; } catch (e) { }
  const t = s.replace(/[\u201c\u201d\u201e\u00ab\u00bb]/g, '"'), al = n => (t.match(new RegExp('"?' + n + '"?\\s*:\\s*"([^"]+)"')) || [])[1];
  const a = { project_id: al("project_id"), client_email: al("client_email"), private_key: (al("private_key") || "").replace(/\\n/g, "\n") };
  if (!a.private_key) { // yalnız anahtarın kendisi yapıştırılmış: gizli olmayan iki bilgi aşağıdan tamamlanır
    const g = s.replace(/-----[A-Z ]+-----/g, "").replace(/\\n/g, "").replace(/[^A-Za-z0-9+/=]/g, ""), pem = "-----BEGIN PRIVATE KEY-----\n" + g.replace(/(.{64})/g, "$1\n") + "\n-----END PRIVATE KEY-----\n";
    try { crypto.createPrivateKey(pem); a.private_key = pem; console.log("FIREBASE_KEY yalnız anahtarın kendisi, geçerli"); } catch (e) { console.log("FIREBASE_KEY tek başına geçerli bir anahtar değil"); }
    a.project_id ||= PROJE; a.client_email ||= HESAP;
  }
  if (!a.project_id || !a.client_email || !/BEGIN PRIVATE KEY[\s\S]+END PRIVATE KEY/.test(a.private_key)) { // neyin eksik olduğu yazılır, içerik asla
    console.log("FIREBASE_KEY eksik ya da yanlış. uzunluk:", s.length, "proje:", !!a.project_id, "hesap:", !!a.client_email, "anahtar başı:", /BEGIN PRIVATE KEY/.test(s), "anahtar sonu:", /END PRIVATE KEY/.test(s), "web ayarı mı:", /apiKey/.test(s)); throw new Error("anahtar biçimi");
  }
  return a;
}

async function main(veri, canli) {
  const DEN = process.env.FIRESTORE_EMULATOR_HOST; if (!DEN && !process.env.FIREBASE_KEY) { console.log("otomatik yönetim: anahtar yok"); return 0; }
  const oku = (a, b) => JSON.parse(fs.readFileSync(a + "/" + b, "utf8")), V = oku(veri, "veri.json"), F = oku(veri, "fiyat.json"), P = oku(canli, "canli.json");
  const dk = Date.now() / 6e4, bugun = new Date().toISOString().slice(0, 10);
  const dene = process.argv.includes("dene"); // yalnız bağlantıyı dener
  if (!dene && !(P.f.NDX && dk - P.f.NDX[2] < 60) && !process.env.ZORLA) { console.log("otomatik yönetim: ABD borsası kapalı"); return 3; }
  C.canliKur(F, P);

  let proje, jeton;
  if (DEN) { proje = process.env.PROJE || "demo-borsa"; jeton = "owner"; } else {
    const a = anahtar(process.env.FIREBASE_KEY); proje = a.project_id; const t = Math.floor(Date.now() / 1e3), b = x => Buffer.from(JSON.stringify(x)).toString("base64url");
    const g = b({ alg: "RS256", typ: "JWT" }) + "." + b({ iss: a.client_email, scope: "https://www.googleapis.com/auth/datastore https://www.googleapis.com/auth/firebase.readonly", aud: "https://oauth2.googleapis.com/token", iat: t, exp: t + 3600 });
    const y = await fetch("https://oauth2.googleapis.com/token", { method: "POST", body: new URLSearchParams({ grant_type: "urn:ietf:params:oauth:grant-type:jwt-bearer", assertion: g + "." + crypto.sign("sha256", Buffer.from(g), a.private_key).toString("base64url") }) });
    if (!y.ok) throw new Error("giriş " + y.status); jeton = (await y.json()).access_token;
  }
  const KOK = (DEN ? "http://" + DEN : "https://firestore.googleapis.com") + "/v1/", DOK = `projects/${proje}/databases/(default)/documents`;
  const iste = (u, o = {}) => fetch(KOK + u, { ...o, headers: { Authorization: "Bearer " + jeton, "Content-Type": "application/json" } });
  const q = await iste(DOK + ":runQuery", { method: "POST", body: JSON.stringify({ structuredQuery: { from: [{ collectionId: "cuzdanlar" }], where: { fieldFilter: { field: { fieldPath: "oto" }, op: "EQUAL", value: { booleanValue: true } } } } }) });
  if (!q.ok) throw new Error("okuma " + q.status);
  if (dene) { console.log("otomatik yönetim: veritabanına bağlanıldı");
    if (!DEN) try { // kişiye özel erişim kuralı yayımlanmış mı
      const R = "https://firebaserules.googleapis.com/v1/", al = async u => { const y = await fetch(R + u, { headers: { Authorization: "Bearer " + jeton } }); if (!y.ok) throw new Error(y.status); return y.json(); };
      const k = (await al((await al(`projects/${proje}/releases/cloud.firestore`)).rulesetName)).source.files.map(a => a.content).join("\n").replace(/\s+/g, " ");
      console.log("erişim kuralı:", /match \/cuzdanlar\/\{kisi\}/.test(k) && /request\.auth\.uid == kisi/.test(k) ? "tamam" : "EKSİK", /if true|request\.time/.test(k) ? "HERKESE AÇIK" : "");
    } catch (e) { console.log("erişim kuralı okunamadı", e.message); }
    return 0; }
  let kisi = 0, islem = 0, hata = 0;
  for (const { document: ilk } of await q.json()) if (ilk) {
    let d = ilk, tamam = false;
    for (let i = 0; i < 3 && !tamam; i++) try {
      if (i) { const y = await iste(ilk.name); if (!y.ok) break; d = await y.json(); }
      if (((d.fields.gun || {}).stringValue || "") === bugun) { tamam = true; break; } // bugün işlendi
      const x = JSON.parse(d.fields.veri.stringValue); let n = 0;
      x.sira = x.sira.map(c => {
        if (!c.oto || !c.oto.acik) return c; const y = JSON.stringify(c);
        try {
          const n0 = c.islem.length; C.urune(F, c, V.endeks);
          C.guncelle(F, c, (c.emir || []).map(e => C.seri(String(e.k)))); // bekleyen limit ve stop emirlerine telefon bakar
          C.otoUygula(F, c, V.dagilim.hedef, V); C.izle(F, c); C.damgala(c); n += c.islem.length - n0; return c;
        } catch (e) { hata++; return JSON.parse(y); }
      });
      const y = await iste(DOK + ":commit", { method: "POST", body: JSON.stringify({ writes: [{ update: { name: d.name, fields: { veri: { stringValue: JSON.stringify(x) }, gun: { stringValue: bugun } } }, updateMask: { fieldPaths: ["veri", "gun"] }, currentDocument: { updateTime: d.updateTime } }] }) });
      if (y.ok) { tamam = true; kisi++; islem += n; } // değilse telefon aynı anda yazmıştır: yeniden oku
    } catch (e) { }
    if (!tamam) hata++;
  }
  console.log(`otomatik yönetim: ${kisi} kişi, ${islem} işlem, ${hata} hata`); return hata ? 1 : 0;
}
main(process.argv[2], process.argv[3]).then(k => process.exit(k), e => { console.log("otomatik yönetim hatası:", e.name, /^(giriş|okuma) \d+$/.test(e.message) ? e.message : ""); process.exit(1); });
