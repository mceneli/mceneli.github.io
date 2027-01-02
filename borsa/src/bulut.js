// Google ile giriş ve cüzdanın Firestore'da saklanması. Derleme: npx esbuild borsa/src/bulut.js --bundle --minify --format=esm --outfile=borsa/bulut.js  (npm i firebase@13 esbuild)
import { initializeApp } from "firebase/app";
import { initializeAuth, indexedDBLocalPersistence, browserLocalPersistence, browserPopupRedirectResolver, GoogleAuthProvider, signInWithPopup, signInWithCredential, signOut, connectAuthEmulator } from "firebase/auth";
import { getFirestore, doc, runTransaction, deleteDoc, serverTimestamp, connectFirestoreEmulator } from "firebase/firestore/lite";

export async function baslat(ayar, deneme) {
  const app = initializeApp(ayar), auth = initializeAuth(app, { persistence: [indexedDBLocalPersistence, browserLocalPersistence], popupRedirectResolver: browserPopupRedirectResolver }), db = getFirestore(app);
  if (deneme) { connectAuthEmulator(auth, "http://127.0.0.1:9099", { disableWarnings: true }); connectFirestoreEmulator(db, "127.0.0.1", 8080); }
  await auth.authStateReady();
  const yol = () => doc(db, "cuzdanlar", auth.currentUser.uid);
  return {
    kim: () => auth.currentUser && { uid: auth.currentUser.uid, ad: auth.currentUser.email || auth.currentUser.displayName || "" },
    gir: () => deneme ? signInWithCredential(auth, GoogleAuthProvider.credential(JSON.stringify({ sub: deneme, email: deneme + "@example.com", email_verified: true }))) : signInWithPopup(auth, new GoogleAuthProvider()),
    cik: () => signOut(auth),
    sil: () => deleteDoc(yol()),
    // f(uzaktaki kayıt ya da null) -> yazılacak kayıt ya da null (değişiklik yok). Arada başkası yazarsa baştan denenir.
    esitle: f => runTransaction(db, async t => {
      const s = await t.get(yol()), u = s.exists() ? JSON.parse(s.data().veri) : null, y = f(u);
      if (y) t.set(yol(), { veri: JSON.stringify(y), oto: y.sira.some(c => c.oto && c.oto.acik), zaman: serverTimestamp() }, { merge: true });
    })
  };
}
