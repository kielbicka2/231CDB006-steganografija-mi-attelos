from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from PIL import Image

IERICE = torch.device(
    "mps"  if torch.backends.mps.is_available() else
    "cuda" if torch.cuda.is_available()         else
    "cpu"
)
_MEROGS = 0.06


class HiDDeNEncoder(nn.Module):
    def __init__(self, zinojuma_biti: int = 128, raksta_izmers: int = 32):
        super().__init__()
        self.zinojuma_biti = zinojuma_biti
        self.scale         = _MEROGS
        self.raksti        = nn.Parameter(
            torch.randn(zinojuma_biti, 3, raksta_izmers, raksta_izmers) / (zinojuma_biti ** 0.5)
        )

    def forward(self, attels, zinojums):
        B, _, H, W = attels.shape
        raksti  = F.interpolate(self.raksti, (H, W), mode="bilinear", align_corners=False)
        delta   = torch.einsum("bi,ichw->bchw", zinojums * 2.0 - 1.0, raksti)
        rms     = delta.detach().pow(2).mean(dim=[1, 2, 3], keepdim=True).sqrt().clamp(min=1e-6)
        return torch.clamp(attels + self.scale * delta / rms, -1, 1)


class HiDDeNDecoder(nn.Module):
    def __init__(self, enkoderis: HiDDeNEncoder):
        super().__init__()
        self.enkoderis = enkoderis
        self.nobide    = nn.Parameter(torch.zeros(enkoderis.zinojuma_biti))

    def forward(self, x):
        _, _, H, W = x.shape
        raksti = F.interpolate(self.enkoderis.raksti, (H, W), mode="bilinear", align_corners=False)
        sakritiba = torch.einsum("bchw,ichw->bi", x, raksti) / (H * W)
        return torch.sigmoid(sakritiba / self.enkoderis.scale + self.nobide)


class TroksnaSlanis(nn.Module):
    def forward(self, x):
        return x + torch.randn_like(x) * 0.03 if self.training else x


class HiDDeNModelis(nn.Module):
    def __init__(self, zinojuma_biti: int = 128):
        super().__init__()
        self.zinojuma_biti = zinojuma_biti
        self.enkoderis     = HiDDeNEncoder(zinojuma_biti)
        self.troksnis      = TroksnaSlanis()
        self.dekoderis     = HiDDeNDecoder(self.enkoderis)

    def forward(self, attels, zinojums):
        enkodets = self.enkoderis(attels, zinojums)
        return enkodets, self.dekoderis(self.troksnis(enkodets))


def apmacit_hidden(modelis, soli: int = 500, partija: int = 16,
                   izmers: int = 64, atgriezeniska_saite=None):
    modelis.to(IERICE).train()
    izmanto_realus = Path("data/cifar").exists()
    if izmanto_realus:
        import torchvision
        import torchvision.transforms as T
        from torch.utils.data import DataLoader, Subset
        tf = T.Compose([T.Resize((izmers, izmers)), T.RandomHorizontalFlip(),
                        T.ColorJitter(0.1, 0.1, 0.1), T.ToTensor(),
                        T.Normalize([0.5]*3, [0.5]*3)])
        ds     = Subset(torchvision.datasets.CIFAR10("data/cifar", train=True,
                                                      download=False, transform=tf),
                        list(range(2000)))
        iterators = iter(DataLoader(ds, batch_size=partija, shuffle=True, drop_last=True))

    opt  = optim.Adam(modelis.parameters(), lr=5e-3)
    sch  = optim.lr_scheduler.CosineAnnealingLR(opt, T_max=soli)
    mse  = nn.MSELoss()
    silts = soli // 5

    for solis in range(soli):
        if izmanto_realus:
            try:
                atteli, _ = next(iterators)
            except StopIteration:
                iterators = iter(DataLoader(ds, batch_size=partija, shuffle=True, drop_last=True))
                atteli, _ = next(iterators)
            atteli = atteli.to(IERICE)
        else:
            atteli = torch.rand(partija, 3, izmers, izmers, device=IERICE) * 2 - 1

        z = torch.randint(0, 2, (partija, modelis.zinojuma_biti), device=IERICE).float()
        enkodets, dekodets = modelis(atteli, z)
        zaud_z   = F.binary_cross_entropy(dekodets, z)
        zaud_att = mse(enkodets, atteli)
        zaudejums = (0.0 if solis < silts else 1.0) * zaud_att + 5.0 * zaud_z

        opt.zero_grad()
        zaudejums.backward()
        nn.utils.clip_grad_norm_(modelis.parameters(), 1.0)
        opt.step(); sch.step()

        if atgriezeniska_saite and solis % 50 == 0:
            precizitate = ((dekodets > 0.5).float() == z).float().mean().item()
            atgriezeniska_saite(solis, soli, zaudejums.item(), precizitate)

    modelis.eval()
    return modelis


