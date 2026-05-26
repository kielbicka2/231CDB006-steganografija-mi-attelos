import numpy as np
from PIL import Image


class MetrikuVertetajs:

    def novertet(self, originals, udenszimets) -> dict:
        o = self._ieladet(originals)
        u = self._ieladet(udenszimets)
        if o.shape != u.shape:
            raise ValueError(f"Attēlu izmēri nesakrīt: {o.shape} vs {u.shape}")
        return {"psnr": self.psnr(o, u), "ssim": self.ssim(o, u), "mse": self.mse(o, u)}

    def _ieladet(self, avots) -> np.ndarray:
        if isinstance(avots, (str, bytes)):
            return np.array(Image.open(avots).convert("RGB"), dtype=np.float64)
        if isinstance(avots, Image.Image):
            return np.array(avots.convert("RGB"), dtype=np.float64)
        return avots.astype(np.float64)

    def mse(self, o: np.ndarray, u: np.ndarray) -> float:
        return float(np.mean((o - u) ** 2))

    def psnr(self, o: np.ndarray, u: np.ndarray) -> float:
        m = self.mse(o, u)
        return float("inf") if m == 0 else float(10 * np.log10(255.0 ** 2 / m))

    def ssim(self, o: np.ndarray, u: np.ndarray) -> float:
        try:
            from skimage.metrics import structural_similarity
            return float(np.mean([
                structural_similarity(o[:, :, c], u[:, :, c], data_range=255.0)
                for c in range(3)
            ]))
        except ImportError:
            return self._ssim_vienkarss(o, u)

    def _ssim_vienkarss(self, x: np.ndarray, y: np.ndarray) -> float:
        C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
        mx, my  = x.mean(), y.mean()
        num = (2 * mx * my + C1) * (2 * np.mean((x - mx) * (y - my)) + C2)
        den = (mx**2 + my**2 + C1) * (x.std()**2 + y.std()**2 + C2)
        return float(num / den)

    def ber(self, originalie: np.ndarray, izvilktie: np.ndarray) -> float:
        n = min(len(originalie), len(izvilktie))
        return 1.0 if n == 0 else float(np.sum(originalie[:n] != izvilktie[:n]) / n)

    def bitu_precizitate(self, originalie: np.ndarray, izvilktie: np.ndarray) -> float:
        return 1.0 - self.ber(originalie, izvilktie)
