# Kodi zyrtar i ESA-s

Skedarët `golomb_simple.py`, `golomb_medium.py` dhe `golomb_hard.py` janë marrë nga
[esa/SpOC3](https://github.com/esa/SpOC3), dosja "Challenge 2 Interferometric Mission/problems".

- **Licenca:** Mozilla Public License 2.0, siç deklarohet në krye të çdo skedari
  (https://mozilla.org/MPL/2.0/). © 2024 European Space Agency.
- **Ndryshimi i vetëm:** në `stm_factory`, `sol[4]` u zëvendësua me `sol[-1]`, që kodi të punojë
  me heyoka 7. Ndryshimi është shënuar në rreshtin e parë të çdo skedari.

Ky kod përdoret si vlerësues reference: ai jep rezultatin zyrtar të një zgjidhjeje.
Algoritmet e projektit ndodhen te `src/`.
