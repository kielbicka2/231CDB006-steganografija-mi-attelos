import json
from datetime import datetime
from pathlib import Path

VESTURES_FAILS = Path("data/history.json")


def saglabat(uzvedne: str, ip: str, datums: str, laiks: str,
             pilseta: str, valsts: str, psnr: float, fails: str) -> None:
    ieraksts = {
        "laikzīme":        datetime.now().isoformat(),
        "uzvedne":         uzvedne,
        "ip":              ip,
        "datums":          datums,
        "laiks":           laiks,
        "atrašanās_vieta": {"pilsēta": pilseta, "valsts": valsts},
        "psnr":            round(psnr, 2),
        "fails":           fails,
        "metode":          "DCT",
    }
    try:
        VESTURES_FAILS.parent.mkdir(parents=True, exist_ok=True)
        vesture = json.loads(VESTURES_FAILS.read_text("utf-8")) if VESTURES_FAILS.exists() else []
        vesture.append(ieraksts)
        VESTURES_FAILS.write_text(json.dumps(vesture, ensure_ascii=False, indent=2), "utf-8")
    except Exception:
        pass


def iegut() -> list:
    try:
        if VESTURES_FAILS.exists():
            return json.loads(VESTURES_FAILS.read_text("utf-8"))
    except Exception:
        pass
    return []
