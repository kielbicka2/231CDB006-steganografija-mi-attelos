import numpy as np
from PIL import Image

from src.watermark.embedder import biti_uz_zinojumu, _rgb_uz_ycbcr


class Izvelcejs:

    _BLOKA_SLIEKSNIS = 0.5

    def __init__(self, metode: str = "dct", stiprums: float = 1.0,
                 zinojuma_garums: int = 32, atkartojumi: int = 7):
        self.metode          = metode
        self.stiprums        = stiprums
        self.zinojuma_garums = zinojuma_garums
        self.atkartojumi     = atkartojumi

    def izvilkt(self, avots, rotacija_cb=None) -> dict:
        from src.watermark.metadata import parset_zinojumu
        attels   = (Image.open(avots) if isinstance(avots, str) else avots).convert("RGB")
        kop_biti = (2 + self.zinojuma_garums) * 8
        nepiec   = kop_biti * self.atkartojumi

        def _dekodet(img: Image.Image, nobide: int = 0):
            a = np.array(img, dtype=np.float64)
            if self.metode == "lsb":
                neapstr = self._izvilkt_lsb(a, nepiec)
            elif self.metode == "dct":
                neapstr = self._izvilkt_dct(a, nepiec, nobide)
            else:
                neapstr = self._izvilkt_dwt(a, nepiec)
            n    = len(neapstr) // self.atkartojumi
            biti = (neapstr[:n * self.atkartojumi]
                    .reshape(n, self.atkartojumi)
                    .sum(axis=1) > self.atkartojumi / 2
                    ).astype(np.uint8) if n > 0 else neapstr[:kop_biti]
            return biti_uz_zinojumu(biti), biti

        def _meginat_merogus(img: Image.Image):
            w, h = img.size
            for m in [0.5, 1.0, 0.75, 2.0, 1.5, 0.25]:
                t = img if m == 1.0 else img.resize(
                    (max(8, int(w * m)), max(8, int(h * m))), Image.LANCZOS)
                z, b = _dekodet(t)
                p = parset_zinojumu(z)
                if p["derīgs"]:
                    return {"ziņojums": z, "biti": b, "parsēts": p}
            return None

        def _meginat_nobides(img: Image.Image):
            a = np.array(img)
            h, w = a.shape[:2]
            for merkis in [512, 640, 768, 1024]:
                if merkis < w or merkis < h:
                    continue
                pt = (merkis - h) // 2
                pl = (merkis - w) // 2
                papild = np.pad(a,
                                ((pt, merkis - h - pt), (pl, merkis - w - pl), (0, 0)),
                                mode="constant", constant_values=0)
                nb = ((pt // 8) * (merkis // 8) + (pl // 8)) % kop_biti
                for nobide in ([0, (kop_biti - nb) % kop_biti] if nb else [0]):
                    z, b = _dekodet(Image.fromarray(papild.astype(np.uint8)), nobide)
                    p = parset_zinojumu(z)
                    if p["derīgs"]:
                        return {"ziņojums": z, "biti": b, "parsēts": p}
            for pt in range(0, 16, 2):
                for pl in range(0, 16, 2):
                    papild = np.pad(a, ((pt, 0), (pl, 0), (0, 0)), mode="edge")
                    ph = (papild.shape[0] // 8) * 8
                    pw = (papild.shape[1] // 8) * 8
                    z, b = _dekodet(Image.fromarray(papild[:ph, :pw].astype(np.uint8)))
                    p = parset_zinojumu(z)
                    if p["derīgs"]:
                        return {"ziņojums": z, "biti": b, "parsēts": p}
            return None

        for pakape in [0, 90, 180, 270]:
            if rotacija_cb:
                rotacija_cb(pakape)
            kandidats = (attels if pakape == 0
                         else attels.rotate(pakape, expand=False, fillcolor=(0, 0, 0)))
            z, b = _dekodet(kandidats)
            p    = parset_zinojumu(z)
            if not p["derīgs"]:
                r = _meginat_merogus(kandidats)
                if r:
                    p, z, b = r["parsēts"], r["ziņojums"], r["biti"]
            if not p["derīgs"]:
                r = _meginat_nobides(kandidats)
                if r:
                    p, z, b = r["parsēts"], r["ziņojums"], r["biti"]
            if p["derīgs"]:
                return {
                    "atrasts":  True,
                    "ziņojums": z,
                    "ticamība": self._ticamiba(b),
                    "biti":     b,
                    "rotācija": (360 - pakape) % 360,
                    "parsēts":  p,
                }

        return {
            "atrasts":  False,
            "ziņojums": "",
            "ticamība": 0.0,
            "biti":     np.array([]),
            "rotācija": None,
            "parsēts":  {"derīgs": False},
        }

    def _izvilkt_lsb(self, a: np.ndarray, n: int) -> np.ndarray:
        return (a[:, :, 0].astype(np.uint8).flatten()[:n] & 1).astype(np.uint8)

    def _izvilkt_dct(self, a: np.ndarray, n: int, nobide: int = 0) -> np.ndarray:
        from scipy.fft import dct
        Y, _, _ = _rgb_uz_ycbcr(a)
        h, w  = Y.shape
        kop   = (2 + self.zinojuma_garums) * 8
        b1    = np.zeros(kop, dtype=np.float64)
        bw    = np.zeros(kop, dtype=np.float64)
        bi    = 0
        for ri in range(0, h - 7, 8):
            for ci in range(0, w - 7, 8):
                if bi >= n:
                    break
                bloks = Y[ri:ri+8, ci:ci+8]
                if np.var(bloks) >= self._BLOKA_SLIEKSNIS:
                    D   = dct(dct(bloks.T, norm="ortho").T, norm="ortho")
                    poz = (bi + nobide) % kop
                    b1[poz] += int(D[4, 2] > 0)
                    bw[poz] += 1
                bi += 1
            if bi >= n:
                break
        mask    = bw > 0
        balsoti = np.where(mask, (b1 / np.where(mask, bw, 1) > 0.5).astype(np.uint8), 0)
        return np.repeat(balsoti, self.atkartojumi)[:n]

    def _izvilkt_dwt(self, a: np.ndarray, n: int) -> np.ndarray:
        try:
            import pywt
        except ImportError:
            return self._izvilkt_dct(a, n)
        Y, _, _ = _rgb_uz_ycbcr(a)
        _, (LH, HL, _) = pywt.dwt2(Y, "haar")
        b_lh = (LH.flatten()[:n] > 0).astype(int)
        b_hl = (HL.flatten()[:n] > 0).astype(int)
        return ((b_lh + b_hl) >= 1).astype(np.uint8)[:n]

    def _ticamiba(self, biti: np.ndarray) -> float:
        if len(biti) < 16:
            return 0.0
        try:
            g = int("".join(map(str, biti[:16])), 2)
            return 0.85 if 1 <= g <= self.zinojuma_garums else (0.1 if g == 0 else 0.3)
        except Exception:
            return 0.0
