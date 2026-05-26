# StegMI — Neredzamu steganogrāfisku ūdenszīmju pielietošana mākslīgā intelekta ģenerētos attēlos

Bakalaura darbs — RTU DITF 2025/2026  
Autore: Anete Kielbicka  
Vadītājs: Asoc. prof. Dr.sc.ing. Dmitrijs Bļizņuks

---

## Par projektu

StegMI ir darbvirsmas lietotne, kas automātiski iegulda neredzamas digitālās ūdenszīmes AI ģenerētos attēlos. Ūdenszīme ir pilnīgi neredzama cilvēka acij — attēls vizuāli neatšķiras no oriģināla — taču satur ģeneratora publisko IP adresi, ģenerēšanas datumu un laiku. Jebkurš var vēlāk pārbaudīt, kas un kad attēlu ir radījis.

Lietotne balstās uz trīs klasiskiem steganogrāfijas algoritmiem (LSB, DCT, DWT) un piedāvā pilnīgu rīkkopumu gan praktiskai attēlu marķēšanai, gan akadēmiskai metožu analīzei un robustuma testēšanai.

---

## Galvenās iespējas

- Attēlu ģenerēšana ar Stable Diffusion vai sintētisku gradientu (ja GPU nav pieejams)
- Neredzamas ūdenszīmes automātiska iegulšana ar IP adresi, datumu un laiku
- Jebkura attēla pārbaude — metadatu izvilkšana no ūdenszīmes
- Ģeogrāfiskās atrašanās vietas noteikšana no iegultās IP adreses (ip-api.com)
- Interaktīva karte pārlūkā (Folium / OpenStreetMap)
- Ģenerēšanas vēsture ar meklēšanu un filtriem
- Starpības karte — vizuāls oriģināla un ūdenszīmētā attēla salīdzinājums
- Uzbrukumu robustuma tests — 11 uzbrukumu veidi un BER/PSNR rādītāji
- Metožu salīdzinājums — LSB, DCT un DWT blakus uz viena attēla
- Robusta izvilkšana — izdzīvo rotāciju, apgriešanu, mēroga maiņu un Retina ekrānuzņēmumus

---

## Prasības

- Python 3.11 (ieteicams — testēts ar Homebrew Python 3.11 uz macOS)
- macOS 12+ vai Linux (Windows nav testēts)
- Interneta pieslēgums IP uzmeklēšanai un kartes attēlošanai
- Pēc izvēles: NVIDIA vai Apple GPU ātrākai Stable Diffusion ģenerēšanai

---

## Uzstādīšana

```bash
# 1. Klonēt vai izpakot projektu
cd watermark-ai-images

# 2. Instalēt visas atkarības
pip3.11 install -r requirements.txt
```

> macOS piezīme: Sistēmas Python 3.9 var radīt Tkinter saderības problēmas.
> Izmantojiet Homebrew Python 3.11: `brew install python@3.11`

---

## Lietotnes palaišana

### macOS — dubultklikšķis uz `StegMI.app`

Fails `StegMI.app` ir macOS lietotņu kopne — izskatās kā ikona Finder logā.  
Pirmo reizi: labais klikšķis → Atvērt → Atvērt (macOS drošības brīdinājums).  
Nākamreiz — vienkāršs dubultklikšķis.

### Windows — dubultklikšķis uz `StegMI.bat`

Izmanto `pythonw`, lai palaistu bez konsoles loga.  
Tiek atvērts tieši grafiskais interfeiss.

### Linux — dubultklikšķis uz `StegMI.sh`

Failu pārvaldniekā jāatzīmē kā izpildāms (Mark as executable), pēc tam dubultklikšķis.

### Terminālis (visas platformas)

```bash
python3.11 app.py
```

---

## Kā lietot — cilne pa cilnei

Lietotne ir sadalīta četrās cilnēs augšējā navigācijas joslā:  
Ģenerēšana · Verifikācija · Vēsture · Analīze

---

### Cilne 1 — Ģenerēšana

Šī cilne ģenerē jaunu attēlu pēc teksta apraksta un automātiski iegulda neredzamu ūdenszīmi.

Solis pa solim:

1. Ieraksti uzvedni angļu valodā teksta laukā (piemēram, `a cat on a chair`).
2. Nospied "Ģenerēt attēlu" — poga kļūst neaktīva un sākas fona process:
   - Lietotne iegūst tavu publisko IP adresi (api.ipify.org).
   - Tiek ģenerēts attēls ar Stable Diffusion. Ja GPU vai modelis nav pieejams — tiek radīts sintētisks gradientu attēls.
   - Ūdenszīme ar formātu `IP|GGGG-MM-DD|HH:MM:SS` tiek iegulta DCT metodē, neredzami.
   - Tiek aprēķinātas kvalitātes metrikas (PSNR, SSIM).
   - Ieraksts tiek automātiski saglabāts ģenerēšanas vēsturē.
