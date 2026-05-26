import contextlib
import os
import re
import sys
import threading
from datetime import datetime

import numpy as np
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.watermark.embedder   import Iegulditajs, zinojums_uz_bitiem
from src.watermark.attacks    import UzbrukumuSimulators
from src.detector.extractor   import Izvelcejs
from src.generator.image_generator import AtteluGenerators
from src.watermark.metadata   import (veidot_zinojumu, parset_zinojumu,
                                       iegut_atrasanas_vietu, iegut_ip)
from src.metrics.evaluator    import MetrikuVertetajs
from src.utils.history        import iegut, saglabat
from PIL import Image, ImageTk

FONS      = "#F7F8FA"
PANELIS   = "#FFFFFF"
TUMSS     = "#1A1A2E"
TUMSS_HV  = "#2C2C4E"
VIDEJS    = "#666666"
GAISS     = "#F0F1F3"
MALA      = "#E0E0E0"
ZALS      = "#2ECC71"
ZALS_FONS = "#F0FBF4"
SARKANS   = "#E74C3C"
SARK_FONS = "#FEF0F0"
ZILS      = "#3498DB"
ZILS_HV   = "#2980B9"

_UZB_NOS = {
    "jpeg_q90":             "JPEG 90%",
    "jpeg_q75":             "JPEG 75%",
    "jpeg_q50":             "JPEG 50%",
    "izmers_puse":          "Izmērs ×0.5",
    "izmers_ceturtdala":    "Izmērs ×0.25",
    "troksnis_gauss":       "Gausa troksnis",
    "troksnis_sals_pipari": "Sāls & pipari",
    "blur_viegls":          "Blur (viegls)",
    "blur_videjs":          "Blur (vidējs)",
    "apgriesana_5pct":      "Apgriešana 5%",
    "rotacija_1gr":         "Rotācija 1°",
}


def _izvilkt_raw_biti(attels, metode, garums=32, atk=7):
    iz = Izvelcejs(metode=metode, zinojuma_garums=garums, atkartojumi=atk)
    a  = np.array(attels.convert("RGB"), dtype=np.float64)
    kop    = (2 + garums) * 8
    nepiec = kop * atk
    if metode == "lsb":
        neapstr = iz._izvilkt_lsb(a, nepiec)
    elif metode == "dct":
        neapstr = iz._izvilkt_dct(a, nepiec)
    else:
        neapstr = iz._izvilkt_dwt(a, nepiec)
    n = len(neapstr) // atk
    return (neapstr[:n * atk].reshape(n, atk).sum(axis=1) > atk / 2
            ).astype(np.uint8) if n > 0 else neapstr[:kop]


@contextlib.contextmanager
def _klusums():
    dn = os.open(os.devnull, os.O_WRONLY)
    so, se = os.dup(1), os.dup(2)
    os.dup2(dn, 1); os.dup2(dn, 2)
    try:
        yield
    finally:
        os.dup2(so, 1); os.close(so)
        os.dup2(se, 2); os.close(se)
        os.close(dn)


class _PogaRamis:
    def __init__(self, vecaks, teksts, bg, fg, fonts, pady_, darbiba,
                 mala_kr=None, pack_kw=None):
        self._aktivs    = True
        self._darbiba   = darbiba
        self._par_bg    = bg
        self._hover_bg  = bg

        arkw = dict(bg=bg, cursor="hand2")
        if mala_kr:
            arkw.update(highlightthickness=1, highlightbackground=mala_kr)
        self._arejais = tk.Frame(vecaks, **arkw)
        pk = dict(fill=tk.X)
        if pack_kw:
            pk.update(pack_kw)
        self._arejais.pack(**pk)

        self._etikete = tk.Label(self._arejais, text=teksts, bg=bg, fg=fg,
                                  font=fonts, pady=pady_, cursor="hand2", anchor="center")
        self._etikete.pack(fill=tk.X)
        for w in (self._arejais, self._etikete):
            w.bind("<Button-1>", self._klikskis)

    def _klikskis(self, _=None):
        if self._aktivs and self._darbiba:
            self._darbiba()
        return "break"

    def hover(self, parasts, virs):
        self._par_bg   = parasts
        self._hover_bg = virs
        for w in (self._arejais, self._etikete):
            w.bind("<Enter>", lambda e: self._bg(self._hover_bg) if self._aktivs else None)
            w.bind("<Leave>", lambda e: self._bg(self._par_bg))

    def _bg(self, k):
        self._arejais.config(bg=k)
        self._etikete.config(bg=k)

    def konfiguret(self, **kw):
        st = kw.pop("state", None)
        if st == "disabled": self._aktivs = False
        elif st == "normal": self._aktivs = True
        if "bg"   in kw: self._bg(kw.pop("bg"))
        if "fg"   in kw: self._etikete.config(fg=kw.pop("fg"))
        if "text" in kw: self._etikete.config(text=kw.pop("text"))

    def iegut(self, atslega):
        if atslega == "text": return self._etikete.cget("text")
        if atslega == "bg":   return self._arejais.cget("bg")


def _atdalitajs(v):
    tk.Frame(v, bg=MALA, height=1).pack(fill=tk.X, pady=20)

def _sadala(v, t):
    tk.Label(v, text=t, bg=PANELIS, fg=TUMSS,
             font=("Arial", 11, "bold"), anchor="w").pack(fill=tk.X, pady=(0, 12))

def _majiena(v, t):
    tk.Label(v, text=t, bg=PANELIS, fg=VIDEJS,
             font=("Arial", 10), anchor="w").pack(fill=tk.X, pady=(0, 4))

def _primara(v, t, darbiba):
    p = _PogaRamis(v, t, TUMSS, "white", ("Arial", 12, "bold"), 12, darbiba)
    p.hover(TUMSS, TUMSS_HV)
    return p

def _sekundara(v, t, darbiba):
    p = _PogaRamis(v, t, PANELIS, TUMSS, ("Arial", 11), 10, darbiba, mala_kr=MALA)
    p.hover(PANELIS, GAISS)
    return p

def _sanjosla(v):
    f = tk.Frame(v, bg=PANELIS, width=300,
                 highlightthickness=1, highlightbackground=MALA)
    f.pack(side=tk.LEFT, fill=tk.Y)
    f.pack_propagate(False)
    tk.Frame(v, bg=MALA, width=1).pack(side=tk.LEFT, fill=tk.Y)
    return f

