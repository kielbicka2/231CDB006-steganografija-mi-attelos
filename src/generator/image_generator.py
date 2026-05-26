from pathlib import Path

import numpy as np
from PIL import Image

try:
    import torch
    from diffusers import StableDiffusionPipeline
    _SD_PIEEJAMS = True
except ImportError:
    _SD_PIEEJAMS = False


class AtteluGenerators:

    NOKLUSETAIS_MODELIS = "runwayml/stable-diffusion-v1-5"

    def __init__(self, modela_id: str = None, ierice: str = None):
        self.modela_id = modela_id or self.NOKLUSETAIS_MODELIS
        self.ierice    = ierice or ("cuda" if self._cuda_pieejams() else "cpu")
        self.caurulvads = None

    def _cuda_pieejams(self) -> bool:
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            return False

    def _ieladet_modeli(self):
        if not _SD_PIEEJAMS:
            raise ImportError("diffusers nav instalēts. Palaid: pip install diffusers transformers accelerate")
        if self.caurulvads is None:
            self.caurulvads = StableDiffusionPipeline.from_pretrained(
                self.modela_id,
                torch_dtype=torch.float16 if self.ierice == "cuda" else torch.float32,
                safety_checker=None,
            ).to(self.ierice)

    def generet(self, uzvedne: str, negativa: str = "blurry, bad quality",
                platums: int = 512, augstums: int = 512,
                soli: int = 20, vadiba: float = 7.5,
                sekla: int = None, cels: str = None) -> Image.Image:
        if not _SD_PIEEJAMS:
            return self._testa_attels(uzvedne, platums, augstums, cels)
        self._ieladet_modeli()
        generators = None
        if sekla is not None:
            generators = torch.Generator(device=self.ierice).manual_seed(sekla)
        attels = self.caurulvads(
            prompt=uzvedne, negative_prompt=negativa,
            width=platums, height=augstums,
            num_inference_steps=soli, guidance_scale=vadiba,
            generator=generators,
        ).images[0]
        if cels:
            Path(cels).parent.mkdir(parents=True, exist_ok=True)
            attels.save(cels)
        return attels

    def _testa_attels(self, uzvedne: str, platums: int, augstums: int,
                      cels: str = None) -> Image.Image:
        rng    = np.random.RandomState(abs(hash(uzvedne)) % (2 ** 31))
        pikseli = rng.randint(50, 200, (augstums, platums, 3), dtype=np.uint8)
        attels  = Image.fromarray(pikseli, "RGB")
        if cels:
            Path(cels).parent.mkdir(parents=True, exist_ok=True)
            attels.save(cels)
        return attels
