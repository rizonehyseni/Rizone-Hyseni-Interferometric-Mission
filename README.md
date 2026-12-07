# DAA-Projekt: SpOC 3 Interferometric Mission

Zgjidhje në Python për sfidën e ESA-s [SpOC 3 Challenge 2: Interferometric Mission](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About) (GECCO 2024), e realizuar për lëndën *Dizajni dhe Analiza e Algoritmeve*.

Qëllimi është të zgjidhen pozicionet dhe shpejtësitë fillestare të N satelitëve rreth një anijeje kryesore (*mothership*) që ndodhet në një orbitë Tokë–Hënë. Formacioni matet në t = 0, pas 1 dhe pas 2 periudhave orbitale. Në secilën matje duhet të ketë sa më shumë distanca të ndryshme mes satelitëve (*baselines*, sipas parimit të vizoreve Golomb) në rrafshet XY, XZ dhe YZ. Rezultati është matja më e dobët nga të tri.

| ID e problemit | Orbita | Satelitë | Rrjeta | Kufiri teorik |
|---|---|---|---|---|
| `tiny-observatory-in-dro` | DRO | 5 | 11×11×11 | 0.143 |
| `large-observatory-in-dro` | DRO | 40 | 21×21×21 | 2.786 |
| `large-observatory-in-halo` | Halo | 40 | 21×21×21 | 2.786 |

## Rezultatet

Zgjidhjet më të mira, të rillogaritura me vlerësuesin zyrtar të ESA-s, janë te [results/best/](results/best/). Krahasimi me renditjen zyrtare të garës është jozyrtar, sepse zgjidhjet nuk janë dorëzuar në platformë.

| Instanca | Score-i ynë | Vendi 1 në garë | Vendi ynë (jozyrtar) | Algoritmi |
|---|---|---|---|---|
| tiny | **0.143** | 0.143 | 1 (barazim) | Branch & Bound, optimum i vërtetuar |
| large DRO | **1.923** | 1.923 | 1 (barazim) | Hibridi + rinxehja e përsëritur |
| large Halo | **1.626** | 1.596 | 1 | Hibridi + rinxehja e përsëritur |

Krahasimi i algoritmeve me 10 seed × 60 s për çdo instancë (më i miri nga 10 seed-et; tabela e plotë me mesataret është te [results/summary.md](results/summary.md)):

| Algoritmi | tiny | large DRO | large Halo |
|---|---|---|---|
| Random search | 0.061 | 0.061 | 0.054 |
| Greedy | 0.116 | 0.867 | 0.691 |
| Branch & Bound | 0.143 | – | – |
| Simulated Annealing | 0.143 | 1.231 | 0.950 |
| **Hibridi** | **0.143** | **1.880** | **1.566** |
| CMA-ES (pygmo) | 0.020 | 0.053 | 0.013 |

![Konvergjenca e algoritmeve](analysis/figures/convergence.png)

## Si funksionon

**Vlerësuesi inkremental** ([src/core/evaluator.py](src/core/evaluator.py)). Për çdo kombinim kohë × plan mbahet një numërues për çdo diferencë të mundshme mes dy satelitëve. Kur lëviz një satelit, përditësohen vetëm 2(N−1)+1 diferencat e tij, pra O(N) për lëvizje, në vend të rindërtimit të plotë që bën vlerësuesi zyrtar. Rezultati është identik me atë të ESA-s dhe 8 deri në 26 herë më i shpejtë.

**Algoritmet** ([src/algorithms/](src/algorithms/)):

| Algoritmi | Ideja | Kostoja |
|---|---|---|
| Random search | Zgjidhje të rastësishme, niveli bazë | O(S · (N + G³)) |
| Greedy | Vendos satelitët një nga një aty ku shtojnë më shumë baseline | O(N² K) |
| Branch & Bound | Kërkim ekzakt me kufi 2rm + r(r−1) për plan, vetëm për tiny | O(C^N) në rastin më të keq |
| Simulated Annealing | Lëviz një satelit, pranon edhe lëvizje më të këqija sipas temperaturës | O(N) për hap |
| Hibridi | SA me lëvizje në hapësirën e pozicioneve: s' = s + M⁺e (katrorët më të vegjël) | O(N) për hap |
| CMA-ES | Optimizues i gatshëm nga pygmo, për krahasim | λ · O(N + G³) për gjeneratë |

