# Si të kontribuosh

## Rrjedha e punës

1. Çdo punë fillon nga një issue në GitHub.
2. Krijo një degë nga `main` i përditësuar:
   ```bash
   git switch main
   git pull
   git switch -c feature/emri-i-detyres
   ```
3. Bëj commit-e të vogla. Secili commit duhet të përmbajë një ndryshim logjik.
4. Bëj push dhe hap një Pull Request drejt `main`, duke plotësuar shabllonin.
5. Merge bëhet vetëm kur testet kalojnë. Pas merge-it, dega fshihet.

Në `main` nuk bëhet asnjë push direkt.

## Emërtimi i degëve

`<lloji>/<pershkrim-i-shkurter>`, me shkronja të vogla dhe viza ndarëse.

| Lloji | Për çfarë | Shembull |
|---|---|---|
| `feature/` | funksionalitet i ri | `feature/simulated-annealing` |
| `fix/` | rregullim gabimesh | `fix/evaluator-overlap` |
| `chore/` | konfigurime, varësi, strukturë | `chore/project-setup` |
| `docs/` | dokumentim | `docs/raporti-final` |
| `style/` | vetëm formatim, pa ndryshim logjike | `style/black-formatting` |
| `refactor/` | ristrukturim pa ndryshim sjelljeje | `refactor/matrix-utils` |
| `test/` | teste | `test/greedy-cases` |
| `perf/` | përmirësim shpejtësie ose memorieje | `perf/vectorize-fitness` |
| `experiment/` | eksperimente dhe matje | `experiment/sa-cooling-rates` |

## Mesazhet e commit-eve

Formati [Conventional Commits](https://www.conventionalcommits.org/): `<tipi>: <përshkrim i shkurtër>`

- Tipet: `feat`, `fix`, `docs`, `style`, `refactor`, `test`, `perf`, `chore`
- Përshkrimi shkruhet në anglisht, në formë urdhërore, deri në 72 karaktere dhe pa pikë në fund.
- Tipi i commit-it përputhet me degën: `feat:` në `feature/...`, `fix:` në `fix/...`.

Shembuj:
```
feat: add greedy placement algorithm
fix: count duplicate grid cells once
test: add evaluator tests for tiny instance
```

## Pull Request

- Titulli ndjek formatin e commit-eve.
- Përshkrimi plotësohet sipas shabllonit: çfarë dhe pse, ndryshimet, si është testuar.
- Issue lidhet me `Closes #<numri>`, që të mbyllet automatikisht pas merge-it.

## Testet

Para çdo PR-je:
```bash
pytest
```