class HiDDeNIegulditajs:

    MODELA_CELS  = Path("models/hidden_model_128.pt")
    ZINOJUMA_BITI = 128
    FLIZE         = 128

    def __init__(self):
        self.modelis = HiDDeNModelis(self.ZINOJUMA_BITI).to(IERICE)
        self._apmacits = False
        if self.MODELA_CELS.exists():
            try:
                self.modelis.load_state_dict(
                    torch.load(self.MODELA_CELS, map_location=IERICE, weights_only=True))
                self.modelis.eval()
                self._apmacits = True
            except Exception:
                pass

    def apmacits(self) -> bool:
        return self._apmacits

    def apmacit(self, soli: int = 500, atgriezeniska_saite=None):
        self.MODELA_CELS.parent.mkdir(parents=True, exist_ok=True)
        self.modelis   = apmacit_hidden(self.modelis, soli=soli,
                                         atgriezeniska_saite=atgriezeniska_saite)
        self._apmacits = True
        torch.save(self.modelis.state_dict(), self.MODELA_CELS)

    def iegult(self, attels: Image.Image, zinojums: str, cels: str = None) -> Image.Image:
        if not self._apmacits:
            raise RuntimeError("Modelis nav apmācīts!")
        w, h     = attels.size
        rezultats = attels.copy()
        z_t      = self._virkne_uz_tensoru(zinojums)
        F_       = self.FLIZE
        for y in range(0, h, F_):
            for x in range(0, w, F_):
                x2, y2 = min(x + F_, w), min(y + F_, h)
                flize  = attels.crop((x, y, x2, y2))
                pw, ph = x2 - x, y2 - y
                if (pw, ph) != (F_, F_):
                    pad = Image.new("RGB", (F_, F_)); pad.paste(flize, (0, 0)); flize = pad
                with torch.no_grad():
                    enc, _ = self.modelis(self._attels_uz_tensoru(flize), z_t)
                wm = self._tensors_uz_attelu(enc.squeeze(0))
                if (pw, ph) != (F_, F_): wm = wm.crop((0, 0, pw, ph))
                rezultats.paste(wm, (x, y))
        if cels:
            Path(cels).parent.mkdir(parents=True, exist_ok=True)
            rezultats.save(cels)
        return rezultats

    def izvilkt(self, attels: Image.Image) -> dict:
        if not self._apmacits:
            return {"atrasts": False, "ziņojums": "", "ticamība": 0.0}
        w, h  = attels.size
        F_    = self.FLIZE
        progn = []
        for y in range(0, min(h, F_ * 4), F_):
            for x in range(0, min(w, F_ * 4), F_):
                x2, y2 = min(x + F_, w), min(y + F_, h)
                flize  = attels.crop((x, y, x2, y2))
                if flize.size != (F_, F_):
                    pad = Image.new("RGB", (F_, F_)); pad.paste(flize, (0, 0)); flize = pad
                with torch.no_grad():
                    progn.append(self.modelis.dekoderis(self._attels_uz_tensoru(flize)))
        vid   = torch.stack(progn).mean(0)
        biti  = (vid > 0.5).squeeze(0).cpu().numpy().astype(int)
        tic   = float((torch.abs(vid - 0.5) * 2).mean().item())
        return {"atrasts": tic > 0.4, "ziņojums": self._biti_uz_virkni(biti), "ticamība": tic}

    def _attels_uz_tensoru(self, img):
        a = np.array(img.convert("RGB").resize((self.FLIZE, self.FLIZE)),
                     dtype=np.float32) / 127.5 - 1.0
        return torch.from_numpy(a.transpose(2, 0, 1)).unsqueeze(0).to(IERICE)

    def _tensors_uz_attelu(self, t):
        a = ((t.cpu().numpy().transpose(1, 2, 0) + 1) * 127.5).clip(0, 255).astype(np.uint8)
        return Image.fromarray(a)

    def _virkne_uz_tensoru(self, virkne: str):
        kodets = virkne.encode("utf-8")[:self.ZINOJUMA_BITI // 8]
        biti   = [int((b >> i) & 1) for b in kodets for i in range(7, -1, -1)]
        biti  += [0] * (self.ZINOJUMA_BITI - len(biti))
        return torch.tensor(biti[:self.ZINOJUMA_BITI], dtype=torch.float32).unsqueeze(0).to(IERICE)

    def _biti_uz_virkni(self, biti) -> str:
        try:
            baiti = [int("".join(map(str, biti[i:i+8])), 2)
                     for i in range(0, len(biti) - 7, 8) if len(biti[i:i+8]) == 8]
            return bytes(baiti).decode("utf-8", errors="replace").rstrip("\x00")
        except Exception:
            return ""