Hibridi e zgjidh problemin kryesor: matrica M (9×6) që lidh gjendjen fillestare me pozicionet në t = 0, 1, 2 ka vlera singulare nga ~47 deri në ~0.2, ndaj një ndryshim i rastësishëm i gjendjes e hedh satelitin jashtë rrjetës. Pseudo-inversi M⁺ e kthen një lëvizje të dëshiruar në pozicione në gjendjen që e realizon. Rinxehja e përsëritur ([src/experiments/reheat.py](src/experiments/reheat.py)) e nis hibridin disa herë nga zgjidhja më e mirë me temperaturë të ulët dhe me energjinë *soft-min*, që përmirëson para së gjithash matjen më të dobët.

## Raporti

Raporti teknik i plotë, me modelin matematikor, analizën e algoritmeve dhe rezultatet, është te [docs/Raporti-Misioni-Interferometrik.pdf](docs/Raporti-Misioni-Interferometrik.pdf).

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

Kodi i ESA-s në `problems/` ka një ndryshim të vetëm për heyoka 7 (`sol[4]` → `sol[-1]`), i dokumentuar te [problems/README.md](problems/README.md).

## Përdorimi

Një algoritëm në një instancë:

```bash
python -c "
import numpy as np
from src.core.instances import load_instance
from src.algorithms.hybrid import hybrid
inst = load_instance('large-observatory-in-dro')
r = hybrid(inst, np.random.default_rng(0), max_seconds=30)
print(r.score, inst.score(r.x))"
```

Eksperimentet dhe përmbledhja:

```bash
# të gjitha algoritmet × 3 instanca × 10 seed, 60 s secili (~40 min me 4 procese)
python -m src.experiments.run --seeds 10 --seconds 60

# tabelat (results/summary.md, .csv) dhe grafikët (analysis/figures/)
python -m src.experiments.summarize

# hibridi 10 min × 10 seed në instancat e mëdha
python -m src.experiments.run --algorithms hybrid --instances large-observatory-in-dro large-observatory-in-halo --seeds 10 --seconds 600 --out results/long

# rinxehja e përsëritur nga zgjidhja më e mirë (4 raunde × 5 min)
python -m src.experiments.reheat --instance large-observatory-in-dro --start results/long/large-observatory-in-dro/hybrid --rounds 4 --seconds 300

# matja empirike e kompleksitetit kohor sipas N (~2 min): results/complexity.json dhe grafiku
python -m src.experiments.complexity
```

![Kompleksiteti kohor i algoritmeve](analysis/figures/complexity.png)

Grafiku (a) tregon që një hap i vlerësuesit inkremental është rreth 9 herë më i lirë se vlerësimi i plotë i ESA-s. Grafiku (b) mat kohën e çdo algoritmi për një sasi pune fikse, ndërsa N rritet nga 5 në 160. Grafiku (c) tregon rritjen eksponenciale të Branch & Bound në rastin më të keq.

## Struktura e repository-t

```
src/
  core/          instancat, dinamika dhe vlerësuesi inkremental
  algorithms/    Random, Greedy, B&B, SA, Hibridi, CMA-ES
  experiments/   ekzekutimi i eksperimenteve, rinxehja, tabelat dhe grafikët
problems/        kodi zyrtar i ESA-s
results/
  runs/          krahasimi 10 seed × 60 s (JSON për çdo ekzekutim)
  long/          hibridi 10 seed × 10 min
  reheat/        raundet e rinxehjes
  best/          zgjidhjet më të mira, të verifikuara me ESA-n
analysis/        grafikët
docs/            raporti teknik (PDF)
tests/           testet me pytest
```

## Testet

```bash
pytest
```

96 teste kontrollojnë çdo modul kundrejt vlerësuesit zyrtar të ESA-s.

## Licenca

Kodi i projektit ka licencë MIT (shih `LICENSE`). Kodi zyrtar i ESA-s në `problems/` ruan licencën e vet origjinale.
