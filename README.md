# DAA-Projekt: SpOC 3 Interferometric Mission

Zgjidhje në Python për sfidën e ESA-s [SpOC 3 Challenge 2: Interferometric Mission](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About) (GECCO 2024). Plani i plotë i projektit është te [docs/plan-projekti.md](docs/plan-projekti.md).

Qëllimi është të zgjidhen pozicionet dhe shpejtësitë fillestare të N satelitëve rreth një anijeje kryesore (*mothership*) që ndodhet në një orbitë Tokë–Hënë. Formacioni matet në t = 0, pas 1 dhe pas 2 periudhave orbitale. Në secilën matje duhet të ketë sa më shumë distanca të ndryshme mes satelitëve (*baselines*, sipas parimit të vizoreve Golomb) në rrafshet XY, XZ dhe YZ.

| ID e problemit | Orbita | Satelitë | Rrjeta |
|---|---|---|---|
| `tiny-observatory-in-dro` | DRO | 5 | 11×11 |
| `large-observatory-in-dro` | DRO | 40 | 21×21 |
| `large-observatory-in-halo` | Halo | 40 | 21×21 |

## Instalimi

Me [Miniforge](https://github.com/conda-forge/miniforge) (e rekomanduar):

```bash
conda env create -f environment.yml
conda activate spoc
```

Ose me `pip`:

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Struktura e repository-t

```
src/
  core/          instancat, matricat dhe vlerësuesi
  algorithms/    algoritmet (Random, Greedy, B&B, SA, Hibrid)
  experiments/   skriptet që ekzekutojnë eksperimentet
problems/        kodi zyrtar i ESA-s
analysis/        notebooks dhe grafikë
results/         zgjidhjet dhe matjet
tests/           testet me pytest
docs/            plani i projektit, raporti dhe prezantimi
```

## Testet

```bash
pytest
```

## Kontributi

Shih [CONTRIBUTING.md](CONTRIBUTING.md) për emërtimin e degëve, formatin e commit-eve dhe procesin e PR-ve.

## Licenca

Kodi i projektit ka licencë MIT (shih `LICENSE`). Kodi zyrtar i ESA-s në `problems/` ruan licencën e vet origjinale.
