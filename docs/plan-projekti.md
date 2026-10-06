# Misioni Interferometrik – Ideja e Projektit dhe Plani i Realizimit

Projekt për lëndën **Dizajni dhe Analiza e Algoritmeve (DAA)** · Rizonë Hyseni · tetor 2026

## 1. Hyrje

Qëllimi i projektit: të ndërtojmë dhe krahasojmë algoritme që vendosin një grup satelitësh në hapësirë në mënyrë optimale, dhe të analizojmë kompleksitetin dhe performancën e tyre.

Problemi është marrë nga sfida reale e Agjencisë Evropiane të Hapësirës (ESA): [SpOC 3 – Interferometric Mission](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About), pjesë e garës GECCO 2024. Kodi zyrtar i vlerësimit është publik në [esa/SpOC3](https://github.com/esa/SpOC3).

Ky dokument shpjegon së pari problemin me fjalë të thjeshta, pastaj si do ta zgjidhim: idenë, strukturat e të dhënave, algoritmet, mjetet dhe arkitekturën e kodit. Nuk shkruhet kod para se ky plan të aprovohet.

## 2. Problemi në detaj

Na duhet të zgjedhim pozicionin dhe shpejtësinë fillestare të N satelitëve, në mënyrë që distancat mes tyre të jenë sa më të ndryshme nga njëra-tjetra, dhe kjo të vlejë për dy orbita të plota.

### 2.1 Ideja fizike: një teleskop i madh nga shumë të vegjël

Për të parë yjet me rezolucion të lartë duhet një teleskop shumë i madh. Një alternativë më e lirë është **interferometria**: disa teleskopë të vegjël punojnë së bashku si një teleskop virtual i madh.

Çdo çift teleskopësh mat një "baseline", pra zhvendosjen (vektorin) nga një teleskop te tjetri. Çdo baseline e ndryshme jep informacion të ri për imazhin. Dy baseline të njëjta japin të njëjtin informacion, dhe njëra prej tyre është e humbur.

Prandaj teleskopët duhet vendosur si një **Golomb pattern**: një grup pikash ku çdo zhvendosje mes dy pikave është unike. Shembull 1D: pikat {0, 1, 4, 6} janë Golomb ruler, sepse distancat 1, 2, 3, 4, 5, 6 janë të gjitha të ndryshme.

### 2.2 Mothership dhe satelitët

- **Mothership** (anija mëmë) lëviz në një orbitë periodike në sistemin Tokë–Hënë. Orbita është fikse dhe e dhënë nga ESA: ose DRO (Distant Retrograde Orbit), ose Halo.
- **N satelitë** me teleskopë fluturojnë afër mothership-it, pa motorë: pasi i lëshojmë, lëvizin vetëm nga graviteti.
- Ne zgjedhim vetëm **kushtet fillestare** të çdo sateliti, relative ndaj mothership-it.

### 2.3 Vektori i vendimit (çfarë zgjedhim ne)

Për çdo satelit zgjedhim 6 numra realë: pozicionin (dx, dy, dz) dhe shpejtësinë (dvx, dvy, dvz). Gjithsej 6N numra, të renditur sipas komponentës:

```
x = [dx_1..dx_N, dy_1..dy_N, dz_1..dz_N, dvx_1..dvx_N, dvy_1..dvy_N, dvz_1..dvz_N]
```

Kufijtë: pozicionet në [−1, 1], shpejtësitë në [−10, 10]. Vlera ±1 është skaji i rrjetës ku maten baseline-t; mothership-i është në qendër (0, 0, 0).

### 2.4 Si vlerësohet një zgjidhje

1. **Tri kohë matjeje:** t = 0, t = 1 periodë dhe t = 2 periudha të mothership-it. ESA llogarit pozicionet e satelitëve në këto kohë.
2. **Zgjerimi i rrjetës:** në t = 1 dhe t = 2, pozicionet pjesëtohen me 1.23. Pra rrjeta lejon pak më shumë shpërndarje me kohën.
3. **Prerja:** çdo satelit që del jashtë [−1, 1] në ndonjë koordinatë nuk llogaritet më.
4. **Rrjeta:** satelitët e mbetur vendosen në një rrjetë kubike me G×G×G qeliza (G = grid size). Dy satelitë në të njëjtën qelizë llogariten si një.
5. **Tri plane:** rrjeta projektohet në planet XY, XZ dhe YZ.
6. **Fill factor:** për çdo plan llogariten të gjitha baseline-t (me autokorrelacion). Fill factor = numri i baseline-ve të ndryshme / (2G−1)².
7. **Rezultati:** për çdo kohë mblidhen 3 fill factor-ët. Merret koha më e **keqe** nga të trejat.

$$
f(x) = -\min_{k \in \{0,1,2\}} \left( F^{k}_{XY} + F^{k}_{XZ} + F^{k}_{YZ} \right)
$$

ESA e minimizon f, që do të thotë se ne maksimizojmë fill factor-in në momentin më të keq. Kujdes: teksti i sfidës shkruan "max", por kodi zyrtar përdor "min". Kodi është ai që vlerëson, prandaj ndjekim kodin.

### 2.5 Tri instancat

| Instanca | Orbita | Satelitë (N) | Rrjeta (G×G) | Variabla (6N) |
| --- | --- | --- | --- | --- |
| tiny-observatory-in-dro | DRO | 5 | 11×11 | 30 |
| large-observatory-in-dro | DRO | 40 | 21×21 | 240 |
| large-observatory-in-halo | Halo | 40 | 21×21 | 240 |

## 3. Pse problemi është i vështirë

Vështirësia nuk është fuqia llogaritëse, por struktura e problemit: shumica e zgjidhjeve marrin 0 pikë, ndaj një algoritëm "i verbër" nuk ka nga të orientohet.

- **Devijimet rriten shumë me kohën.** Te instanca DRO, një zhvendosje e vogël në x kthehet në një zhvendosje rreth 25 herë më të madhe në y pas një periudhe (koeficienti 24.8 në matricën e orbitës). Satelitët largohen nga rrjeta dhe nuk numrohen më.
- **Peizazh i sheshtë.** Kur provuam zgjidhje të rastësishme në të gjithë kufijtë, të gjitha morën 0. Kur nuk ka ndryshim në rezultat, algoritmi nuk di në cilin drejtim të lëvizë.
- **Rasti më i keq vendos.** Rezultati është minimumi i tri kohëve, pra një konfigurim i shkëlqyer në t = 0 nuk vlen nëse prishet në t = 2.
- **Funksion jo i vazhdueshëm.** Pozicionet rrumbullakohen në qeliza, ndaj gradientët (derivatet) nuk ekzistojnë. Metodat klasike si gradient descent nuk funksionojnë.
- **Hapësirë e madhe kërkimi.** Instancat e mëdha kanë 240 variabla reale.
- **Vlerësimi zyrtar është relativisht i ngadaltë.** Rreth 2.5 ms për një vlerësim (i matur nga ne në CPU), pra rreth 400 zgjidhje në sekondë.

Një test i parë: random search me 2000 prova në instancën e vogël dha rezultatin më të mirë 0.057 (sa më lartë, aq më mirë). Ky është numri bazë që algoritmet tona duhet ta kalojnë.

## 4. Ideja e zgjidhjes

Ideja kryesore: fizika llogaritet vetëm një herë, dhe pas kësaj problemi kthehet në një **problem kombinatorik vendosjeje në rrjetë**, i ngjashëm me Golomb ruler në 2D.

### 4.1 Fizika bëhet lineare

Kodi i ESA-s llogarit një herë të vetme tri matrica 6×6, të quajtura **State Transition Matrix (STM)**, një për çdo kohë matjeje. Pas kësaj, pozicioni i një sateliti në kohën k është thjesht një shumëzim matricë–vektor:

$$
p_k = P_k \, s, \qquad P_k = \mathrm{STM}_k[0{:}3,\,:] \in \mathbb{R}^{3 \times 6}, \qquad s = (dx, dy, dz, dvx, dvy, dvz)
$$

Kjo do të thotë që llogaritja e pozicioneve të të gjithë satelitëve kushton O(N) dhe nuk ka nevojë për simulim orbital gjatë optimizimit.

### 4.2 Nga numrat realë te qelizat

Rezultati varet vetëm nga **qelizat** ku bien satelitët, jo nga pozicionet e sakta. Prandaj e ndajmë problemin në dy pjesë:

1. **Pjesa kombinatorike:** zgjedhim për çdo satelit tri qeliza objektiv, një për çdo kohë (t = 0, 1, 2), që japin sa më shumë baseline unike.
2. **Pjesa e algjebrës lineare:** për çdo satelit gjejmë shpejtësinë (3 të panjohura) që e çon atë sa më afër qelizave objektiv në t = 1 dhe t = 2 (6 ekuacione). Kjo zgjidhet me **least squares** në kohë konstante O(1) për satelit.

Në t = 0 pozicioni është vetë (dx, dy, dz), pra qeliza e parë zgjidhet drejtpërdrejt. Jo çdo kombinim qelizash është i arritshëm; algoritmi duhet të kërkojë vetëm ato që least squares i arrin brenda qelizës.

### 4.3 Analiza e orbitës (eigenvektorët)

Matrica pas një periudhe (monodromy matrix) tregon si sillen devijimet pas çdo orbite. Me analizën e eigenvalue-ve dhe eigenvektorëve të saj gjejmë drejtimet ku devijimi mbetet pothuajse i njëjtë pas çdo periudhe, dhe drejtimet ku rritet shpejt. Kërkimi përqendrohet te drejtimet "të qëndrueshme", gjë që e zvogëlon shumë hapësirën e kërkimit. DRO dhe Halo duhet të analizohen veçmas, sepse sjellja e tyre mund të jetë e ndryshme.

### 4.4 Lidhja me problemet klasike

- **Golomb ruler:** grup pikash në një vijë ku të gjitha distancat janë të ndryshme. Zgjidhet klasikisht me backtracking dhe branch & bound.
- **Golomb rectangle / Costas array:** versionet 2D, ku zhvendosjet në plan duhet të jenë unike. Këto janë të lidhura drejtpërdrejt me fill factor-in.
- **Kufiri i sipërm:** N satelitë në një plan krijojnë të shumtën N(N−1) baseline jo-zero (plus baseline-n zero). Kjo na jep një kufi teorik për të matur sa larg optimumit jemi.

## 5. Strukturat e të dhënave dhe vlerësimi i shpejtë

Algoritmet e kërkimit lokal bëjnë qindra mijëra lëvizje të vogla, prandaj shpejtësia e vlerësimit përcakton sa mirë mund të optimizojmë. Synimi: kalimi nga rillogaritja e plotë te një përditësim **O(N)** për çdo lëvizje.

### 5.1 Vlerësimi zyrtar (pika e nisjes)

Për çdo kohë dhe çdo plan, kodi i ESA-s ndërton një rrjetë G×G dhe llogarit autokorrelacionin me FFT. Kompleksiteti për një vlerësim është afërsisht O(G³ + G² log G) për secilën nga 9 kombinimet kohë–plan, dhe rinis nga zero edhe kur lëviz vetëm një satelit. Do ta mbajmë si **vlerësues reference** për të verifikuar që vlerësuesi ynë jep të njëjtin rezultat.

### 5.2 Hash map i baseline-ve (vlerësimi inkremental)

Për secilin nga 9 kombinimet (3 kohë × 3 plane) mbajmë:

- **Numruesin e qelizave**: sa satelitë janë në secilën qelizë të planit. Dy satelitë në të njëjtën qelizë llogariten si një, si te ESA.
- **Numruesin e baseline-ve** (hash map `dict` / `Counter`): për çdo zhvendosje (Δu, Δv), sa çifte qelizash e krijojnë atë.
- **Numrin e baseline-ve unike**: sa çelësa kanë numër > 0. Fill factor-i del direkt nga ky numër.

Kur një satelit lëviz nga qeliza a te qeliza b:

1. Hiqen baseline-t e a me të gjitha qelizat e tjera: N−1 zbritje në hash map.
2. Shtohen baseline-t e b me të gjitha qelizat e tjera: N−1 shtime.
3. Sa herë një numër kalon 0 → 1 ose 1 → 0, përditësohet numri i baseline-ve unike.

Kosto: **O(N)** për çdo plan, me operacione O(1) mesatarisht në hash map. Në vend të hash map mund të përdoret edhe një **array 2D me madhësi (2G−1)×(2G−1)**, sepse zhvendosjet janë të kufizuara; kjo është edhe më e shpejtë. Do të krahasojmë të dyja.

### 5.3 Krahasimi i kompleksitetit

| Operacioni | Vlerësimi zyrtar | Vlerësimi ynë inkremental |
| --- | --- | --- |
| Vlerësim i plotë nga zero | O(N + G³ + G² log G) për kombinim | O(N²) për kombinim |
| Lëvizja e një sateliti | njësoj si vlerësimi i plotë | O(N) për kombinim |
| Memoria | O(G³) për rrjetën 3D | O(G²) për numruesit |

Shpejtësimi i pritur do të matet në eksperimente (numër vlerësimesh në sekondë), jo vetëm do të llogaritet teorikisht.

### 5.4 Struktura të tjera

- **Priority queue (heap):** te algoritmi greedy, për të marrë shpejt qelizën që shton më shumë baseline të reja.
- **Bitset / array boolean:** te backtracking, për të kontrolluar në O(1) nëse një distancë është përdorur.
- **Tabu list (deque + set):** te tabu search, për të mbajtur lëvizjet e fundit të ndaluara.
- **Numpy arrays:** për matricat P_k dhe llogaritjet e vektorizuara.

## 6. Algoritmet që do përdorim

Do të implementojmë algoritmet nga më i thjeshti te më i fuqishmi. Secili ka rol të qartë: bazë krahasimi, zgjidhje e saktë për rastin e vogël, ose algoritëm kryesor për rastet e mëdha. Më poshtë: I = numri i iteracioneve, E = kostoja e një vlerësimi, C = numri i qelizave kandidate.

| # | Algoritmi | Paradigma | Roli | Kompleksiteti (afërsisht) |
| --- | --- | --- | --- | --- |
| A0 | Random search | Kërkim i rastësishëm | Bazë krahasimi | O(I · E) |
| A1 | Greedy constructive | Greedy | Zgjidhje fillestare e mirë | O(N · C · N) |
| A2 | Backtracking + Branch & Bound | Kërkim i plotë me prerje | Optimumi i saktë për instancën e vogël | Eksponencial në rastin më të keq; prerjet e zvogëlojnë shumë |
| A3 | Hill climbing (local search) | Kërkim lokal | Hapi i parë i përmirësimit | O(I · N) me vlerësimin inkremental |
| A4 | Simulated Annealing | Metaheuristikë | **Algoritmi kryesor** për N = 40 | O(I · N) |
| A5 | Tabu Search | Metaheuristikë me kujtesë | Krahasim me A4 | O(I · K · N), K = fqinjë të provuar |
| A6 | Hibrid: qeliza + least squares + eigenvektorë | Dekompozim i problemit | Synimi për rezultatin më të mirë | O(I · N) + O(1) për satelit për least squares |
| A7 | CMA-ES / Differential Evolution (pygmo) | Algoritëm evolutiv i gatshëm | Krahasim me një metodë "black-box" | O(gjenerata · popullsia · E) |

> Shënim: lista përfundimtare e algoritmeve është ende për t'u vendosur. Propozimi i shkurtuar është: A0, A1, A2, A4 + A6, dhe opsionalisht A7 (A3 trajtohet si rast i veçantë i A4, A5 hiqet).

### 6.1 A0 – Random search

Provon zgjidhje të rastësishme dhe mban më të mirën. Nuk është i zgjuar, por na tregon nivelin minimal që çdo algoritëm tjetër duhet ta kalojë.

### 6.2 A1 – Greedy

Vendos satelitët një nga një. Në çdo hap zgjedh qelizën që shton më shumë baseline të reja dhe që mbetet brenda rrjetës në të tri kohët. Është i shpejtë dhe jep një pikë nisjeje të mirë për A3–A5, por nuk garanton optimumin.

### 6.3 A2 – Backtracking dhe Branch & Bound

Provon sistematikisht të gjitha vendosjet e mundshme, por ndërpret një degë sapo dy baseline përsëriten (si te Golomb ruler), ose kur kufiri i sipërm tregon që dega nuk mund ta kalojë zgjidhjen më të mirë të gjetur deri atëherë. Për instancën e vogël (5 satelitë, rrjetë 11×11) mund të japë **optimumin e vërtetuar**. Kjo na lejon të masim sa afër optimumit arrijnë metaheuristikat.

### 6.4 A3 – Hill climbing

Nis nga një zgjidhje dhe lëviz një satelit në një qelizë fqinje. Pranon lëvizjen vetëm nëse rezultati përmirësohet. Është i thjeshtë, por ngec në optimume lokale.

### 6.5 A4 – Simulated Annealing

Si hill climbing, por ndonjëherë pranon edhe lëvizje më të këqija, me probabilitet exp(−Δ / T). "Temperatura" T ulet gradualisht, ndaj në fillim algoritmi eksploron dhe në fund stabilizohet. Me vlerësimin O(N) mund të bëjë miliona lëvizje në pak minuta. Parametrat që do të testojmë: temperatura fillestare, shpejtësia e ftohjes dhe lloji i lëvizjes.

### 6.6 A5 – Tabu Search

Në çdo hap provon disa lëvizje dhe zgjedh më të mirën, edhe nëse është më e keqe se zgjidhja aktuale. Lëvizjet e fundit ruhen në një "tabu list" dhe ndalohen përkohësisht, që algoritmi të mos kthehet mbrapsht në cikle.

### 6.7 A6 – Algoritmi hibrid (kontributi ynë kryesor)

Kombinon idetë e seksionit 4:

1. Analiza e eigenvektorëve gjen drejtimet ku satelitët qëndrojnë afër pozicionit të tyre pas çdo periudhe.
2. Simulated annealing kërkon në hapësirën e qelizave (diskrete), jo në 240 numra realë.
3. Për çdo qelizë të propozuar, least squares llogarit shpejtësinë që e mban satelitin aty, në O(1).

Pritshmëria: rezultate shumë më të mira se A4 në hapësirën e numrave realë, sepse kërkimi bëhet vetëm në zgjidhje që mbeten brenda rrjetës.

### 6.8 A7 – CMA-ES / Differential Evolution

Algoritme evolutive të gatshme nga libraria pygmo, që e trajtojnë problemin si "kuti të zezë". I përdorim vetëm për krahasim: a ia kalojnë algoritmet tona, të dizajnuara posaçërisht për këtë problem, një metode të përgjithshme?

## 7. Tools dhe teknologjitë

Gjithçka bëhet në **Python 3.11+** dhe ekzekutohet në CPU; GPU nuk nevojitet, sepse një vlerësim është disa operacione të vogla me matrica.

| Tool | Për çfarë e përdorim |
| --- | --- |
| Python 3.11+ | Gjuha e projektit |
| NumPy | Matricat P_k, llogaritjet me vektorë, least squares (`numpy.linalg.lstsq`), eigenvektorët (`numpy.linalg.eig`) |
| SciPy | Autokorrelacioni në vlerësuesin zyrtar |
| heyoka | Integruesi i orbitave që llogarit STM-të (përdoret nga kodi i ESA-s, vetëm një herë) |
| pygmo | Interfejsi i problemit dhe algoritmet e gatshme CMA-ES / DE për krahasim |
| Numba (opsionale) | Përshpejtim i cikleve të vlerësimit inkremental, nëse Python i pastër është i ngadaltë |
| Matplotlib | Grafikë për raportin: konvergjenca, krahasimi i algoritmeve, vendosja e satelitëve |
| pytest | Teste automatike: vlerësuesi ynë duhet të japë të njëjtin rezultat si ai zyrtar |
| Jupyter Notebook | Eksplorim dhe vizualizim i rezultateve |
| Git + GitHub | Versionimi i kodit dhe bashkëpunimi, me PR të aprovuara |
| Kaggle Notebooks (opsionale) | Ekzekutime të gjata të eksperimenteve në CPU falas |

Vërejtje teknike: kodi zyrtar i ESA-s është shkruar për një version më të vjetër të heyoka. Me heyoka 7 duhet ndryshuar një rresht (`sol[4]` → `sol[-1]`) që të funksionojë. E kemi testuar dhe ndryshimi do të dokumentohet në README.

## 8. Arkitektura e rekomanduar

Kodi ndahet në shtresa të pavarura: kodi i ESA-s mbetet i pandryshuar dhe përdoret vetëm për STM-të dhe verifikimin, ndërsa të gjitha algoritmet punojnë me bërthamën tonë të shpejtë.

```
 ┌──────────────────────┐   STM   ┌──────────────── src/core (bërthama jonë) ────────────────┐
 │ ESA evaluator        │ ──────▶ │ dynamics.py      encoding.py       evaluator.py           │
 │ problems/golomb_*.py │         │ matricat P_k     x ↔ qelizat       hash map O(N)          │
 │ fitness zyrtar + STM │         │ eigenvektorët    least squares     fill factor            │
 └──────────────────────┘         └───────────────────────────────────────────────────────────┘
 ┌──────────────────────┐                                    │
 │ tests/ (pytest)      │ ── krahason me ESA-n ──▶ core       │ vlerësimi O(N)
 └──────────────────────┘                                    ▼
 ┌──────────────────────────────── src/algorithms ───────────────────────────────────────────┐
 │ A0 Random │ A1 Greedy │ A2 B&B │ A3 Hill │ A4 SA │ A5 Tabu │ A6 Hibrid │ A7 CMA-ES        │
 └───────────────────────────────────────────────────────────────────────────────────────────┘
        │ ekzekutohen
        ▼
 experiments/run.py ──▶ results/ (JSON, CSV) ──▶ analysis/ (grafikë) ──▶ Raporti
```

Shigjetat tregojnë kush përdor kë: STM-të kalojnë nga ESA te bërthama, algoritmet thërrasin vlerësuesin O(N), dhe eksperimentet ruajnë rezultatet që kthehen në grafikë për raportin.

### 8.1 Struktura e dosjeve

```
DAA-Projekt/
├── problems/            # kodi zyrtar i ESA-s (MPL-2.0), pa ndryshime përveç fix-it të heyoka
├── src/
│   ├── core/
│   │   ├── instances.py   # ngarkimi i 3 instancave sipas emrit
│   │   ├── dynamics.py    # matricat P_k, analiza e eigenvektorëve
│   │   ├── encoding.py    # x ↔ qelizat, least squares për shpejtësitë
│   │   └── evaluator.py   # vlerësimi inkremental me hash map
│   ├── algorithms/
│   │   ├── random_search.py
│   │   ├── greedy.py
│   │   ├── branch_and_bound.py
│   │   ├── hill_climbing.py
│   │   ├── simulated_annealing.py
│   │   ├── tabu_search.py
│   │   ├── hybrid.py
│   │   └── evolutionary.py  # CMA-ES / DE nga pygmo
│   └── experiments/
│       └── run.py           # ekzekuton algoritmet dhe ruan rezultatet
├── analysis/            # notebooks dhe skripte për grafikë
├── results/             # zgjidhjet më të mira (JSON) dhe matjet (CSV)
├── tests/               # pytest
├── docs/                # plani, raporti dhe prezantimi
├── .github/             # shabllonet e PR-ve dhe issue-ve
├── CONTRIBUTING.md
├── environment.yml
├── requirements.txt
└── README.md
```

### 8.2 Parimet e dizajnit

- **Një interfejs i përbashkët për algoritmet:** secili merr instancën, buxhetin (kohë ose numër vlerësimesh) dhe seed-in, dhe kthen zgjidhjen + historinë e rezultateve. Kështu krahasimi është i drejtë.
- **Verifikim i detyrueshëm:** çdo zgjidhje finale rivlerësohet me kodin zyrtar të ESA-s para se të raportohet.
- **Riprodhueshmëri:** çdo eksperiment ruan seed-in dhe parametrat, që rezultati të përsëritet saktësisht.

## 9. Plani i eksperimenteve dhe metrikat

Çdo algoritëm do të ekzekutohet në të tri instancat me të njëjtin buxhet dhe me të paktën 10 seed të ndryshme, që krahasimi të jetë i drejtë dhe statistikisht i besueshëm.

### 9.1 Çfarë masim

| Metrika | Përshkrimi |
| --- | --- |
| Rezultati (score) | −fitness sipas kodit zyrtar; sa më lartë, aq më mirë |
| Mesatarja dhe devijimi standard | Mbi 10 seed, për të parë sa i qëndrueshëm është algoritmi |
| Koha e ekzekutimit | Sekonda deri te rezultati final |
| Numri i vlerësimeve | Sa herë u thirr funksioni i vlerësimit |
| Vlerësime në sekondë | Matja e shpejtësimit nga vlerësimi inkremental (seksioni 5) |
| Distanca nga kufiri teorik | Sa larg jemi nga maksimumi i mundshëm (seksioni 9.2) |

### 9.2 Kufiri teorik i sipërm

Në një plan, N satelitë krijojnë të shumtën N(N−1) baseline jo-zero, plus baseline-n zero. Por numri nuk mund të kalojë madhësinë e rrjetës së autokorrelacionit (2G−1)². Prandaj:

$$
F_{plan} \le \frac{\min\left(N(N-1) + 1,\; (2G-1)^2\right)}{(2G-1)^2}, \qquad \text{score} \le 3 \cdot F_{plan}
$$

| Instanca | Kufiri për një plan | Kufiri i score-it |
| --- | --- | --- |
| tiny (N = 5, G = 11) | 21 / 441 ≈ 0.048 | ≈ 0.143 |
| large (N = 40, G = 21) | 1561 / 1681 ≈ 0.929 | ≈ 2.786 |

Kufiri nuk është domosdoshmërisht i arritshëm, por na tregon sa hapësirë përmirësimi ka. Për instancën e vogël, A2 (Branch & Bound) do të tregojë cili është optimumi i vërtetë.

### 9.3 Çfarë do të paraqesim

- Tabelë përmbledhëse: algoritmi × instanca → mesatarja, më i miri, koha.
- Grafikë konvergjence: rezultati më i mirë sipas numrit të vlerësimeve, për çdo algoritëm.
- Box plot: shpërndarja e rezultateve mbi 10 seed.
- Krahasimi i shpejtësisë: vlerësimi zyrtar kundrejt atij inkremental, për N të ndryshme.
- Vizualizimi i zgjidhjes më të mirë: satelitët në rrjetë në t = 0, 1, 2 (me funksionin `plot` të ESA-s).

## 10. Fazat e punës dhe rregullat e repository-t

Puna ndahet në 6 faza; çdo fazë mbyllet me një rishikim dhe aprovim para se të kalohet te tjetra.

1. **Analiza dhe setup** (ky dokument): formulimi i problemit, ideja, plani, struktura e repo-s. *Aprovohet para se të shkruhet kod.*
2. **Bërthama:** ngarkimi i instancave, matricat P_k, vlerësuesi inkremental dhe testet që e krahasojnë me vlerësuesin e ESA-s.
3. **Algoritmet bazë:** A0 Random search, A1 Greedy, A2 Branch & Bound (instanca e vogël).
4. **Algoritmet kryesore:** Simulated Annealing, algoritmi hibrid, dhe krahasimi me CMA-ES / DE.
5. **Eksperimentet:** ekzekutimi me 10 seed, matjet, tabelat dhe grafikët.
6. **Raporti dhe prezantimi:** përshkrimi i çdo algoritmi, analiza e kompleksitetit, rezultatet dhe përfundimet.

### 10.1 Rregullat për branch, commit dhe pull request

- Asnjë commit ose pull request nuk bëhet pa aprovim paraprak nga Rizonë Hyseni.
- **Branch-et:** `tipi/pershkrim-i-shkurter`, p.sh. `feature/simulated-annealing`, `fix/evaluator-cell-rounding`, `docs/complexity-analysis`, `chore/project-setup`. Tipet: `feature`, `fix`, `docs`, `chore`, `refactor`, `test`, `style`, `perf`, `experiment`.
- **Commit-et** (Conventional Commits): `tipi: përshkrim i shkurtër`, p.sh. `feat: add simulated annealing algorithm`. Rregullat e plota janë te [CONTRIBUTING.md](../CONTRIBUTING.md).
- Çdo PR mbulon një fazë ose një algoritëm, me testet përkatëse, dhe ndjek template-in e PR-ve.
- Kodi i ESA-s në `problems/` nuk ndryshohet, përveç fix-it të dokumentuar për heyoka.

## 11. Faza 1: analiza dhe vendimet

Kjo pjesë mbyll Fazën 1. Detyrat janë pa kod.

### 11.1 Për të lexuar dhe kuptuar

- [ ] Seksionet 2 (problemi) dhe 4 (ideja e zgjidhjes) të këtij dokumenti.
- [ ] Repo-ja zyrtare [esa/SpOC3](https://github.com/esa/SpOC3), dosja "Challenge 2 Interferometric Mission": `README.md` dhe `Tutorial.ipynb`.
- [ ] Bazat e **Golomb ruler** (fillimisht mjafton artikulli në Wikipedia).
- [ ] Raporti i ESA-s për garën (ACM, doi 10.1145/3638530.3664048), përmes bibliotekës së universitetit.

### 11.2 Për të vendosur

- [ ] **Lista përfundimtare e algoritmeve:** e plota (A0–A7) apo e shkurtuara (A0, A1, A2, A4 + A6, opsionalisht A7).
- [x] **Gjuha e dokumentacionit:** shqip; mesazhet e commit-eve dhe kodi në anglisht.
- [x] **Template-i i PR-ve:** Çfarë dhe pse, Ndryshimet, Si është testuar, Issue e lidhur (shih `.github/pull_request_template.md`).

### 11.3 Për t'i pyetur profesorit

- [ ] Çfarë dorëzohet saktësisht: kodi, raporti, prezantimi? Ka format të caktuar për raportin?
- [ ] A lejohet përdorimi i librarive të gatshme (pygmo, numpy)?
- [ ] Afati i dorëzimit dhe a ka dorëzime të ndërmjetme.
- [ ] Puna bëhet individualisht apo në grup?

### 11.4 Mjedisi i punës

- [ ] Llogaria në Kaggle e krijuar dhe e verifikuar (për eksperimente të gjata më vonë).
- [ ] Në kompjuter: Python 3.11+, Git, VS Code, dhe `pip install -r requirements.txt` funksionon.

### 11.5 Kriteret e përfundimit të Fazës 1

- [ ] PR-ja e setup-it është bërë merge në `main`.
- [ ] Në GitHub janë krijuar branch protection, labels, milestones dhe issues.
- [ ] Lista e algoritmeve është vendosur.
- [ ] Janë marrë përgjigjet nga profesori.

## 12. Burimet

- [SpOC 3 – Interferometric Mission (optimize.esa.int)](https://optimize.esa.int/challenge/spoc-3-interferometric-mission/About): faqja zyrtare e sfidës.
- [esa/SpOC3 (GitHub)](https://github.com/esa/SpOC3): kodi zyrtar i vlerësimit dhe tutoriali, burimi kryesor për përshkrimin e problemit në këtë dokument.
- [Competition results – esa/SpOC3 Discussion #15](https://github.com/esa/SpOC3/discussions/15): renditja finale (Team HRI i pari, fcmaes i dyti, Spacekangaroos i treti). Nuk përmban zgjidhje ose kod për këtë sfidë.
- [Raporti i garës SpOC 3 (ACM, doi 10.1145/3638530.3664048)](https://dl.acm.org/doi/pdf/10.1145/3638530.3664048): mund të përshkruajë metodat e ekipeve; duhet hapur përmes bibliotekës së universitetit.
- Memarsadeghi, Joseph, Kaufmann, Lee, "Golomb Patterns, Astrophysics, and Citizen Science Games", IEEE Access 10 (2022): artikulli që përdor ESA për fill factor-in ([link](https://ieeexplore.ieee.org/stamp/stamp.jsp?arnumber=9815260)).

Nuk gjetëm asnjë zgjidhje publike të gatshme për këtë sfidë; algoritmet do të jenë dizajn i yni.