def _attela_zona(v, majiena):
    c = tk.Frame(v, bg=FONS)
    c.pack(fill=tk.BOTH, expand=True)
    tk.Label(c, text=majiena, font=("Arial", 13), fg="#BBBBBB", bg=FONS
             ).place(relx=0.5, rely=0.45, anchor="center")
    return c


class Lietotne:

    def __init__(self, sakne: tk.Tk):
        self.sakne     = sakne
        self.publik_ip = None
        self.gen_wm      = None
        self.gen_orig    = None
        self.anal_attels = None
        self.ver_attels  = None
        sakne.title("Neredzamu ūdenszīmju rīks — RTU DITF")
        sakne.configure(bg=FONS)
        sakne.minsize(900, 600)
        sakne.resizable(True, True)
        sakne.update_idletasks()
        W, H = 1100, 720
        sx = (sakne.winfo_screenwidth()  - W) // 2
        sy = (sakne.winfo_screenheight() - H) // 2
        sakne.geometry(f"{W}x{H}+{sx}+{sy}")
        with contextlib.suppress(Exception):
            sakne.tk.call("tk", "scaling", 1.0)
        self._veidot()
        threading.Thread(target=self._iegut_ip, daemon=True).start()

    def _veidot(self):
        self._galvene()
        self._cilnes()
        self._saturs()
        self._radit_gen()

    def _galvene(self):
        hdr = tk.Frame(self.sakne, bg=PANELIS)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="RTU DITF - Anete Kielbicka", bg=PANELIS, fg="#999999",
                 font=("Arial", 10), anchor="w", padx=20, pady=14).pack(side=tk.LEFT)
        tk.Frame(self.sakne, bg=MALA, height=1).pack(fill=tk.X)

    def _cilnes(self):
        josla = tk.Frame(self.sakne, bg=PANELIS)
        josla.pack(fill=tk.X)

        def _cilne(teksts, darbiba):
            f = tk.Frame(josla, bg=PANELIS, cursor="hand2"); f.pack(side=tk.LEFT)
            l = tk.Label(f, text=teksts, bg=PANELIS, fg=TUMSS,
                         font=("Arial", 11), padx=20, pady=12, cursor="hand2"); l.pack()
            i = tk.Frame(f, height=3, bg=PANELIS); i.pack(fill=tk.X)
            fn = lambda e, d=darbiba: (d(), "break")[1]
            for w in (f, l, i):
                w.bind("<Button-1>", fn)
            return f, l, i

        self._tg_f, self._tg_l, self._tg_i = _cilne("  Ģenerēšana  ",  self._radit_gen)
        self._tv_f, self._tv_l, self._tv_i = _cilne("  Verifikācija  ", self._radit_ver)
        self._th_f, self._th_l, self._th_i = _cilne("  Vēsture  ",      self._radit_vest)
        self._ta_f, self._ta_l, self._ta_i = _cilne("  Analīze  ",      self._radit_anal)
        tk.Frame(self.sakne, bg=MALA, height=1).pack(fill=tk.X)

    def _saturs(self):
        self._laukums = tk.Frame(self.sakne, bg=FONS)
        self._laukums.pack(fill=tk.BOTH, expand=True)
        self._gen_cilne()
        self._ver_cilne()
        self._vest_cilne()
        self._analizes_cilne()
        for f in (self.gen_saturs, self.ver_saturs, self.vest_saturs, self.anal_saturs):
            f.place(relx=0, rely=0, relwidth=1, relheight=1)

    def _gen_cilne(self):
        self.gen_saturs = tk.Frame(self._laukums, bg=FONS)
        ieksejs = tk.Frame(_sanjosla(self.gen_saturs), bg=PANELIS)
        ieksejs.pack(fill=tk.BOTH, expand=True, padx=16, pady=20)

        _sadala(ieksejs, "Ģenerēšana")
        _majiena(ieksejs, "Attēla apraksts (angļu val.):")
        self.gen_uzvedne = tk.StringVar(value="a cat on a chair")
        tk.Entry(ieksejs, textvariable=self.gen_uzvedne, font=("Arial", 11),
                 relief=tk.SOLID, bd=1, highlightthickness=1, highlightbackground=MALA,
                 fg=TUMSS, bg=PANELIS).pack(fill=tk.X, pady=(0, 10))
        self.gen_poga = _primara(ieksejs, "Ģenerēt attēlu", self.generet)

        self._prog_ramis = tk.Frame(ieksejs, bg=PANELIS)
        self._prog_ramis.pack(fill=tk.X)
        st = ttk.Style()
        with contextlib.suppress(Exception):
            st.theme_use("clam")
        st.configure("Liet.Horizontal.TProgressbar",
                     troughcolor=MALA, background=TUMSS, thickness=8)
        self._prog_josla = ttk.Progressbar(self._prog_ramis,
                                            style="Liet.Horizontal.TProgressbar",
                                            mode="determinate", maximum=100, value=0)
        self._prog_uzraksts = tk.Label(self._prog_ramis, text="", bg=PANELIS, fg=VIDEJS,
                                        font=("Arial", 10), anchor="w")
        _atdalitajs(ieksejs)
        self.saglabat_poga = _sekundara(ieksejs, "Saglabāt attēlu", self.saglabat_attelu)
        self._metrikas_lauks = tk.Frame(ieksejs, bg=PANELIS)
        self._metrikas_lauks.pack(fill=tk.X, pady=(10, 0))
        self._starp_poga = _sekundara(ieksejs, "Starpības karte", self._starpibas_karte)
        self._starp_poga._arejais.pack_forget()

        lab = tk.Frame(self.gen_saturs, bg=FONS)
        lab.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._gen_lab = lab
        _attela_zona(lab, "Ieraksti uzvedni un nospied ģenerēt")
        self.gen_etikete = tk.Label(lab, text="", font=("Arial", 13), fg="#BBBBBB", bg=FONS)
        self.gen_etikete.place(relx=0.5, rely=0.45, anchor="center")
        self._gen_pak_var = tk.StringVar()
        tk.Label(lab, textvariable=self._gen_pak_var, bg=FONS, fg="#999999",
                 font=("Arial", 10)).place(relx=0.5, rely=0.95, anchor="center")

    def _ver_cilne(self):
        self.ver_saturs = tk.Frame(self._laukums, bg=FONS)
        ieksejs = tk.Frame(_sanjosla(self.ver_saturs), bg=PANELIS)
        ieksejs.pack(fill=tk.BOTH, expand=True, padx=16, pady=20)

        _sadala(ieksejs, "Verifikācija")
        _sekundara(ieksejs, "Atvērt attēlu",     self.atvert_attelu)
        tk.Frame(ieksejs, bg=PANELIS, height=6).pack()
        _sekundara(ieksejs, "Nolasīt ūdenszīmi", self.verificet)
        tk.Frame(ieksejs, bg=PANELIS, height=12).pack()
        self._rez_lauks = tk.Frame(ieksejs, bg=PANELIS)
        self._rez_lauks.pack(fill=tk.X)

        lab = tk.Frame(self.ver_saturs, bg=FONS)
        lab.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._ver_lab = lab
        _attela_zona(lab, "Atver attēlu lai pārbaudītu")
        self.ver_etikete = tk.Label(lab, text="", font=("Arial", 13), fg="#BBBBBB", bg=FONS)
        self.ver_etikete.place(relx=0.5, rely=0.45, anchor="center")
        self._ver_pak_var = tk.StringVar()
        tk.Label(lab, textvariable=self._ver_pak_var, bg=FONS, fg="#999999",
                 font=("Arial", 10)).place(relx=0.5, rely=0.95, anchor="center")

    def _vest_cilne(self):
        self.vest_saturs = tk.Frame(self._laukums, bg=FONS)
        aug = tk.Frame(self.vest_saturs, bg=PANELIS)
        aug.pack(fill=tk.X)
        tk.Label(aug, text="Ģenerēšanas vēsture", bg=PANELIS, fg=TUMSS,
                 font=("Arial", 13, "bold"), padx=24, pady=16).pack(side=tk.LEFT)
        tk.Frame(self.vest_saturs, bg=MALA, height=1).pack(fill=tk.X)

        pogas_rinda = tk.Frame(self.vest_saturs, bg=FONS)
        pogas_rinda.pack(fill=tk.X, padx=24, pady=(14, 8))
        for teksts, darbiba in [("↻  Atjaunot", self._ieladet_vesturi)]:
            lb = tk.Label(pogas_rinda, text=teksts, bg=TUMSS, fg="white",
                          font=("Arial", 10, "bold"), padx=14, pady=7, cursor="hand2")
            lb.pack(side=tk.LEFT, padx=(0, 8))
            lb.bind("<Button-1>", lambda e, d=darbiba: d())

        self._vest_skat_poga = tk.Label(pogas_rinda, text="Apskatīt attēlu",
                                         bg=MALA, fg=VIDEJS,
                                         font=("Arial", 10, "bold"), padx=14, pady=7)
        self._vest_skat_poga.pack(side=tk.LEFT, padx=(0, 8))
        self._vest_dl_poga = tk.Label(pogas_rinda, text="Lejuplādēt",
                                       bg=MALA, fg=VIDEJS,
                                       font=("Arial", 10, "bold"), padx=14, pady=7)
        self._vest_dl_poga.pack(side=tk.LEFT)

        cols = ("datums", "laiks", "uzvedne", "ip", "atrašanās_vieta", "psnr")
        col_nos = {"datums": "Datums", "laiks": "Laiks", "uzvedne": "Uzvedne",
                   "ip": "IP adrese", "atrašanās_vieta": "Atrašanās vieta", "psnr": "PSNR (dB)"}
        col_pl  = {"datums": 95, "laiks": 72, "uzvedne": 230,
                   "ip": 115, "atrašanās_vieta": 165, "psnr": 82}
        fil_pl  = {"datums": 11, "laiks": 8, "uzvedne": 26,
                   "ip": 13, "atrašanās_vieta": 19, "psnr": 8}

        arsta = tk.Frame(self.vest_saturs, bg=FONS)
        arsta.pack(fill=tk.BOTH, expand=True, padx=24, pady=(0, 16))

        filtr_josla = tk.Frame(arsta, bg=GAISS, highlightthickness=1, highlightbackground=MALA)
        filtr_josla.pack(fill=tk.X, pady=(0, 1))
        self._filtr_mainigie = {}
        for c in cols:
            suna = tk.Frame(filtr_josla, bg=GAISS, padx=6, pady=5)
            suna.pack(side=tk.LEFT)
            tk.Label(suna, text=col_nos[c], bg=GAISS, fg=VIDEJS, font=("Arial", 8)).pack(anchor="w")
            mv = tk.StringVar()
            self._filtr_mainigie[c] = mv
            ttk.Entry(suna, textvariable=mv, width=fil_pl[c], font=("Arial", 9)).pack()
            mv.trace_add("write", lambda *_: self._filtret())
        notir = tk.Label(filtr_josla, text="✕ Notīrīt", bg=GAISS, fg=VIDEJS,
                         font=("Arial", 9), cursor="hand2", padx=10)
        notir.pack(side=tk.RIGHT, pady=5)
        notir.bind("<Button-1>", lambda e: self._notirit_filtrus())

        koks_ramis = tk.Frame(arsta, bg=FONS)
        koks_ramis.pack(fill=tk.BOTH, expand=True)

        st = ttk.Style()
        st.configure("Vēst.Treeview", background=PANELIS, fieldbackground=PANELIS,
                     foreground=TUMSS, rowheight=28, font=("Arial", 10))
        st.configure("Vēst.Treeview.Heading", background=GAISS, foreground=TUMSS,
                     font=("Arial", 10, "bold"))
        st.map("Vēst.Treeview", background=[("selected", "#E8EAF6")],
               foreground=[("selected", TUMSS)])

        self._koks = ttk.Treeview(koks_ramis, columns=cols, show="headings",
                                   style="Vēst.Treeview", selectmode="browse")
        for c in cols:
            self._koks.heading(c, text=col_nos[c])
            self._koks.column(c, width=col_pl[c], minwidth=50, anchor="w")
        vsb = ttk.Scrollbar(koks_ramis, orient="vertical", command=self._koks.yview)
        self._koks.configure(yscrollcommand=vsb.set)
        self._koks.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self._koks.bind("<<TreeviewSelect>>", self._vest_izvele)
        self._koks.bind("<Double-1>", lambda e: self._apskatit())

        self._tukss_uzraksts = tk.Label(self.vest_saturs, bg=FONS, fg="#BBBBBB",
                                         font=("Arial", 12),
                                         text="Nav ierakstu. Ģenerē attēlus, lai tie parādītos šeit.")

    def _ieladet_vesturi(self):
        self._vest_pogas(False)
        self._visi_ieraksti = list(reversed(iegut()))
        self._filtret()

    def _filtret(self):
        filtri = {c: v.get().strip().lower() for c, v in self._filtr_mainigie.items()}
        for iid in self._koks.get_children():
            self._koks.delete(iid)
        self._vest_ieraksti = {}
        self._vest_pogas(False)

        ieraksti = getattr(self, "_visi_ieraksti", [])
        if not ieraksti:
            self._tukss_uzraksts.config(
                text="Nav ierakstu. Ģenerē attēlus, lai tie parādītos šeit.")
            self._tukss_uzraksts.place(relx=0.5, rely=0.55, anchor="center")
            return

        self._tukss_uzraksts.place_forget()
        for ier in ieraksti:
            atr     = ier.get("atrašanās_vieta", {})
            pilseta = atr.get("pilsēta", "")
            valsts  = atr.get("valsts",  "")
            atr_s   = ", ".join(filter(None, [pilseta, valsts])) or "—"
            psnr    = ier.get("psnr", 0)
            psnr_s  = f"{psnr:.1f}" if psnr and psnr != float("inf") else "∞"
            rindas  = {
                "datums": ier.get("datums", ""), "laiks": ier.get("laiks", ""),
                "uzvedne": ier.get("uzvedne", ""), "ip": ier.get("ip", ""),
                "atrašanās_vieta": atr_s, "psnr": psnr_s,
            }
            if not all(not f or f in rindas[c].lower() for c, f in filtri.items()):
                continue
            iid = self._koks.insert("", "end", values=(
                rindas["datums"], rindas["laiks"], rindas["uzvedne"][:45],
                rindas["ip"], rindas["atrašanās_vieta"], rindas["psnr"]))
            self._vest_ieraksti[iid] = ier

        if not self._koks.get_children():
            self._tukss_uzraksts.config(text="Nav atbilstošu ierakstu.")
            self._tukss_uzraksts.place(relx=0.5, rely=0.55, anchor="center")

    def _notirit_filtrus(self):
        for v in self._filtr_mainigie.values():
            v.set("")

    def _aktivet(self, aktiva):
        cilnes = {
            "ģen":  (self._tg_f, self._tg_l, self._tg_i),
            "ver":  (self._tv_f, self._tv_l, self._tv_i),
            "vēst": (self._th_f, self._th_l, self._th_i),
            "anal": (self._ta_f, self._ta_l, self._ta_i),
        }
        for n, (f, l, i) in cilnes.items():
            if n == aktiva:
                f.config(bg=PANELIS); l.config(bg=PANELIS, fg=TUMSS); i.config(bg=TUMSS)
            else:
                f.config(bg=FONS);    l.config(bg=FONS, fg="#999999"); i.config(bg=FONS)

    def _radit_gen(self):
        self._aktivet("ģen"); self.gen_saturs.tkraise()

    def _radit_ver(self):
        self._aktivet("ver"); self.ver_saturs.tkraise()

    def _radit_vest(self):
        self._aktivet("vēst"); self.vest_saturs.tkraise(); self._ieladet_vesturi()

    def _radit_anal(self):
        self._aktivet("anal"); self.anal_saturs.tkraise()

    def _prog_radit(self):
        self._prog_josla.pack(fill=tk.X, pady=(10, 2))
        self._prog_uzraksts.pack(fill=tk.X)

    def _prog_slept(self):
        self._prog_josla.pack_forget()
        self._prog_uzraksts.pack_forget()

    def _tikskis(self):
        v = self._prog_josla["value"]
        if v < 90:
            self._prog_josla["value"] = v + 5
            self._prog_uzraksts.config(text=f"Ģenerē... {int(v + 5)}%")
            self._ptask = self.sakne.after(2000, self._tikskis)

    def _gen_sakas(self):
        self.gen_poga.konfiguret(state="disabled", bg="#6B7280", fg="white")
        self._prog_josla["value"] = 0
        self._prog_radit()
        self._tikskis()

    def _gen_beidzas(self, psnr: float, ssim: float):
        if hasattr(self, "_ptask"):
            self.sakne.after_cancel(self._ptask)
        self._prog_josla["value"] = 100
        self._prog_uzraksts.config(text="✓  Ūdenszīme iegulta neredzami")
        self.gen_poga.konfiguret(state="normal", bg=TUMSS, fg="white")
        self.sakne.after(3000, lambda: (
            self._prog_josla.config(value=0),
            self._prog_uzraksts.config(text=""),
            self._prog_slept()))
        self._radit_metrikas(psnr, ssim)
        self._starp_poga._arejais.pack(fill=tk.X, pady=(6, 0))

    def _info_kaste(self, vecaks, bg, kr, virsraksts, rindas) -> tk.Frame:
        kaste = tk.Frame(vecaks, bg=bg, highlightthickness=1,
                         highlightbackground=kr, padx=12, pady=10)
        kaste.pack(fill=tk.X)
        tk.Label(kaste, text=virsraksts, bg=bg, fg=kr,
                 font=("Arial", 10, "bold"), anchor="w").pack(anchor="w")
        tk.Frame(kaste, bg=kr, height=1).pack(fill=tk.X, pady=6)
        for uz, v in rindas:
            if uz is None:
                tk.Label(kaste, text=v, bg=bg, fg=VIDEJS,
                         font=("Arial", 9), anchor="w").pack(anchor="w", pady=1)
            else:
                r = tk.Frame(kaste, bg=bg); r.pack(fill=tk.X, pady=1)
                tk.Label(r, text=uz, bg=bg, fg=VIDEJS, font=("Arial", 9),
                         width=8, anchor="w").pack(side=tk.LEFT)
                tk.Label(r, text=v, bg=bg, fg=TUMSS, font=("Arial", 9, "bold"),
                         anchor="w").pack(side=tk.LEFT)
        return kaste

    def _radit_metrikas(self, psnr: float, ssim: float):
        for w in self._metrikas_lauks.winfo_children():
            w.destroy()
        psnr_s = f"{psnr:.2f} dB" if psnr != float("inf") else "∞ dB"
        self._info_kaste(self._metrikas_lauks, ZALS_FONS, ZALS,
                         "Kvalitātes metrikas",
                         [("PSNR:",   psnr_s),
                          ("SSIM:",   f"{ssim:.4f}"),
                          ("Metode:", "DCT")])

    def generet(self):
        uzvedne = self.gen_uzvedne.get().strip()
        if not uzvedne:
            messagebox.showwarning("!", "Ievadi aprakstu!"); return
        self._gen_sakas()

        def _darbs():
            ip  = self.publik_ip or iegut_ip()
            zin = veidot_zinojumu(ip=ip)
            orig = None
            try:
                with _klusums():
                    g    = AtteluGenerators()
                    os.makedirs("output", exist_ok=True)
                    orig = g.generet(uzvedne, cels="output/original.png")
            except Exception:
                pass
            if orig is None:
                rng  = np.random.default_rng()
                arr  = np.zeros((512, 512, 3), dtype=np.uint8)
                for ch, baze in enumerate([80, 120, 160]):
                    arr[:, :, ch] = np.clip(
                        np.linspace(baze, baze + 120, 512).reshape(1, 512).repeat(512, 0)
                        + rng.integers(-10, 10, (512, 512)), 0, 255)
                orig = Image.fromarray(arr)

            os.makedirs("output", exist_ok=True)
            self.gen_orig = orig
            wm = Iegulditajs(metode="dct").iegult(orig, zin, cels="output/watermarked_meta.png")
            met = MetrikuVertetajs().novertet(orig, wm)
            self.gen_wm = wm

            try:
                atr   = iegut_atrasanas_vietu(ip) or {}
                dalas = zin.split("|")
                now   = datetime.now()
                saglabat(
                    uzvedne=uzvedne, ip=ip,
                    datums=dalas[1] if len(dalas) > 1 else now.strftime("%Y-%m-%d"),
                    laiks=dalas[2]  if len(dalas) > 2 else now.strftime("%H:%M:%S"),
                    pilseta=atr.get("pilsēta", "Nezināma"),
                    valsts=atr.get("valsts",   "Nezināma"),
                    psnr=met["psnr"], fails="output/watermarked_meta.png")
            except Exception:
                pass

            self.sakne.after(0, lambda: self._radit_attelu(
                self.gen_etikete, self._gen_lab, wm,
                "Ģenerētais attēls", self._gen_pak_var))
            self.sakne.after(0, lambda p=met["psnr"], s=met["ssim"]: self._gen_beidzas(p, s))

        threading.Thread(target=_darbs, daemon=True).start()

    def _faila_nosaukums(self) -> str:
        vardi = self.gen_uzvedne.get().strip().split()[:3]
        pp    = "_".join(re.sub(r"[^a-zA-Z0-9]", "", w) for w in vardi).lower()[:30] or "image"
        ip    = getattr(self, "publik_ip", None) or "0.0.0.0"
        dalas = ip.split(".")
        ip_p  = f"{dalas[-2]}_{dalas[-1]}" if len(dalas) == 4 else "0_0"
        now   = datetime.now()
        return f"{pp}_{now.strftime('%Y%m%d')}_{now.strftime('%H%M%S')}_{ip_p}.png"

    def saglabat_attelu(self):
        if self.gen_wm is None:
            messagebox.showwarning("!", "Vispirms ģenerē attēlu!"); return
        cels = filedialog.asksaveasfilename(
            defaultextension=".png", filetypes=[("PNG attēls", "*.png")],
            initialfile=self._faila_nosaukums(), title="Saglabāt ūdenszīmētu attēlu")
        if cels:
            self.gen_wm.save(cels, format="PNG")
            vecs = self.saglabat_poga.iegut("text")
            self.saglabat_poga.konfiguret(text="✓  Saglabāts!")
            self.sakne.after(2000, lambda: self.saglabat_poga.konfiguret(text=vecs))

    def atvert_attelu(self):
        cels = filedialog.askopenfilename(
            filetypes=[("Attēli", "*.png *.jpg *.jpeg *.bmp *.tiff")])
        if not cels: return
        self.ver_attels = Image.open(cels).convert("RGB")
        self._radit_attelu(self.ver_etikete, self._ver_lab, self.ver_attels,
                            "Ielādētais attēls", self._ver_pak_var)
        self._notirit_rezultatu()

    def verificet(self):
        if self.ver_attels is None:
            messagebox.showwarning("!", "Vispirms atver attēlu!"); return
        self._statuss("Skenē...")

        def _darbs():
            _nos = {0: "oriģinālo", 90: "90°", 180: "180°", 270: "270°"}
            def _rot_cb(p):
                if p:
                    self.sakne.after(0, lambda n=_nos.get(p, f"{p}°"):
                                     self._statuss(f"Skenē {n}..."))
            try:
                rez     = Izvelcejs(metode="dct", zinojuma_garums=32).izvilkt(
                    self.ver_attels, rotacija_cb=_rot_cb)
                parsets  = rez.get("parsēts",  {"derīgs": False})
                rotacija = rez.get("rotācija", None)
            except Exception:
                parsets, rotacija = {"derīgs": False}, None
            atr = iegut_atrasanas_vietu(parsets.get("ip", "")) if parsets.get("derīgs") else {}
            self.sakne.after(300, lambda: self._radit_rezultatu(parsets, atr, rotacija))

        threading.Thread(target=_darbs, daemon=True).start()

    def _notirit_rezultatu(self):
        for w in self._rez_lauks.winfo_children():
            w.destroy()

    def _statuss(self, teksts):
        self._notirit_rezultatu()
        tk.Label(self._rez_lauks, text=teksts, bg=PANELIS, fg=VIDEJS,
                 font=("Arial", 10), anchor="w").pack(anchor="w")

    def _radit_rezultatu(self, parsets, atrasanas, rotacija=None):
        self._notirit_rezultatu()
        if parsets.get("derīgs"):
            kaste = self._info_kaste(
                self._rez_lauks, ZALS_FONS, ZALS, "✓  Ūdenszīme atrasta",
                [("IP:",     parsets["ip"]),
                 ("Datums:", parsets["datums"]),
                 ("Laiks:",  parsets["laiks"])])
            if atrasanas:
                pilseta = atrasanas.get("pilsēta", "")
                valsts  = atrasanas.get("valsts",  "")
                lat     = atrasanas.get("lat", 0.0)
                lon     = atrasanas.get("lon", 0.0)
                tk.Frame(kaste, bg=ZALS, height=1).pack(fill=tk.X, pady=6)
                tk.Label(kaste, text=", ".join(filter(None, [pilseta, valsts])),
                         bg=ZALS_FONS, fg=TUMSS, font=("Arial", 9, "bold"),
                         anchor="w").pack(anchor="w")
                ip_s, dat_s, laik_s = parsets["ip"], parsets["datums"], parsets["laiks"]
                mb = _PogaRamis(kaste, "Atvērt karti", ZILS, "white", ("Arial", 10), 6,
                                None, pack_kw=dict(fill=tk.NONE, anchor="w", pady=(8, 0)))
                mb.hover(ZILS, ZILS_HV)
                def _karte(_b=mb, _lat=lat, _lon=lon, _ip=ip_s,
                            _pil=pilseta, _val=valsts, _d=dat_s, _l=laik_s):
                    from src.utils.map_generator import atvert_karti
                    atvert_karti(_lat, _lon, _ip, _pil, _val, _d, _l)
                    _b.konfiguret(text="✓  Karte atvērta", bg="#16A34A")
                    _b._arejais.after(3000, lambda: _b.konfiguret(text="Atvērt karti", bg=ZILS))
                mb._darbiba = _karte
                for w in (mb._arejais, mb._etikete):
                    w.bind("<Button-1>", lambda e: _karte())
            else:
                tk.Label(kaste, text="Atrašanās vieta: privāts IP",
                         bg=ZALS_FONS, fg=VIDEJS, font=("Arial", 9),
                         anchor="w").pack(anchor="w", pady=(6, 0))
            if rotacija:
                tk.Label(kaste, text=f"↻ Pagriezts par {rotacija}°",
                         bg=ZALS_FONS, fg=VIDEJS, font=("Arial", 9, "italic"),
                         anchor="w").pack(anchor="w", pady=(4, 0))
        else:
            self._info_kaste(self._rez_lauks, SARK_FONS, SARKANS, "✗  Nav atrasta",
                             [(None, "•  Nav ģenerēts ar šo sistēmu"),
                              (None, "•  Saglabāts JPEG formātā"),
                              (None, "•  Apgriezts vai pagriezts")])

    def _radit_attelu(self, etikete, panelis, attels, paraksts, pak_var):
        panelis.update_idletasks()
        aw = max(panelis.winfo_width()  - 40, 200)
        ah = max(panelis.winfo_height() - 60, 200)
        t  = attels.copy()
        t.thumbnail((min(aw, 700), min(ah, 580)), Image.LANCZOS)
        foto = ImageTk.PhotoImage(t)
        etikete.configure(image=foto, text="", bg=FONS)
        etikete.image = foto
        etikete.place(relx=0.5, rely=0.46, anchor="center")
        pak_var.set(paraksts)

    def _vest_pogas(self, aktivs: bool):
        if aktivs:
            self._vest_skat_poga.config(bg=TUMSS, fg="white", cursor="hand2")
            self._vest_dl_poga.config(bg=TUMSS, fg="white", cursor="hand2")
            self._vest_skat_poga.bind("<Button-1>", lambda e: self._apskatit())
            self._vest_dl_poga.bind("<Button-1>",   lambda e: self._lejupladet())
        else:
            self._vest_skat_poga.config(bg=MALA, fg=VIDEJS, cursor="")
            self._vest_dl_poga.config(bg=MALA,   fg=VIDEJS, cursor="")
            self._vest_skat_poga.unbind("<Button-1>")
            self._vest_dl_poga.unbind("<Button-1>")

    def _vest_izvele(self, _=None):
        self._vest_pogas(bool(self._koks.selection()))

    def _izveletais(self) -> dict:
        izvele = self._koks.selection()
        return getattr(self, "_vest_ieraksti", {}).get(izvele[0], {}) if izvele else {}

    def _apskatit(self):
        ier   = self._izveletais()
        fails = ier.get("fails", "")
        if not fails or not os.path.exists(fails):
            messagebox.showwarning("Nav attēla",
                "Attēla fails nav atrodams.\n"
                "Iespējams, tas tika pārrakstīts ar jaunu ģenerēšanu."); return
        logs = tk.Toplevel(self.sakne)
        logs.title(ier.get("uzvedne", "Attēls")[:50])
        logs.configure(bg=FONS)

        galv = tk.Frame(logs, bg=PANELIS, padx=16, pady=12)
        galv.pack(fill=tk.X)
        tk.Label(galv, text=ier.get("uzvedne", "")[:70], bg=PANELIS, fg=TUMSS,
                 font=("Arial", 11, "bold"), anchor="w").pack(anchor="w")
        psnr  = ier.get("psnr", 0)
        psnr_s = f"{psnr:.1f} dB" if psnr and psnr != float("inf") else "∞ dB"
        tk.Label(galv,
                 text=f"{ier.get('datums','')}  {ier.get('laiks','')}  •  "
                      f"IP: {ier.get('ip','')}  •  PSNR: {psnr_s}",
                 bg=PANELIS, fg=VIDEJS, font=("Arial", 9), anchor="w"
                 ).pack(anchor="w", pady=(3, 0))
        tk.Frame(logs, bg=MALA, height=1).pack(fill=tk.X)

        att = Image.open(fails).convert("RGB")
        att.thumbnail((640, 480), Image.LANCZOS)
        foto = ImageTk.PhotoImage(att)
        el = tk.Label(logs, image=foto, bg=FONS, padx=20, pady=20)
        el.image = foto; el.pack()

        logs.update_idletasks()
        w = el.winfo_reqwidth() + 40
        h = el.winfo_reqheight() + galv.winfo_reqheight() + 60
        logs.geometry(f"{w}x{h}+{(logs.winfo_screenwidth()-w)//2}+{(logs.winfo_screenheight()-h)//2}")

    def _lejupladet(self):
        import shutil
        ier   = self._izveletais()
        fails = ier.get("fails", "")
        if not fails or not os.path.exists(fails):
            messagebox.showwarning("Nav attēla",
                "Attēla fails nav atrodams.\n"
                "Iespējams, tas tika pārrakstīts ar jaunu ģenerēšanu."); return
        vardi = ier.get("uzvedne", "image").split()[:3]
        pp    = "_".join(re.sub(r"[^a-zA-Z0-9]", "", w) for w in vardi).lower()[:30] or "image"
        ieteiktais = f"{pp}_{ier.get('datums','').replace('-','')}_{ier.get('laiks','').replace(':','')}.png"
        merkis = filedialog.asksaveasfilename(
            defaultextension=".png", filetypes=[("PNG attēls", "*.png")],
            initialfile=ieteiktais, title="Saglabāt attēlu")
        if merkis:
            shutil.copy2(fails, merkis)
            vecs = self._vest_dl_poga.cget("text")
            self._vest_dl_poga.config(text="✓  Saglabāts!")
            self._vest_dl_poga.after(2500, lambda: self._vest_dl_poga.config(text=vecs))

    def _iegut_ip(self):
        self.publik_ip = iegut_ip()

    def _starpibas_karte(self):
        if self.gen_orig is None or self.gen_wm is None:
            return
        orig_a = np.array(self.gen_orig.convert("RGB"), dtype=np.float64)
        wm_a   = np.array(self.gen_wm.convert("RGB"),   dtype=np.float64)
        diff_a = np.clip(np.abs(orig_a - wm_a) * 10, 0, 255).astype(np.uint8)
        diff   = Image.fromarray(diff_a)

        logs = tk.Toplevel(self.sakne)
        logs.title("Starpības karte")
        logs.configure(bg=FONS)
        logs.resizable(False, False)

        hdr = tk.Frame(logs, bg=PANELIS, padx=16, pady=12)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="Starpības karte (×10 pastiprinājums)",
                 bg=PANELIS, fg=TUMSS, font=("Arial", 12, "bold"), anchor="w").pack(anchor="w")
        tk.Label(hdr, text="Tumšs = maza atšķirība  •  Gaišs = liela atšķirība",
                 bg=PANELIS, fg=VIDEJS, font=("Arial", 9), anchor="w").pack(anchor="w", pady=(2, 0))
        tk.Frame(logs, bg=MALA, height=1).pack(fill=tk.X)

        ramis = tk.Frame(logs, bg=FONS, padx=20, pady=20)
        ramis.pack()
        psnr_v = MetrikuVertetajs().psnr(orig_a, wm_a)
        psnr_s = f"PSNR: {psnr_v:.2f} dB" if psnr_v != float("inf") else "PSNR: ∞ dB"

        for attels, uzraksts, apraksts in [
            (self.gen_orig, "Oriģināls",       ""),
            (self.gen_wm,   "Ūdenszīmēts",     ""),
            (diff,          "Starpība (×10)",   psnr_s),
        ]:
            kol = tk.Frame(ramis, bg=FONS)
            kol.pack(side=tk.LEFT, padx=10)
            tk.Label(kol, text=uzraksts, bg=FONS, fg=TUMSS,
                     font=("Arial", 10, "bold")).pack(pady=(0, 6))
            t = attels.copy()
            t.thumbnail((260, 260), Image.LANCZOS)
            foto = ImageTk.PhotoImage(t)
            el = tk.Label(kol, image=foto, bg=FONS)
            el.image = foto
            el.pack()
            if apraksts:
                tk.Label(kol, text=apraksts, bg=FONS, fg=VIDEJS,
                         font=("Arial", 9)).pack(pady=(4, 0))

        logs.update_idletasks()
        w, h = logs.winfo_reqwidth(), logs.winfo_reqheight()
        logs.geometry(f"{w}x{h}+{(logs.winfo_screenwidth()-w)//2}+{(logs.winfo_screenheight()-h)//2}")

    def _analizes_cilne(self):
        self.anal_saturs = tk.Frame(self._laukums, bg=FONS)
        sanj = tk.Frame(_sanjosla(self.anal_saturs), bg=PANELIS)
        sanj.pack(fill=tk.BOTH, expand=True, padx=16, pady=20)

        _sadala(sanj, "Analīze")
        _sekundara(sanj, "Ielādēt attēlu", self._anal_ielad)
        self._anal_fails_var = tk.StringVar(value="Nav ielādēts attēls")
        tk.Label(sanj, textvariable=self._anal_fails_var, bg=PANELIS, fg=VIDEJS,
                 font=("Arial", 8), anchor="w", wraplength=260).pack(fill=tk.X, pady=(2, 10))

        _majiena(sanj, "Ieguldīšanas metode:")
        self._anal_metode = tk.StringVar(value="dct")
        for m, t in [("lsb", "LSB"), ("dct", "DCT"), ("dwt", "DWT")]:
            tk.Radiobutton(sanj, text=t, variable=self._anal_metode, value=m,
                           bg=PANELIS, fg=TUMSS, font=("Arial", 10),
                           selectcolor=PANELIS, activebackground=PANELIS,
                           cursor="hand2").pack(anchor="w")

        tk.Frame(sanj, bg=PANELIS, height=8).pack()
        _majiena(sanj, "Testa ziņojums:")
        self._anal_zinojums = tk.StringVar(value="TEST001")
        tk.Entry(sanj, textvariable=self._anal_zinojums, font=("Arial", 10),
                 relief=tk.SOLID, bd=1, highlightthickness=1, highlightbackground=MALA,
                 fg=TUMSS, bg=PANELIS).pack(fill=tk.X, pady=(0, 4))

        _atdalitajs(sanj)
        _primara(sanj, "Uzbrukumu tests", self._palaist_testu)
        tk.Frame(sanj, bg=PANELIS, height=6).pack()
        _sekundara(sanj, "Salīdzināt metodes", self._palaist_salidzinajumu)
        self._anal_statuss = tk.Label(sanj, text="Ielādē attēlu, lai sāktu",
                                       bg=PANELIS, fg=VIDEJS, font=("Arial", 9),
                                       anchor="w", wraplength=260)
        self._anal_statuss.pack(fill=tk.X, pady=(10, 0))

        laba = tk.Frame(self.anal_saturs, bg=FONS)
        laba.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        aug = tk.Frame(laba, bg=PANELIS)
        aug.pack(fill=tk.X)
        self._anal_galvene = tk.Label(aug, text="Analīzes rīks", bg=PANELIS, fg=TUMSS,
                                       font=("Arial", 13, "bold"), padx=24, pady=16, anchor="w")
        self._anal_galvene.pack(side=tk.LEFT)
        tk.Frame(laba, bg=MALA, height=1).pack(fill=tk.X)
        self._anal_koks_ramis = tk.Frame(laba, bg=FONS)
        self._anal_koks_ramis.pack(fill=tk.BOTH, expand=True, padx=24, pady=16)
        tk.Label(self._anal_koks_ramis,
                 text="Ielādē attēlu un izvēlies analīzes veidu",
                 bg=FONS, fg="#BBBBBB", font=("Arial", 12)
                 ).place(relx=0.5, rely=0.4, anchor="center")

    def _anal_ielad(self):
        cels = filedialog.askopenfilename(
            filetypes=[("Attēli", "*.png *.jpg *.jpeg *.bmp *.tiff")])
        if not cels:
            return
        self.anal_attels = Image.open(cels).convert("RGB")
        nos = os.path.basename(cels)
        self._anal_fails_var.set(nos[:38] + ("…" if len(nos) > 38 else ""))
        self._anal_statuss.config(text="Attēls ielādēts. Izvēlies analīzi.")

    def _atjaunot_koku(self, cols, hdr, plat, rindikas, title):
        self._anal_galvene.config(text=title)
        for w in self._anal_koks_ramis.winfo_children():
            w.destroy()
        st = ttk.Style()
        st.configure("Anal.Treeview", background=PANELIS, fieldbackground=PANELIS,
                     foreground=TUMSS, rowheight=30, font=("Arial", 10))
        st.configure("Anal.Treeview.Heading", background=GAISS, foreground=TUMSS,
                     font=("Arial", 10, "bold"))
        st.map("Anal.Treeview", background=[("selected", "#E8EAF6")],
               foreground=[("selected", TUMSS)])
        koks = ttk.Treeview(self._anal_koks_ramis, columns=cols, show="headings",
                             style="Anal.Treeview")
        koks.tag_configure("ok",   background="#F0FBF4", foreground="#166534")
        koks.tag_configure("fail", background="#FEF0F0", foreground="#991B1B")
        for c in cols:
            koks.heading(c, text=hdr[c])
            koks.column(c, width=plat[c], minwidth=50, anchor="w")
        vsb = ttk.Scrollbar(self._anal_koks_ramis, orient="vertical", command=koks.yview)
        koks.configure(yscrollcommand=vsb.set)
        koks.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        vsb.pack(side=tk.RIGHT, fill=tk.Y)
        for rinda in rindikas:
            tag = ""
            if rinda and rinda[-1] in ("✓", "✗"):
                tag = "ok" if rinda[-1] == "✓" else "fail"
            koks.insert("", "end", values=rinda, tags=(tag,) if tag else ())

    def _palaist_testu(self):
        if self.anal_attels is None:
            messagebox.showwarning("!", "Vispirms ielādē attēlu!"); return
        metode = self._anal_metode.get()
        zin    = self._anal_zinojums.get().strip() or "TEST"
        self._anal_statuss.config(text="Iegulst ūdenszīmi...")

        def _darbs():
            try:
                wm        = Iegulditajs(metode=metode).iegult(self.anal_attels, zin)
                orig_biti = zinojums_uz_bitiem(zin)
                met       = MetrikuVertetajs()
                sim       = UzbrukumuSimulators()
                rindikas  = []

                ext = _izvilkt_raw_biti(wm, metode)
                n   = min(len(orig_biti), len(ext))
                ber = met.ber(orig_biti[:n], ext[:n]) if n > 0 else 1.0
                rindikas.append(("Bez uzbrukuma", "—",
                                 f"{ber * 100:.1f}", "✓" if ber < 0.1 else "✗"))

                for k, fn in sim.iegut_uzbrukumus().items():
                    nos = _UZB_NOS.get(k, k)
                    self.sakne.after(0, lambda s=nos:
                                     self._anal_statuss.config(text=f"Testē: {s}..."))
                    uzbrukts  = fn(wm)
                    psnr_val  = met.psnr(
                        np.array(wm.convert("RGB"),        dtype=np.float64),
                        np.array(uzbrukts.convert("RGB"),  dtype=np.float64))
                    ext2 = _izvilkt_raw_biti(uzbrukts, metode)
                    n2   = min(len(orig_biti), len(ext2))
                    ber2 = met.ber(orig_biti[:n2], ext2[:n2]) if n2 > 0 else 1.0
                    psnr_s = f"{psnr_val:.2f}" if psnr_val != float("inf") else "∞"
                    rindikas.append((nos, psnr_s,
                                     f"{ber2 * 100:.1f}", "✓" if ber2 < 0.1 else "✗"))

                cols = ("uzbrukums", "psnr", "ber", "atrasts")
                hdr  = {"uzbrukums": "Uzbrukums", "psnr": "PSNR pēc uzb. (dB)",
                        "ber": "BER (%)", "atrasts": "Atrasts"}
                plat = {"uzbrukums": 200, "psnr": 160, "ber": 90, "atrasts": 80}
                self.sakne.after(0, lambda: self._atjaunot_koku(cols, hdr, plat, rindikas,
                                                                 f"Uzbrukumu tests — {metode.upper()}"))
                self.sakne.after(0, lambda: self._anal_statuss.config(text="✓  Tests pabeigts"))
            except Exception as e:
                self.sakne.after(0, lambda: self._anal_statuss.config(text=f"Kļūda: {e}"))

        threading.Thread(target=_darbs, daemon=True).start()

    def _palaist_salidzinajumu(self):
        if self.anal_attels is None:
            messagebox.showwarning("!", "Vispirms ielādē attēlu!"); return
        zin = self._anal_zinojums.get().strip() or "TEST"
        self._anal_statuss.config(text="Salīdzina metodes...")

        def _darbs():
            try:
                met       = MetrikuVertetajs()
                orig_biti = zinojums_uz_bitiem(zin)
                rindikas  = []
                for metode, nos in [("lsb", "LSB"), ("dct", "DCT"), ("dwt", "DWT")]:
                    self.sakne.after(0, lambda n=nos:
                                     self._anal_statuss.config(text=f"Testē: {n}..."))
                    try:
                        wm    = Iegulditajs(metode=metode).iegult(self.anal_attels, zin)
                        m     = met.novertet(self.anal_attels, wm)
                        ext   = _izvilkt_raw_biti(wm, metode)
                        n_b   = min(len(orig_biti), len(ext))
                        ber   = met.ber(orig_biti[:n_b], ext[:n_b]) if n_b > 0 else 1.0
                        psnr_s = f"{m['psnr']:.2f}" if m['psnr'] != float("inf") else "∞"
                        rindikas.append((nos, psnr_s, f"{m['ssim']:.4f}", f"{ber * 100:.1f}"))
                    except Exception:
                        rindikas.append((nos, "—", "—", "—"))

                cols = ("metode", "psnr", "ssim", "ber")
                hdr  = {"metode": "Metode", "psnr": "PSNR (dB)",
                        "ssim": "SSIM", "ber": "BER (%)"}
                plat = {"metode": 180, "psnr": 120, "ssim": 110, "ber": 100}
                self.sakne.after(0, lambda: self._atjaunot_koku(cols, hdr, plat, rindikas,
                                                                 "Metožu salīdzinājums"))
                self.sakne.after(0, lambda: self._anal_statuss.config(text="✓  Salīdzinājums pabeigts"))
            except Exception as e:
                self.sakne.after(0, lambda: self._anal_statuss.config(text=f"Kļūda: {e}"))

        threading.Thread(target=_darbs, daemon=True).start()


if __name__ == "__main__":
    _devnull = open(os.devnull, "w")
    sys.stdout = _devnull
    sys.stderr = _devnull
    sakne = tk.Tk()
    Lietotne(sakne)
    sakne.mainloop()
