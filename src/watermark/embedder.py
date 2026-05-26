import struct
from pathlib import Path

import numpy as np
from PIL import Image


def zinojums_uz_bitiem(zinojums: str) -> np.ndarray:
    kodets = zinojums.encode("utf-8")
    biti = []
    for b in struct.pack(">H", len(kodets)) + kodets:
        for i in range(7, -1, -1):
            biti.append((b >> i) & 1)
    return np.array(biti, dtype=np.uint8)


def biti_uz_zinojumu(biti: np.ndarray) -> str:
    try:
        garums = int("".join(map(str, biti[:16])), 2)
        baiti = [
            int("".join(map(str, biti[16 + i:16 + i + 8])), 2)
            for i in range(0, garums * 8, 8)
            if len(biti[16 + i:16 + i + 8]) == 8
        ]
        return bytes(baiti).decode("utf-8", errors="replace")
    except Exception:
        return ""


def _rgb_uz_ycbcr(a: np.ndarray) -> tuple:
    R, G, B = (a[:, :, c].astype(np.float64) for c in range(3))
    Y  =  0.299   * R + 0.587   * G + 0.114   * B
    Cb = -0.16874 * R - 0.33126 * G + 0.5     * B + 128.0
    Cr =  0.5     * R - 0.41869 * G - 0.08131 * B + 128.0
    return Y, Cb, Cr


def _ycbcr_uz_rgb(Y: np.ndarray, Cb: np.ndarray, Cr: np.ndarray) -> np.ndarray:
    R = Y + 1.402   * (Cr - 128.0)
    G = Y - 0.34414 * (Cb - 128.0) - 0.71414 * (Cr - 128.0)
    B = Y + 1.772   * (Cb - 128.0)
    return np.clip(np.stack([R, G, B], axis=2), 0, 255)


class Iegulditajs:

    def __init__(self, metode: str = "dct", stiprums: float = 0.12, atkartojumi: int = 7):
        if metode not in ("lsb", "dct", "dwt"):
            raise ValueError(f"Nezināma metode: {metode}. Izvēlies: lsb, dct, dwt")
        self.metode      = metode
        self.stiprums    = stiprums
        self.atkartojumi = atkartojumi

    def iegult(self, attels: Image.Image, zinojums: str, cels: str = None) -> Image.Image:
        a    = np.array(attels.convert("RGB"), dtype=np.float64)
        biti = zinojums_uz_bitiem(zinojums)
        if self.atkartojumi > 1:
            if self.metode == "dct":
                n    = (2 + 32) * 8
                biti = np.tile(
                    np.append(biti, np.zeros(max(0, n - len(biti)), np.uint8))[:n],
                    self.atkartojumi)
            else:
                biti = np.repeat(biti, self.atkartojumi)
        metodes = {"lsb": self._iegult_lsb, "dct": self._iegult_dct, "dwt": self._iegult_dwt}
        rezultats = np.clip(metodes[self.metode](a, biti), 0, 255).astype(np.uint8)
        img = Image.fromarray(rezultats, "RGB")
        if cels:
            Path(cels).parent.mkdir(parents=True, exist_ok=True)
            img.save(cels)
        return img

    def _iegult_lsb(self, a: np.ndarray, biti: np.ndarray) -> np.ndarray:
        r  = a.copy().astype(np.uint8)
        pl = r[:, :, 0].flatten()
        if len(biti) > len(pl):
            raise ValueError("Ziņojums pārāk garš")
        pl[:len(biti)] = (pl[:len(biti)] & 0xFE) | biti
        r[:, :, 0] = pl.reshape(r.shape[:2])
        return r.astype(np.float64)

    def _iegult_dct(self, a: np.ndarray, biti: np.ndarray) -> np.ndarray:
        from scipy.fft import dct, idct
        r = a.copy()
        Y, Cb, Cr = _rgb_uz_ycbcr(r)
        h, w  = Y.shape
        delta = self.stiprums * 50
        b = 0
        for ri in range(0, h - 7, 8):
            for ci in range(0, w - 7, 8):
                if b >= len(biti):
                    break
                D = dct(dct(Y[ri:ri+8, ci:ci+8].copy().T, norm="ortho").T, norm="ortho")
                D[4, 2] = (abs(D[4, 2]) + delta) * (1 if biti[b] else -1)
                Y[ri:ri+8, ci:ci+8] = idct(idct(D.T, norm="ortho").T, norm="ortho")
                b += 1
        return _ycbcr_uz_rgb(Y, Cb, Cr)

    def _iegult_dwt(self, a: np.ndarray, biti: np.ndarray) -> np.ndarray:
        try:
            import pywt
        except ImportError:
            return self._iegult_dct(a, biti)
        r = a.copy()
        Y, Cb, Cr = _rgb_uz_ycbcr(r)
        LL, (LH, HL, HH) = pywt.dwt2(Y, "haar")
        delta = self.stiprums * 30

        def _mod(josla):
            pl = josla.flatten()
            for i, b in enumerate(biti):
                if i >= len(pl):
                    break
                pl[i] = (abs(pl[i]) + delta) * (1 if b else -1)
            return pl.reshape(josla.shape)

        Y_wm = pywt.idwt2((LL, (_mod(LH), _mod(HL), HH)), "haar")
        return _ycbcr_uz_rgb(Y_wm[:Y.shape[0], :Y.shape[1]], Cb, Cr)
