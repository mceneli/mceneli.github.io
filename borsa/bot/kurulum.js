// Bir kerelik Firebase kurulumu: siteye giriş izni ve kişiye özel erişim kuralı. Var olanı bozmaz, yalnız eksiği ekler. oto.js "dene" ile çağırır.
const ALAN = "mceneli.github.io", KURAL = `rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /kayitlar/{no} {
      allow get, delete: if no.matches('^[A-Za-z0-9_-]{32}$');
      allow create, update: if no.matches('^[A-Za-z0-9_-]{32}$')
        && request.resource.data.keys().hasOnly(['veri', 'oto', 'zaman', 'gun'])
        && request.resource.data.veri is string && request.resource.data.veri.size() < 900000
        && request.resource.data.oto is bool;
    }
  }
}
`;
module.exports = async (proje, jeton) => {
  const iste = async (u, yontem = "GET", g) => { const y = await fetch(u, { method: yontem, headers: { Authorization: "Bearer " + jeton, "Content-Type": "application/json", "x-goog-user-project": proje }, body: g && JSON.stringify(g) }); if (!y.ok) throw new Error(y.status); return y.json(); };
  try {
    const A = `https://identitytoolkit.googleapis.com/admin/v2/projects/${proje}/config`, a = await iste(A), l = a.authorizedDomains || [];
    if (l.includes(ALAN)) console.log("kurulum: adres izni zaten var"); else { await iste(A + "?updateMask=authorizedDomains", "PATCH", { authorizedDomains: [...l, ALAN] }); console.log("kurulum: adres izni eklendi"); }
  } catch (e) { console.log("kurulum: adres izni yapılamadı", e.message); }
  try {
    const R = `https://firebaserules.googleapis.com/v1/`, ad = `projects/${proje}/releases/cloud.firestore`; let eski = null;
    try { eski = (await iste(R + (await iste(R + ad)).rulesetName)).source.files.map(f => f.content).join("\n"); } catch (e) { if (e.message !== "404") throw e; }
    const sade = s => (s || "").replace(/\s+/g, ""); if (sade(eski) === sade(KURAL)) { console.log("kurulum: erişim kuralı zaten tamam"); return; }
    const yeni = await iste(`${R}projects/${proje}/rulesets`, "POST", { source: { files: [{ name: "firestore.rules", content: KURAL }] } });
    if (eski === null) await iste(`${R}projects/${proje}/releases`, "POST", { name: ad, rulesetName: yeni.name }); else await iste(R + ad, "PATCH", { release: { name: ad, rulesetName: yeni.name } });
    console.log("kurulum: erişim kuralı yayımlandı");
  } catch (e) { console.log("kurulum: erişim kuralı yapılamadı", e.message); }
};
