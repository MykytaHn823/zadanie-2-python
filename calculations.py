"""Výpočtový modul pre Zadanie 2 – Python (vzorce z aplikácie Mendix)."""

from __future__ import annotations

import math
import random
import statistics


def parse_float(text: str) -> float:
    """Prevedie textový vstup na reálne číslo (podporuje čiarku aj bodku)."""
    if not isinstance(text, str):
        raise ValueError("Vstup musí byť textový reťazec.")
    cleaned = text.strip().replace(",", ".")
    if not cleaned:
        raise ValueError("Zadajte číselnú hodnotu.")
    try:
        value = float(cleaned)
    except ValueError as exc:
        raise ValueError(f"Neplatná číselná hodnota: '{text.strip()}'.") from exc
    if math.isnan(value) or math.isinf(value):
        raise ValueError("Hodnota musí byť konečné reálne číslo.")
    return value


def generate_random_values(
    count: int,
    low: float,
    high: float,
    decimals: int = 2,
    seed: int | None = None,
) -> list[float]:
    """Vygeneruje pole náhodných čísel s minimálnym počtom 50 prvkov."""
    if not isinstance(count, int) or isinstance(count, bool):
        raise ValueError("Počet hodnôt musí byť celé číslo.")
    if count < 50:
        raise ValueError("Počet náhodných hodnôt musí byť minimálne 50.")
    if math.isnan(low) or math.isnan(high) or math.isinf(low) or math.isinf(high):
        raise ValueError("Hranice intervalu musia byť konečné čísla.")
    if low >= high:
        raise ValueError("Dolná hranica intervalu musí byť menšia ako horná hranica.")

    rng = random.Random(seed)
    return [round(rng.uniform(low, high), decimals) for _ in range(count)]


def sort_values(values: list[float], descending: bool = False) -> list[float]:
    """Vráti nové zoradené pole hodnôt (vzostupne alebo zostupne)."""
    return sorted(values, reverse=descending)


def compute_statistics(values: list[float]) -> dict[str, float]:
    """Vypočíta základné štatistické ukazovatele poľa hodnôt."""
    if not values:
        raise ValueError("Pole hodnôt nesmie byť prázdne.")
    return {
        "count": float(len(values)),
        "min": min(values),
        "max": max(values),
        "mean": statistics.mean(values),
        "median": statistics.median(values),
        "std": statistics.pstdev(values),
    }


def calc_cutting_speed(diameter_mm: float, rpm: float) -> float:
    """Vypočíta reznú rýchlosť vc = (π · D · n) / 1000 [m/min]."""
    if math.isnan(diameter_mm) or math.isinf(diameter_mm) or diameter_mm <= 0:
        raise ValueError("Priemer nástroja D musí byť kladné číslo väčšie ako 0.")
    if math.isnan(rpm) or math.isinf(rpm) or rpm < 0:
        raise ValueError("Otáčky n musia byť nezáporné číslo (>= 0).")
    return (math.pi * diameter_mm * rpm) / 1000.0


def calc_cutting_speed_array(diameter_mm: float, rpm_values: list[float]) -> list[float]:
    """Vypočíta reznú rýchlosť vc pre celé pole otáčok n."""
    if math.isnan(diameter_mm) or math.isinf(diameter_mm) or diameter_mm <= 0:
        raise ValueError("Priemer nástroja D musí byť kladné číslo väčšie ako 0.")
    return [calc_cutting_speed(diameter_mm, rpm) for rpm in rpm_values]


def calc_mechanical_stress(force_n: float, area_mm2: float) -> float:
    """Vypočíta normálové mechanické napätie σ = F / S [MPa]."""
    if math.isnan(force_n) or math.isinf(force_n):
        raise ValueError("Sila F musí byť konečné reálne číslo.")
    if math.isnan(area_mm2) or math.isinf(area_mm2) or area_mm2 <= 0:
        raise ValueError("Plocha prierezu S musí byť kladné číslo väčšie ako 0.")
    return force_n / area_mm2


def calc_mechanical_stress_array(
    force_values: list[float], area_mm2: float
) -> list[float]:
    """Vypočíta mechanické napätie σ pre celé pole síl F."""
    if math.isnan(area_mm2) or math.isinf(area_mm2) or area_mm2 <= 0:
        raise ValueError("Plocha prierezu S musí byť kladné číslo väčšie ako 0.")
    return [calc_mechanical_stress(force, area_mm2) for force in force_values]