3. Progresa josla rāda norisi ar procentiem.
4. Kad gatavs — attēls parādās labajā zonā, zem pogas rādās:
   - PSNR (Peak Signal-to-Noise Ratio) — attēla kvalitāte dB. Augstāks = labāk. Tipiska vērtība ≈ 50 dB.
   - SSIM (Structural Similarity Index) — strukturālā līdzība 0–1. Augstāks = labāk. Tipiska vērtība > 0.997.
   - Metode: DCT.
5. Nospied "Saglabāt attēlu" — atveras saglabāšanas dialogs ar automātiski ieteiktu faila nosaukumu formātā `uzvedne_datums_laiks_ip.png`.
6. Nospied "Starpības karte" — atveras jauns logs ar trim attēliem blakus:
   - Oriģināls (pirms ūdenszīmes)
   - Ūdenszīmētais attēls
   - Starpība × 10 (pikseļu atšķirības pastiprinātas 10 reizes vizuālai demonstrācijai)
   - Tiek rādīts PSNR starp oriģinālu un ūdenszīmēto.

Piezīme par Stable Diffusion: modelis (~4–5 GB) tiek automātiski lejupielādēts pirmo reizi un saglabāts `~/.cache/huggingface/hub/`. Projekta mapē nav nekādu modeļa failu.

---

### Cilne 2 — Verifikācija

Šī cilne pārbauda jebkuru attēlu — vai tajā ir iegulta ūdenszīme un kas tajā ir ierakstīts.

Solis pa solim:

1. Nospied "Atvērt attēlu" — atveras fails no diska (PNG, JPG, BMP, TIFF).
2. Attēls parādās labajā zonā.
3. Nospied "Nolasīt ūdenszīmi" — sākas fona analīze:
   - Tiek skenētas 4 orientācijas (0°, 90°, 180°, 270°) — apgrieztu attēlu apstrādei.
   - Katrai orientācijai tiek mēģināti vairāki mērogi (0.25×, 0.5×, 0.75×, 1.0×, 1.5×, 2.0×) — Retina 2× ekrānuzņēmumu atpazīšanai.
   - Ja nepieciešams, tiek izmēģinātas nobīdes un malu aizpildīšana — deltas ieguldīšanas apgriešanas gadījumā.
   - DCT koeficientu balsošana (7× atkārtojums ar majoritātes loģiku) nodrošina robustumu trokšņa gadījumā.
4. Ja ūdenszīme atrasta — zaļā kastīte rāda:
   - IP adrese — ģeneratora publiskā IP adrese.
   - Datums un Laiks — precīzs ģenerēšanas moments.
   - Atrašanās vieta — pilsēta un valsts no ip-api.com.
   - Poga "Atvērt karti" — atveras interaktīva Folium karte pārlūkā ar marķieri, apli ∼1 km rādiusā un visu iegulto informāciju uznirstošajā logā.
   - Ja attēls bija pagriezts — rādīts pagrieziena leņķis.
5. Ja ūdenszīme nav atrasta — sarkanā kastīte ar iespējamiem iemesliem:
   - Nav ģenerēts ar šo sistēmu.
   - Saglabāts JPEG formātā (JPEG kompresija bojā DCT ūdenszīmi).
   - Apgriezts vai pagriezts vairāk par atbalstīto robežu.

---

### Cilne 3 — Vēsture

Automātisks žurnāls ar visiem šajā lietotnes instancē ģenerētajiem attēliem.

Tabulas kolonnas:

| Kolonna | Apraksts |
|---|---|
| Datums | Ģenerēšanas datums |
| Laiks | Ģenerēšanas laiks |
| Uzvedne | Teksta apraksts, pēc kura radīts attēls |
| IP adrese | Ģeneratora publiskā IP |
| Atrašanās vieta | Pilsēta un valsts |
| PSNR (dB) | Attēla kvalitātes rādītājs |

Funkcijas:

- Filtri — katras kolonnas augšā ir meklēšanas lauks. Rakstot filtrē nekavējoties.
- ✕ Notīrīt — noņem visus filtrus uzreiz.
- ↻ Atjaunot — pārlasa vēstures failu un atjauno sarakstu.
- Apskatīt attēlu — izvēlies rindu un nospied pogu, lai atvērtu attēlu uznirstošajā logā ar uzvedni, datumu, laiku, IP un PSNR.
- Lejuplādēt — saglabā attēlu jaunā vietā diskā ar automātiski ieteiktu nosaukumu.
- Dubultklikšķis uz rindas — ātri atver attēlu skatīšanai.

Vēsture tiek glabāta failā `data/history.json` JSON formātā un saglabājas starp sesijām.

---

