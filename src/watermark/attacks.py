import io

import numpy as np
from PIL import Image, ImageFilter


def _ieladet(avots) -> Image.Image:
    return (Image.open(avots) if isinstance(avots, str) else avots).convert("RGB")


class UzbrukumuSimulators:

    VISI = [
        "jpeg_q90", "jpeg_q75", "jpeg_q50",
        "izmers_puse", "izmers_ceturtdala",
        "troksnis_gauss", "troksnis_sals_pipari",
        "blur_viegls", "blur_videjs",
        "apgriesana_5pct", "rotacija_1gr",
    ]

    def iegut_uzbrukumus(self, izvele: str = "all") -> dict:
        grupas = {
            "jpeg":      [k for k in self.VISI if k.startswith("jpeg")],
            "izmers":    [k for k in self.VISI if k.startswith("izmers")],
            "troksnis":  [k for k in self.VISI if k.startswith("troksnis")],
            "blur":      [k for k in self.VISI if k.startswith("blur")],
            "apgriesana":[k for k in self.VISI if k.startswith("apgriesana")],
            "rotacija":  [k for k in self.VISI if k.startswith("rotacija")],
        }
        atslegas = self.VISI if izvele == "all" else [
            k for d in izvele.split(",")
            for k in (grupas.get(d.strip(), [d.strip()]))
        ]
        return {k: getattr(self, f"_{k}") for k in atslegas if hasattr(self, f"_{k}")}

    def palaist_visus(self, attels) -> dict:
        img = _ieladet(attels)
        return {n: fn(img) for n, fn in self.iegut_uzbrukumus().items()}

    def _jpeg(self, img, kvalitate: int) -> Image.Image:
        img = _ieladet(img)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=kvalitate)
        buf.seek(0)
        return Image.open(buf).convert("RGB")

    def _jpeg_q90(self, img): return self._jpeg(img, 90)
    def _jpeg_q75(self, img): return self._jpeg(img, 75)
    def _jpeg_q50(self, img): return self._jpeg(img, 50)

    def _izmers(self, img, faktors: float) -> Image.Image:
        img  = _ieladet(img)
        w, h = img.size
        mazs = img.resize((max(1, int(w * faktors)), max(1, int(h * faktors))), Image.LANCZOS)
        return mazs.resize((w, h), Image.LANCZOS)

    def _izmers_puse(self, img):       return self._izmers(img, 0.5)
    def _izmers_ceturtdala(self, img): return self._izmers(img, 0.25)

    def _troksnis_gauss(self, img) -> Image.Image:
        a = np.array(_ieladet(img), dtype=np.float64)
        return Image.fromarray(np.clip(a + np.random.normal(0, 10, a.shape), 0, 255).astype(np.uint8))

    def _troksnis_sals_pipari(self, img) -> Image.Image:
        a   = np.array(_ieladet(img), dtype=np.uint8).copy()
        rng = np.random.random(a.shape[:2])
        a[rng < 0.01]  = 0
        a[rng > 0.99]  = 255
        return Image.fromarray(a)

    def _blur_viegls(self, img): return _ieladet(img).filter(ImageFilter.GaussianBlur(1))
    def _blur_videjs(self, img): return _ieladet(img).filter(ImageFilter.GaussianBlur(2))

    def _apgriesana_5pct(self, img) -> Image.Image:
        img  = _ieladet(img)
        w, h = img.size
        dx, dy = int(w * 0.05), int(h * 0.05)
        return img.crop((dx, dy, w - dx, h - dy)).resize((w, h), Image.LANCZOS)

    def _rotacija_1gr(self, img) -> Image.Image:
        return _ieladet(img).rotate(1, expand=False, fillcolor=(128, 128, 128))
