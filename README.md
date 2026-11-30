# Zadanie 2 – Python | Inžinierske výpočty (Mendix)

Desktopová aplikácia v jazyku Python (`Tkinter` + `Matplotlib`), ktorá implementuje oba inžinierske vzorce z aplikácie Mendix a spĺňa všetky požiadavky zadania **Zadanie 2 – Python**.

- **GitHub repozitár**: https://github.com/MykytaHn823/zadanie-2-python
- **Priame stiahnutie `.exe` (bez Pythonu)**: https://github.com/MykytaHn823/zadanie-2-python/raw/main/dist/Zadanie2_Python.exe

## Implementované vzorce z Mendixu

1. **Rezná rýchlosť ($v_c$)**
   - Vzorec: `vc = (π · D · n) / 1000 [m/min]`
   - Popis: Výpočet obvodovej reznej rýchlosti nástroja pri trieskovom obrábaní kovov (sústruženie, frézovanie, vŕtanie).
   - Generované pole: náhodné otáčky vretena `n` `[ot/min]` v rozsahu `200 – 3000` pri voliteľnom priemere nástroja `D` `[mm]` (predvolene `50 mm`).

2. **Mechanické napätie ($\sigma$)**
   - Vzorec: `σ = F / S [MPa]`
   - Popis: Inžiniersky výpočet normálového mechanického napätia v ťahu/tlaku pre pevnostnú kontrolu a dimenzovanie materiálu (`1 N/mm² = 1 MPa`).
   - Generované pole: náhodná sila `F` `[N]` v rozsahu `500 – 25000` pri voliteľnej ploche prierezu `S` `[mm²]` (predvolene `100 mm²`).

## Splnenie požiadaviek zadania

1. **Pole vstupných hodnôt** – Generuje sa pole s minimálne 50 náhodnými hodnotami (predvolene `50`, používateľ môže zadať ľubovoľný počet `>= 50`).
2. **Práca s poľom hodnôt** – Aplikácia vykonáva viac ako 2 operácie:
   - zoradenie od najmenšej po najväčšiu (`Zoradiť ↑`),
   - zoradenie od najväčšej po najmenšiu (`Zoradiť ↓`),
   - výpočet štatistík (`Počet`, `Minimum`, `Maximum`, `Priemer`, `Medián`) pre pôvodné aj vypočítané hodnoty.
3. **Výpočet** – Nad celým poľom vstupných hodnôt sa vypočíta vybraný vzorec z Mendixu (`vc` alebo `σ`), pričom je možné zmeniť parameter (`D` alebo `S`) a pole prepočítať.
4. **Graf a GUI** – V jednom porovnávacom grafe (`Graf porovnania`) sa súčasne zobrazujú pôvodné aj vypočítané hodnoty (s možnosťou prepínania medzi dvoma osami Y a spoločnou osou Y). Grafické rozhranie v `Tkinter` obsahuje tlačidlá, vstupné polia, popisy, tabuľku hodnôt aj samostatnú sekciu na výpočet vzorca pre ľubovoľné zadané číslo.
5. **Kompilácia** – Aplikácia sa kompiluje pomocou `PyInstaller` do samostatného spustiteľného súboru `dist/Zadanie2_Python.exe`, ktorý funguje aj na počítači bez nainštalovaného Pythonu.
6. **Odovzdanie a obhajoba** – Projekt je nahraný na GitHub (https://github.com/MykytaHn823/zadanie-2-python) a odkaz na repozitár je uložený v súbore `hnatovskyi_mykyta.txt`.

## Štruktúra projektu

- `app.py` – hlavné grafické rozhranie (`Tkinter` + `Matplotlib`)
- `calculations.py` – výpočtový modul (vzorce z Mendixu, generovanie poľa, triedenie, štatistika)
- `test_app.py` – jednotkové a integračné GUI testy (`unittest`)
- `requirements.txt` – zoznam závislostí (`numpy`, `matplotlib`, `pyinstaller`)
- `build_exe.py` – zostavovací skript pre PyInstaller (vrátane opravy `bpo-45711` pre Python 3.10.0)
- `build_exe.bat` – dávkový skript na zostavenie `.exe` súboru
- `hnatovskyi_mykyta.txt` – súbor pre odovzdanie odkazu na GitHub cez Moodle

## Spustenie zo zdrojového kódu

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

## Spustenie testov

```powershell
.\.venv\Scripts\python.exe -m unittest test_app.py -v
```

## Kompilácia `.exe` súboru

```powershell
.\build_exe.bat
```

Výsledný spustiteľný súbor sa vytvorí v `dist\Zadanie2_Python.exe`.