### Cilne 4 — Analīze

Akadēmiskās pētniecības rīks divu analīžu veikšanai uz jebkura attēla.

Kā sākt:

1. Nospied "Ielādēt attēlu" — izvēlies PNG, JPG, BMP vai TIFF failu.
2. Faila nosaukums parādās zem pogas.
3. Sadaļā "Ieguldīšanas metode" izvēlies vienu no:
   - LSB — Least Significant Bit (jaunākais bits)
   - DCT — Discrete Cosine Transform
   - DWT — Discrete Wavelet Transform
4. Laukā "Testa ziņojums" ievadi tekstu (noklusēti `TEST001`) — šis ziņojums tiks iegults un pēc tam mēģināts izvilkt.

---

#### Analīze 1 — Uzbrukumu tests

Nospied "Uzbrukumu tests" — lietotne automātiski:

1. Iegulda izvēlēto testa ziņojumu ar izvēlēto metodi.
2. Piemēro visus 11 uzbrukumu veidus secīgi.
3. Katram uzbrukumam aprēķina:
   - PSNR pēc uzbrukuma (dB) — cik ļoti uzbrukums sabojājis attēla kvalitāti.
   - BER (%) — Bit Error Rate — cik procentu bitu nav izvilkti pareizi pēc uzbrukuma.
   - Atrasts (✓/✗) — vai ūdenszīme joprojām atpazīstama (BER < 10%).
4. Rezultātu tabula rādīta krāsās: zaļš = ūdenszīme izdzīvoja, sarkans = neizdzīvoja.

11 uzbrukumu veidi:

| Uzbrukums | Apraksts |
|---|---|
| JPEG 90% | JPEG kompresija ar kvalitāti 90% |
| JPEG 75% | JPEG kompresija ar kvalitāti 75% |
| JPEG 50% | JPEG kompresija ar kvalitāti 50% |
| Izmērs ×0.5 | Samazina uz pusi, atjauno oriģinālo izmēru |
| Izmērs ×0.25 | Samazina uz ceturtdaļu, atjauno oriģinālo izmēru |
| Gausa troksnis | Pievieno Gausa troksni (σ=10) |
| Sāls & pipari | Nejaušas pikseļu vērtības 1% pikseļiem |
| Blur (viegls) | Gausa izplūde ar rādiusu 1 px |
| Blur (vidējs) | Gausa izplūde ar rādiusu 2 px |
| Apgriešana 5% | Noņem 5% no malām, atjauno oriģinālo izmēru |
| Rotācija 1° | Pagriež par 1°, aizpilda ar pelēku fonu |

---

#### Analīze 2 — Metožu salīdzinājums

Nospied "Salīdzināt metodes" — lietotne vienlaicīgi testē LSB, DCT un DWT uz izvēlētā attēla un rāda tabulu ar:

| Metode | PSNR (dB) | SSIM | BER (%) |
|---|---|---|---|
| LSB | ... | ... | ... |
| DCT | ... | ... | ... |
| DWT | ... | ... | ... |

Tas ļauj tieši salīdzināt, kura metode nodrošina labāku attēla kvalitāti un precīzāku ūdenszīmes izvilkšanu uz konkrēta attēla.

---

## Kā darbojas ūdenszīmes iegulšana

### Ziņojuma formāts

Iegultais ziņojums vienmēr ir šādā formātā:

```
{IP}|{GGGG-MM-DD}|{HH:MM:SS}
```

Piemērs: `95.68.84.94|2026-05-17|14:32:05`

Maksimālais garums: 32 baiti — ietilpst jebkura IPv4 adrese ar pilnu datumu un laiku.

### Bitu kodēšana

Ziņojums tiek pārveidots bitu virknē UTF-8 kodējumā ar 2 baitu garuma galveni. Pirms iegulšanas bitu virkne tiek atkārtota 7 reizes (izplātītā spektra pieeja) — ūdenszīmes izvilkšana izmanto majoritātes balsošanu, kas nodrošina robustumu pret nejaušiem trokšņiem.

### LSB metode

Iegulšana: oriģināla attēla sarkanā kanāla katra pikseļa jaunākais bits tiek aizstāts ar ūdenszīmes bitu.  
PSNR: parasti > 50 dB (gandrīz neatšķirams).  
Robustums: mazs — JPEG kompresija vai izmēra maiņa pilnībā iznīcina ūdenszīmi.

### DCT metode (noklusētā)

Iegulšana: attēls tiek pārveidots YCbCr krāsu telpā. Y kanāls (spilgtums) tiek dalīts 8×8 pikseļu blokos. Katram blokam tiek piemērota diskrētā kosinusu transformācija (2D DCT). Ūdenszīmes bits tiek iegults koeficientā [4,2] — mainot tā zīmi un amplitūdu.  
PSNR: tipiskā vērtība ≈ 50 dB.  
Robustums: laba izturēšana pret JPEG 75%+, vieglu blur un nelielu rotāciju.

