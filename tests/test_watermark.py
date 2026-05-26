import pytest
import numpy as np
from PIL import Image

from src.watermark.embedder import Iegulditajs, zinojums_uz_bitiem, biti_uz_zinojumu
from src.watermark.attacks  import UzbrukumuSimulators
from src.metrics.evaluator  import MetrikuVertetajs


def izveidot_testa_attelu(izmers=(64, 64)) -> Image.Image:
    rng = np.random.RandomState(42)
    return Image.fromarray(rng.randint(50, 200, (*izmers, 3), dtype=np.uint8), "RGB")


class TestZinojumaDkodesana:
    def test_apgriezeniskums(self):
        z = "TEST001"
        assert biti_uz_zinojumu(zinojums_uz_bitiem(z)) == z

    def test_ip_adrese(self):
        z = "192.168.1.1"
        assert biti_uz_zinojumu(zinojums_uz_bitiem(z)) == z


class TestLSBIegulsana:
    def test_iegulsana_izvilksana(self):
        from src.detector.extractor import Izvelcejs
        img = izveidot_testa_attelu((128, 128))
        rez = Izvelcejs(metode="lsb").izvilkt(Iegulditajs(metode="lsb").iegult(img, "HELLO"))
        assert rez["ziņojums"] == "HELLO"

    def test_psnr_augsts(self):
        img = izveidot_testa_attelu((128, 128))
        m   = MetrikuVertetajs().novertet(img, Iegulditajs(metode="lsb").iegult(img, "TEST"))
        assert m["psnr"] > 40.0


class TestDCTIegulsana:
    def test_iegulsana_maina_attelu(self):
        img = izveidot_testa_attelu()
        wm  = Iegulditajs(metode="dct").iegult(img, "DCT_TEST")
        assert not np.array_equal(np.array(img), np.array(wm))

    def test_ssim_pienemams(self):
        img = izveidot_testa_attelu()
        m   = MetrikuVertetajs().novertet(img, Iegulditajs(metode="dct").iegult(img, "TEST"))
        assert m["ssim"] > 0.5


class TestUzbrukumi:
    def test_jpeg_uzbrukums(self):
        img = izveidot_testa_attelu()
        assert UzbrukumuSimulators()._jpeg_q75(img).size == img.size

    def test_izmera_uzbrukums(self):
        img = izveidot_testa_attelu()
        assert UzbrukumuSimulators()._izmers_puse(img).size == img.size

    def test_troksna_uzbrukums(self):
        img = izveidot_testa_attelu()
        assert UzbrukumuSimulators()._troksnis_gauss(img).size == img.size


class TestMetrikas:
    def test_identiski_atteli_psnr_bezgaligs(self):
        img = izveidot_testa_attelu()
        m   = MetrikuVertetajs().novertet(img, img)
        assert m["psnr"] == float("inf")
        assert m["mse"]  == 0.0
        assert m["ssim"] == pytest.approx(1.0, abs=0.01)

    def test_ber_perfekts(self):
        b = np.array([1, 0, 1, 1, 0])
        assert MetrikuVertetajs().ber(b, b) == 0.0

    def test_ber_visi_nepareizi(self):
        assert MetrikuVertetajs().ber(np.array([1, 1, 1, 1]), np.array([0, 0, 0, 0])) == 1.0
