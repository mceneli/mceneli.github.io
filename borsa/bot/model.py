"""NASDAQ 100 yükselme olasılığı: dört vade için küçük, düzenlileştirilmiş lojistik regresyon."""
import numpy as np, pandas as pd

VADELER = {"gun": 1, "hafta": 5, "ay": 21, "yil": 252}

def ozellikler(ndx, vix, tnx, irx):
    """Her satır yalnız o günün kapanışına kadar bilinen veriyi kullanır."""
    v, t, k = (s.reindex(ndx.index, method="ffill") for s in (vix, tnx, irx))
    r = np.log(ndx).diff()
    oyn = r.rolling(21).std()
    X = pd.DataFrame({
        "ort200": np.log(ndx / ndx.rolling(200).mean()),
        "zirve": ndx / ndx.rolling(252).max() - 1,
        "ay1": np.log(ndx).diff(21),
        "yil1": np.log(ndx).diff(252),
        "gun1": r, "hafta1": np.log(ndx).diff(5),
        "oynaklik": np.log(oyn),
        "vix": np.log(v),
        "faizDegisim": t.diff(63),
        "egri": t - k,
    })
    return X.dropna()

def _egit(X, y, l2):
    X1 = np.c_[np.ones(len(X)), X]
    w = np.zeros(X1.shape[1]); m = y.mean(); w[0] = np.log(m / (1 - m))
    R = np.eye(len(w)) * l2 * len(X); R[0, 0] = 0
    for _ in range(12):
        p = 1 / (1 + np.exp(-X1 @ w))
        H = (X1 * (p * (1 - p))[:, None]).T @ X1 + R
        d = np.linalg.solve(H, X1.T @ (p - y) + R @ w); w -= d
        if abs(d).max() < 1e-7: break
    return w

def olasilik(X, y, x, l2=0.1):
    """X,y ile eğit, x satırları için olasılık ver. Ölçekleme yalnız eğitim verisinden."""
    mu, sd = X.mean(0), X.std(0) + 1e-12
    w = _egit((X - mu) / sd, y, l2)
    z = np.clip((np.atleast_2d(x) - mu) / sd, -3, 3)
    return 1 / (1 + np.exp(-(w[0] + z @ w[1:])))

def hedef(ndx, h):
    f = ndx.shift(-h) / ndx - 1
    return (f > 0).astype(float).where(f.notna())

def gecmis_sinav(ndx, X, h, bas=2005, l2=0.1):
    """İleri yürüyen sınav: her yıl yalnız o yıldan ÖNCE sonucu belli olan günlerle eğitilir."""
    y = hedef(ndx, h).reindex(X.index); cikti = []
    for yil in range(bas, X.index[-1].year + 1):
        ilk = X.index.searchsorted(pd.Timestamp(yil, 1, 1))
        tr = slice(0, max(0, ilk - h)); te = X.index.year == yil
        if ilk - h < 500 or not te.any(): continue
        yt = y.values[tr]
        cikti.append(pd.DataFrame({"p": olasilik(X.values[tr], yt, X.values[te], l2), "taban": yt.mean(),
                                   "y": y.values[te]}, X.index[te]))
    return pd.concat(cikti).dropna()