### DWT metode

Iegulšana: Y kanālam tiek piemērota Haar vilnīša transformācija. Ūdenszīmes biti tiek iegulti LH un HL apakšjoslu koeficientos, mainot to zīmi.  
PSNR: parasti > 45 dB.  
Robustums: laba izturēšana pret gludināšanu, vidēja pret izmēra maiņu.

### Robusta izvilkšana

Izvilcējs mēģina atgūt ūdenszīmi secīgi:
1. Tiešā izvilkšana.
2. Četras rotācijas (0°, 90°, 180°, 270°).
3. Seši mērogi (0.25×, 0.5×, 0.75×, 1.0×, 1.5×, 2.0×).
4. Dažādas DCT bloku nobīdes.
5. Malu aizpildīšana ar pikseļu vērtībām.

---

## Kvalitātes metrikas

| Metrika | Apraksts | Laba vērtība |
|---|---|---|
| PSNR (dB) | Peak Signal-to-Noise Ratio — logaritmisks attēla kvalitātes rādītājs | > 40 dB |
| SSIM | Structural Similarity Index — strukturālā līdzība 0–1 | > 0.99 |
| MSE | Mean Squared Error — vidējā kvadrātiskā kļūda | < 10 |
| BER (%) | Bit Error Rate — kļūdaini izvilktu bitu īpatsvars | < 10% |

---

## Projekta struktūra

```
watermark-ai-images/
│
├── app.py                          # Galvenā darbvirsmas lietotne (Tkinter)
├── requirements.txt                # Python atkarības
│
├── StegMI.app/                     # macOS lietotne (dubultklikšķis)
│   └── Contents/
│       ├── MacOS/StegMI            # Izpildāmais skripts
│       └── Info.plist              # Lietotnes metadati
├── StegMI.bat                      # Windows palaišana (bez konsoles)
├── StegMI.sh                       # Linux palaišana
│
├── src/
│   ├── watermark/
│   │   ├── embedder.py             # LSB, DCT, DWT iegulšanas algoritmi
│   │   ├── metadata.py             # IP/datums/laiks ziņojuma formāts un IP uzmeklēšana
│   │   └── attacks.py              # 11 uzbrukumu simulācijas
│   ├── detector/
│   │   └── extractor.py            # Robusta izvilkšana (rotācija, mērogs, nobīdes)
│   ├── generator/
│   │   └── image_generator.py      # Stable Diffusion attēlu ģenerēšana
│   ├── metrics/
│   │   └── evaluator.py            # PSNR, SSIM, MSE, BER aprēķini
│   └── utils/
│       ├── map_generator.py        # Folium interaktīvā karte
│       └── history.py              # Ģenerēšanas vēsture (data/history.json)
│
├── data/
│   └── history.json                # Ģenerēšanas žurnāls (tiek veidots automātiski)
│
└── tests/
    └── test_watermark.py           # Vienībtesti (pytest)
```

Piezīme: `output/` mape tiek izveidota automātiski pirmajā ģenerēšanas reizē. Stable Diffusion modelis (~4–5 GB) tiek kešots `~/.cache/huggingface/hub/` — nav projekta mapē.

---

## Tehniskie parametri

| Parametrs | Vērtība |
|---|---|
| Noklusētā metode | DCT — Y kanāls, koeficients [4,2] |
| Pieejamās metodes | LSB, DCT, DWT |
| Atkārtojumi | 7× (majoritātes balsošana) |
| Ziņojuma ietilpība | 32 baiti (256 biti) |
| Tipiskais PSNR | ≈ 50 dB |
| Tipiskais SSIM | > 0.997 |
| Rotācijas atbalsts | 0°, 90°, 180°, 270° |
| Malu apgriešana | līdz ≈ 20% |
| Mēroga atbalsts | 0.25× līdz 2.0× (Retina ekrānuzņēmumi) |
| Uzbrukumu skaits | 11 |
| Ģenerēšanas metode | Stable Diffusion (stable-diffusion-v1-5) vai sintētisks gradients |

---

## Vienībtesti

```bash
python3.11 -m pytest tests/ -v
```

Testi pārbauda:
- Ziņojuma pārvēršanu bitos un atpakaļ
- LSB un DCT iegulšanu un izvilkšanu
- PSNR, SSIM un BER aprēķinu pareizību
- Uzbrukumu simulatoru darbību

---

## Licence

Izstrādāts kā bakalaura darbs Rīgas Tehniskajā universitātē,  
Datorzinātnes, informācijas tehnoloģijas un enerģētikas fakultātē (RTU DITF).

Izmantošanai akadēmiskos un pētnieciskos nolūkos.
