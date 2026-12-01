# Real-data worlds (Part I, G9b, G11 wur)

Two public datasets are used by the real-data worlds. They are not redistributed here; place them in this folder
(or point `SUBSTRATE_DATA` at another folder) to re-run `architecture/g9b_real_aci.py` and `architecture/g9b_wur.py`.

| File | Source | Licence |
|---|---|---|
| `c4_aci.csv` | PhotoGEA example data: C4 A–Ci curves (2021 and 2022 seasons) | see the PhotoGEA package |
| `wur/Gas Exchange and CF Data - <species>.xlsx` | Wageningen University & Research LI-6800 gas-exchange and chlorophyll-fluorescence time series (Javadi Asayesh et al.), nine species | CC BY-NC 4.0 |

`ipod/wur_cache.json` holds the normalised series derived from the Wageningen data (CC BY-NC 4.0, attribution as
above), so the G11 `wur` job runs without the raw files.
