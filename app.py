"""Grafická desktopová aplikácia pre Zadanie 2 – Python (vzorce z Mendixu)."""

from __future__ import annotations

import sys
import tkinter as tk
from dataclasses import dataclass
from tkinter import messagebox, ttk

import matplotlib

matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from calculations import (
    calc_cutting_speed,
    calc_cutting_speed_array,
    calc_mechanical_stress,
    calc_mechanical_stress_array,
    compute_statistics,
    generate_random_values,
    parse_float,
    sort_values,
)

# Farby inšpirované dizajnom Mendix aplikácie
BG_APP = "#F4F6FA"
BG_CARD = "#FFFFFF"
BG_SUBTLE = "#F1F5F9"
COLOR_PRIMARY = "#2563EB"
COLOR_PRIMARY_HOVER = "#1D4ED8"
COLOR_SECONDARY = "#E2E8F0"
COLOR_TEXT = "#0F172A"
COLOR_MUTED = "#475569"
COLOR_BORDER = "#CBD5E1"
COLOR_INPUT_LINE = "#2563EB"
COLOR_CALC_LINE = "#EA580C"
COLOR_SUCCESS_BG = "#EFF6FF"


@dataclass(frozen=True)
class FormulaConfig:
    """Konfigurácia jedného vzorca z aplikácie Mendix."""

    key: str
    title: str
    button_label: str
    formula_text: str
    description: str
    array_input_name: str
    array_input_unit: str
    array_low: float
    array_high: float
    param_label: str
    param_unit: str
    param_default: str
    output_name: str
    output_symbol: str
    output_unit: str
    single_a_label: str
    single_a_default: str
    single_b_label: str
    single_b_default: str


FORMULAS: dict[str, FormulaConfig] = {
    "vc": FormulaConfig(
        key="vc",
        title="1. Rezná rýchlosť (vc)",
        button_label="1. Rezná rýchlosť (vc)",
        formula_text="vc = (π · D · n) / 1000  [m/min]",
        description=(
            "Výpočet obvodovej reznej rýchlosti nástroja pri trieskovom "
            "obrábaní kovov (sústruženie, frézovanie, vŕtanie)."
        ),
        array_input_name="Otáčky n",
        array_input_unit="ot/min",
        array_low=200.0,
        array_high=3000.0,
        param_label="Priemer nástroja D [mm]:",
        param_unit="mm",
        param_default="50",
        output_name="Rezná rýchlosť vc",
        output_symbol="vc",
        output_unit="m/min",
        single_a_label="Priemer nástroja D [mm]:",
        single_a_default="50",
        single_b_label="Otáčky vretena n [ot/min]:",
        single_b_default="1000",
    ),
    "sigma": FormulaConfig(
        key="sigma",
        title="2. Mechanické napätie (σ)",
        button_label="2. Mechanické napätie (σ)",
        formula_text="σ = F / S  [MPa]",
        description=(
            "Inžiniersky výpočet normálového mechanického napätia v ťahu/tlaku "
            "pre pevnostnú kontrolu a dimenzovanie materiálu."
        ),
        array_input_name="Sila F",
        array_input_unit="N",
        array_low=500.0,
        array_high=25000.0,
        param_label="Plocha prierezu S [mm²]:",
        param_unit="mm²",
        param_default="100",
        output_name="Mechanické napätie σ",
        output_symbol="σ",
        output_unit="MPa",
        single_a_label="Zaťažujúca sila F [N]:",
        single_a_default="10000",
        single_b_label="Plocha prierezu S [mm²]:",
        single_b_default="100",
    ),
}


class EngineeringApp:
    """Hlavné grafické rozhranie aplikácie pre Zadanie 2 – Python."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Zadanie 2 – Python | Inžinierske výpočty (Mendix)")
        self.root.geometry("1300x820")
        self.root.minsize(1060, 700)
        self.root.configure(bg=BG_APP)

        self.active_mode: str = "vc"
        self.sort_state: str = "Nezoradené"
        self.input_values: list[float] = []
        self.calculated_values: list[float] = []

        self.count_var = tk.StringVar(value="50")
        self.param_var = tk.StringVar(value=FORMULAS["vc"].param_default)
        self.single_a_var = tk.StringVar(value=FORMULAS["vc"].single_a_default)
        self.single_b_var = tk.StringVar(value=FORMULAS["vc"].single_b_default)
        self.single_result_var = tk.StringVar(value="")
        self.dual_axis_var = tk.BooleanVar(value=True)

        self.stat_labels: dict[tuple[str, str], tk.Label] = {}
        self.mode_buttons: dict[str, tk.Button] = {}

        self._configure_styles()
        self._build_ui()
        self.switch_mode("vc")

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TNotebook", background=BG_APP, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            font=("Segoe UI", 10, "bold"),
            padding=(14, 7),
            background=COLOR_SECONDARY,
            foreground=COLOR_TEXT,
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", BG_CARD)],
            foreground=[("selected", COLOR_PRIMARY)],
        )
        style.configure(
            "Treeview",
            font=("Segoe UI", 9),
            rowheight=24,
            background=BG_CARD,
            fieldbackground=BG_CARD,
            foreground=COLOR_TEXT,
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 9, "bold"),
            background=BG_SUBTLE,
            foreground=COLOR_TEXT,
        )

    def _make_card(self, parent: tk.Widget, title: str) -> tk.Frame:
        card = tk.Frame(
            parent,
            bg=BG_CARD,
            highlightbackground=COLOR_BORDER,
            highlightthickness=1,
            padx=14,
            pady=10,
        )
        card.pack(fill=tk.X, pady=(0, 8))
        if title:
            tk.Label(
                card,
                text=title,
                bg=BG_CARD,
                fg=COLOR_TEXT,
                font=("Segoe UI", 10, "bold"),
                anchor="w",
            ).pack(fill=tk.X, pady=(0, 6))
        return card

    def _build_ui(self) -> None:
        # Horná lišta s názvom a prepínačom vzorcov
        header = tk.Frame(self.root, bg=BG_CARD, padx=18, pady=10)
        header.pack(fill=tk.X)
        tk.Frame(self.root, bg=COLOR_BORDER, height=1).pack(fill=tk.X)

        title_block = tk.Frame(header, bg=BG_CARD)
        title_block.pack(side=tk.LEFT)
        tk.Label(
            title_block,
            text="Zadanie 2 – Python | Inžinierske výpočty (vzorce z Mendixu)",
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Segoe UI", 13, "bold"),
        ).pack(anchor="w")
        tk.Label(
            title_block,
            text="Generovanie poľa (min. 50), operácie nad poľom, výpočet vzorca, porovnávací graf a individuálny výpočet",
            bg=BG_CARD,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w")

        switcher = tk.Frame(header, bg=BG_CARD)
        switcher.pack(side=tk.RIGHT)
        for key, cfg in FORMULAS.items():
            btn = tk.Button(
                switcher,
                text=cfg.button_label,
                command=lambda m=key: self.switch_mode(m),
                font=("Segoe UI", 9, "bold"),
                relief=tk.FLAT,
                cursor="hand2",
                padx=12,
                pady=6,
            )
            btn.pack(side=tk.LEFT, padx=(8, 0))
            self.mode_buttons[key] = btn

        # Hlavný obsah: ľavý ovládací panel + pravý panel s grafom a tabuľkou
        body = tk.Frame(self.root, bg=BG_APP, padx=14, pady=10)
        body.pack(fill=tk.BOTH, expand=True)

        left_container = tk.Frame(body, bg=BG_APP, width=445)
        left_container.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 12))
        left_container.pack_propagate(False)

        self._build_left_cards(left_container)

        right_panel = tk.Frame(body, bg=BG_APP)
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._build_right_tabs(right_panel)

    def _build_left_cards(self, parent: tk.Frame) -> None:
        # 1. Karta aktívneho vzorca
        formula_card = self._make_card(parent, "Aktívny vzorec z Mendixu")
        self.formula_title_lbl = tk.Label(
            formula_card,
            text="",
            bg=BG_SUBTLE,
            fg=COLOR_PRIMARY,
            font=("Consolas", 11, "bold"),
            anchor="w",
            padx=10,
            pady=6,
        )
        self.formula_title_lbl.pack(fill=tk.X, pady=(0, 5))
        self.formula_desc_lbl = tk.Label(
            formula_card,
            text="",
            bg=BG_CARD,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            justify=tk.LEFT,
            wraplength=405,
            anchor="w",
        )
        self.formula_desc_lbl.pack(fill=tk.X)

        # 2. Karta: Pole vstupných hodnôt a práca s poľom
        array_card = self._make_card(parent, "1–3. Pole vstupných hodnôt a práca s poľom")

        grid_inputs = tk.Frame(array_card, bg=BG_CARD)
        grid_inputs.pack(fill=tk.X, pady=(0, 8))
        grid_inputs.columnconfigure(1, weight=1)

        tk.Label(
            grid_inputs,
            text="Počet hodnôt (min. 50):",
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9),
            anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=2, padx=(0, 8))
        self.count_entry = tk.Entry(
            grid_inputs, textvariable=self.count_var, font=("Segoe UI", 9), width=16
        )
        self.count_entry.grid(row=0, column=1, sticky="ew", pady=2)

        self.param_name_lbl = tk.Label(
            grid_inputs,
            text="",
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.param_name_lbl.grid(row=1, column=0, sticky="w", pady=2, padx=(0, 8))
        self.param_entry = tk.Entry(
            grid_inputs, textvariable=self.param_var, font=("Segoe UI", 9), width=16
        )
        self.param_entry.grid(row=1, column=1, sticky="ew", pady=2)

        btn_grid = tk.Frame(array_card, bg=BG_CARD)
        btn_grid.pack(fill=tk.X)
        btn_grid.columnconfigure(0, weight=1)
        btn_grid.columnconfigure(1, weight=1)

        self.generate_btn = tk.Button(
            btn_grid,
            text="Vygenerovať pole",
            command=self.generate_array,
            bg=COLOR_PRIMARY,
            fg="#FFFFFF",
            activebackground=COLOR_PRIMARY_HOVER,
            activeforeground="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            cursor="hand2",
            pady=6,
        )
        self.generate_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4), pady=(0, 5))

        self.recalc_btn = tk.Button(
            btn_grid,
            text="Prepočítať pole",
            command=self.recalculate_array,
            bg=COLOR_SECONDARY,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            cursor="hand2",
            pady=6,
        )
        self.recalc_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0), pady=(0, 5))

        self.sort_asc_btn = tk.Button(
            btn_grid,
            text="Zoradiť ↑ (min → max)",
            command=lambda: self.sort_array(descending=False),
            bg=BG_SUBTLE,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            cursor="hand2",
            pady=5,
        )
        self.sort_asc_btn.grid(row=1, column=0, sticky="ew", padx=(0, 4))

        self.sort_desc_btn = tk.Button(
            btn_grid,
            text="Zoradiť ↓ (max → min)",
            command=lambda: self.sort_array(descending=True),
            bg=BG_SUBTLE,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9),
            relief=tk.FLAT,
            cursor="hand2",
            pady=5,
        )
        self.sort_desc_btn.grid(row=1, column=1, sticky="ew", padx=(4, 0))

        # 3. Karta: Štatistika poľa
        stats_card = self._make_card(parent, "Štatistika poľa (pôvodné vs. vypočítané)")
        stats_grid = tk.Frame(stats_card, bg=BG_CARD)
        stats_grid.pack(fill=tk.X)
        stats_grid.columnconfigure(0, weight=1)
        stats_grid.columnconfigure(1, weight=1)
        stats_grid.columnconfigure(2, weight=1)

        headers = ["Metrika", "Pôvodné", "Vypočítané"]
        for col_idx, header_text in enumerate(headers):
            tk.Label(
                stats_grid,
                text=header_text,
                bg=BG_SUBTLE,
                fg=COLOR_TEXT,
                font=("Segoe UI", 9, "bold"),
                anchor="w" if col_idx == 0 else "e",
                padx=6,
                pady=3,
            ).grid(row=0, column=col_idx, sticky="ew", pady=(0, 2))

        metrics = [
            ("count", "Počet"),
            ("min", "Minimum"),
            ("max", "Maximum"),
            ("mean", "Priemer"),
            ("median", "Medián"),
        ]
        for row_idx, (metric_key, metric_label) in enumerate(metrics, start=1):
            tk.Label(
                stats_grid,
                text=metric_label,
                bg=BG_CARD,
                fg=COLOR_MUTED,
                font=("Segoe UI", 9),
                anchor="w",
                padx=6,
                pady=2,
            ).grid(row=row_idx, column=0, sticky="ew")

            for col_idx, series_key in enumerate(("input", "calc"), start=1):
                lbl = tk.Label(
                    stats_grid,
                    text="-",
                    bg=BG_CARD,
                    fg=COLOR_TEXT,
                    font=("Consolas", 9),
                    anchor="e",
                    padx=6,
                    pady=2,
                )
                lbl.grid(row=row_idx, column=col_idx, sticky="ew")
                self.stat_labels[(series_key, metric_key)] = lbl

        # 4. Karta: Výpočet vzorca pre ľubovoľné číslo
        single_card = self._make_card(parent, "4. Výpočet vzorca pre ľubovoľné číslo")
        single_grid = tk.Frame(single_card, bg=BG_CARD)
        single_grid.pack(fill=tk.X, pady=(0, 8))
        single_grid.columnconfigure(1, weight=1)

        self.single_a_lbl = tk.Label(
            single_grid,
            text="",
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.single_a_lbl.grid(row=0, column=0, sticky="w", pady=2, padx=(0, 8))
        self.single_a_entry = tk.Entry(
            single_grid, textvariable=self.single_a_var, font=("Segoe UI", 9)
        )
        self.single_a_entry.grid(row=0, column=1, sticky="ew", pady=2)
        self.single_a_entry.bind("<Return>", lambda _e: self.calculate_single())

        self.single_b_lbl = tk.Label(
            single_grid,
            text="",
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Segoe UI", 9),
            anchor="w",
        )
        self.single_b_lbl.grid(row=1, column=0, sticky="w", pady=2, padx=(0, 8))
        self.single_b_entry = tk.Entry(
            single_grid, textvariable=self.single_b_var, font=("Segoe UI", 9)
        )
        self.single_b_entry.grid(row=1, column=1, sticky="ew", pady=2)
        self.single_b_entry.bind("<Return>", lambda _e: self.calculate_single())

        self.single_calc_btn = tk.Button(
            single_card,
            text="Vypočítať hodnotu",
            command=self.calculate_single,
            bg=COLOR_PRIMARY,
            fg="#FFFFFF",
            activebackground=COLOR_PRIMARY_HOVER,
            activeforeground="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
            relief=tk.FLAT,
            cursor="hand2",
            pady=6,
        )
        self.single_calc_btn.pack(fill=tk.X, pady=(0, 6))

        self.single_result_lbl = tk.Label(
            single_card,
            textvariable=self.single_result_var,
            bg=COLOR_SUCCESS_BG,
            fg=COLOR_TEXT,
            font=("Consolas", 9, "bold"),
            anchor="w",
            justify=tk.LEFT,
            wraplength=400,
            padx=10,
            pady=7,
        )
        self.single_result_lbl.pack(fill=tk.X)

    def _build_right_tabs(self, parent: tk.Frame) -> None:
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # Karta 1: Graf porovnania
        chart_tab = tk.Frame(self.notebook, bg=BG_CARD, padx=10, pady=8)
        self.notebook.add(chart_tab, text="Graf porovnania")

        chart_controls = tk.Frame(chart_tab, bg=BG_CARD)
        chart_controls.pack(fill=tk.X, pady=(0, 4))

        self.dual_axis_chk = tk.Checkbutton(
            chart_controls,
            text="Dve osi Y (vlastné mierky)",
            variable=self.dual_axis_var,
            command=self.update_chart,
            bg=BG_CARD,
            fg=COLOR_TEXT,
            activebackground=BG_CARD,
            font=("Segoe UI", 9),
            cursor="hand2",
        )
        self.dual_axis_chk.pack(side=tk.LEFT)

        self.chart_info_lbl = tk.Label(
            chart_controls,
            text="",
            bg=BG_CARD,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
        )
        self.chart_info_lbl.pack(side=tk.RIGHT)

        self.figure = Figure(figsize=(7.6, 5.2), dpi=100, facecolor=BG_CARD)
        self.canvas = FigureCanvasTkAgg(self.figure, master=chart_tab)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        toolbar_frame = tk.Frame(chart_tab, bg=BG_CARD)
        toolbar_frame.pack(fill=tk.X)
        self.toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
        self.toolbar.update()

        # Karta 2: Tabuľka hodnôt
        table_tab = tk.Frame(self.notebook, bg=BG_CARD, padx=10, pady=10)
        self.notebook.add(table_tab, text="Tabuľka hodnôt")

        table_frame = tk.Frame(table_tab, bg=BG_CARD)
        table_frame.pack(fill=tk.BOTH, expand=True)

        self.tree = ttk.Treeview(
            table_frame,
            columns=("index", "input", "calculated"),
            show="headings",
        )
        self.tree.heading("index", text="#")
        self.tree.heading("input", text="Pôvodná hodnota")
        self.tree.heading("calculated", text="Vypočítaná hodnota")
        self.tree.column("index", width=70, anchor="center", stretch=False)
        self.tree.column("input", width=260, anchor="e")
        self.tree.column("calculated", width=260, anchor="e")

        scrollbar = ttk.Scrollbar(
            table_frame, orient=tk.VERTICAL, command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    @property
    def current_config(self) -> FormulaConfig:
        return FORMULAS[self.active_mode]

    def switch_mode(self, mode: str) -> None:
        """Prepne aktívny vzorec z Mendixu a obnoví predvolené údaje."""
        if mode not in FORMULAS:
            raise ValueError(f"Neznámy režim vzorca: {mode}")
        self.active_mode = mode
        cfg = self.current_config

        for key, btn in self.mode_buttons.items():
            if key == mode:
                btn.configure(bg=COLOR_PRIMARY, fg="#FFFFFF")
            else:
                btn.configure(bg=COLOR_SECONDARY, fg=COLOR_TEXT)

        self.formula_title_lbl.configure(text=cfg.formula_text)
        self.formula_desc_lbl.configure(text=cfg.description)
        self.param_name_lbl.configure(text=cfg.param_label)
        self.param_var.set(cfg.param_default)

        self.single_a_lbl.configure(text=cfg.single_a_label)
        self.single_a_var.set(cfg.single_a_default)
        self.single_b_lbl.configure(text=cfg.single_b_label)
        self.single_b_var.set(cfg.single_b_default)

        self.tree.heading(
            "input", text=f"{cfg.array_input_name} [{cfg.array_input_unit}]"
        )
        self.tree.heading(
            "calculated", text=f"{cfg.output_name} [{cfg.output_unit}]"
        )

        self.generate_array()
        self.calculate_single()

    def _parse_count(self) -> int:
        raw = self.count_var.get().strip()
        if not raw:
            raise ValueError("Zadajte počet hodnôt (minimálne 50).")
        try:
            count = int(raw)
        except ValueError as exc:
            raise ValueError("Počet hodnôt musí byť celé číslo (min. 50).") from exc
        if count < 50:
            raise ValueError("Počet náhodných hodnôt musí byť minimálne 50.")
        return count

    def _compute_for_array(self, values: list[float], param_value: float) -> list[float]:
        if self.active_mode == "vc":
            return calc_cutting_speed_array(param_value, values)
        return calc_mechanical_stress_array(values, param_value)

    def generate_array(self) -> None:
        """Vygeneruje nové náhodné pole (min. 50 hodnôt) a vykoná výpočet."""
        cfg = self.current_config
        try:
            count = self._parse_count()
            param_val = parse_float(self.param_var.get())
            generated = generate_random_values(
                count=count, low=cfg.array_low, high=cfg.array_high, decimals=2
            )
            calculated = self._compute_for_array(generated, param_val)
        except ValueError as exc:
            messagebox.showerror("Chyba vstupu", str(exc), parent=self.root)
            return

        self.input_values = generated
        self.calculated_values = calculated
        self.sort_state = "Nezoradené"
        self._refresh_outputs()

    def recalculate_array(self) -> None:
        """Prepočíta aktuálne pole podľa zadaného parametra (D alebo S)."""
        if not self.input_values:
            self.generate_array()
            return
        try:
            param_val = parse_float(self.param_var.get())
            calculated = self._compute_for_array(self.input_values, param_val)
        except ValueError as exc:
            messagebox.showerror("Chyba parametra", str(exc), parent=self.root)
            return

        self.calculated_values = calculated
        self._refresh_outputs()

    def sort_array(self, descending: bool = False) -> None:
        """Zoradí vstupné pole (min→max alebo max→min) a prepočíta výstup."""
        if not self.input_values:
            self.generate_array()
            return
        try:
            param_val = parse_float(self.param_var.get())
            sorted_inputs = sort_values(self.input_values, descending=descending)
            calculated = self._compute_for_array(sorted_inputs, param_val)
        except ValueError as exc:
            messagebox.showerror("Chyba triedenia", str(exc), parent=self.root)
            return

        self.input_values = sorted_inputs
        self.calculated_values = calculated
        self.sort_state = (
            "Zoradené zostupne" if descending else "Zoradené vzostupne"
        )
        self._refresh_outputs()

    def calculate_single(self) -> None:
        """Vypočíta zvolený vzorec pre ľubovoľné používateľské čísla."""
        cfg = self.current_config
        try:
            val_a = parse_float(self.single_a_var.get())
            val_b = parse_float(self.single_b_var.get())
            if self.active_mode == "vc":
                result = calc_cutting_speed(diameter_mm=val_a, rpm=val_b)
                formatted = (
                    f"{cfg.output_symbol} = (π · {val_a:.4g} · {val_b:.4g}) / 1000 = "
                    f"{result:.2f} {cfg.output_unit}"
                )
            else:
                result = calc_mechanical_stress(force_n=val_a, area_mm2=val_b)
                formatted = (
                    f"{cfg.output_symbol} = {val_a:.4g} / {val_b:.4g} = "
                    f"{result:.2f} {cfg.output_unit}"
                )
        except ValueError as exc:
            messagebox.showerror("Chyba výpočtu", str(exc), parent=self.root)
            return

        self.single_result_var.set(formatted)

    def _refresh_outputs(self) -> None:
        self._update_statistics()
        self._update_table()
        self.update_chart()

    def _update_statistics(self) -> None:
        if not self.input_values or not self.calculated_values:
            return
        in_stats = compute_statistics(self.input_values)
        calc_stats = compute_statistics(self.calculated_values)

        for series_key, stats in (("input", in_stats), ("calc", calc_stats)):
            self.stat_labels[(series_key, "count")].configure(
                text=f"{int(stats['count'])}"
            )
            for metric in ("min", "max", "mean", "median"):
                self.stat_labels[(series_key, metric)].configure(
                    text=f"{stats[metric]:.2f}"
                )

    def _update_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)
        for idx, (inp, calc) in enumerate(
            zip(self.input_values, self.calculated_values), start=1
        ):
            self.tree.insert(
                "", tk.END, values=(idx, f"{inp:.2f}", f"{calc:.2f}")
            )

    def update_chart(self) -> None:
        """Vykreslí pôvodné aj vypočítané hodnoty v jednom porovnávacom grafe."""
        if not self.input_values or not self.calculated_values:
            return

        cfg = self.current_config
        indices = list(range(1, len(self.input_values) + 1))

        self.figure.clear()
        ax1 = self.figure.add_subplot(111)
        ax1.set_facecolor("#FFFFFF")

        input_label = f"Pôvodné: {cfg.array_input_name} [{cfg.array_input_unit}]"
        calc_label = f"Vypočítané: {cfg.output_name} [{cfg.output_unit}]"

        line1 = ax1.plot(
            indices,
            self.input_values,
            color=COLOR_INPUT_LINE,
            marker="o",
            markersize=3.5,
            linewidth=1.6,
            label=input_label,
        )
        ax1.set_xlabel("Poradové číslo prvku v poli", fontsize=9, color=COLOR_TEXT)
        ax1.grid(True, linestyle="--", alpha=0.35, color="#94A3B8")

        if self.dual_axis_var.get():
            ax1.set_ylabel(
                f"{cfg.array_input_name} [{cfg.array_input_unit}]",
                fontsize=9,
                color=COLOR_INPUT_LINE,
                fontweight="bold",
            )
            ax1.tick_params(axis="y", labelcolor=COLOR_INPUT_LINE)

            ax2 = ax1.twinx()
            line2 = ax2.plot(
                indices,
                self.calculated_values,
                color=COLOR_CALC_LINE,
                marker="s",
                markersize=3.2,
                linewidth=1.8,
                linestyle="-",
                label=calc_label,
            )
            ax2.set_ylabel(
                f"{cfg.output_name} [{cfg.output_unit}]",
                fontsize=9,
                color=COLOR_CALC_LINE,
                fontweight="bold",
            )
            ax2.tick_params(axis="y", labelcolor=COLOR_CALC_LINE)

            lines = line1 + line2
        else:
            line2 = ax1.plot(
                indices,
                self.calculated_values,
                color=COLOR_CALC_LINE,
                marker="s",
                markersize=3.2,
                linewidth=1.8,
                label=calc_label,
            )
            ax1.set_ylabel(
                f"Hodnota ({cfg.array_input_unit} / {cfg.output_unit})",
                fontsize=9,
                color=COLOR_TEXT,
                fontweight="bold",
            )
            ax1.tick_params(axis="y", labelcolor=COLOR_TEXT)
            lines = line1 + line2

        labels = [line.get_label() for line in lines]
        ax1.legend(lines, labels, loc="upper left", fontsize=8.5, frameon=True)
        ax1.set_title(
            f"Porovnanie pôvodných a vypočítaných hodnôt – {cfg.title} ({self.sort_state})",
            fontsize=10.5,
            fontweight="bold",
            color=COLOR_TEXT,
            pad=10,
        )

        self.chart_info_lbl.configure(
            text=f"Prvkov: {len(self.input_values)} | Stav: {self.sort_state}"
        )
        self.figure.tight_layout()
        self.canvas.draw()


def run_smoke_test() -> int:
    """Overí spustenie GUI, oba vzorce, triedenie, graf aj individuálny výpočet."""
    root = tk.Tk()
    root.withdraw()
    app = EngineeringApp(root)

    for mode in ("vc", "sigma"):
        app.switch_mode(mode)
        app.sort_array(descending=False)
        app.sort_array(descending=True)
        app.dual_axis_var.set(False)
        app.update_chart()
        app.dual_axis_var.set(True)
        app.update_chart()
        app.calculate_single()
        root.update()
        assert len(app.input_values) >= 50
        assert len(app.calculated_values) == len(app.input_values)
        assert app.single_result_var.get()

    root.destroy()
    return 0


def main() -> int:
    if "--smoke-test" in sys.argv:
        return run_smoke_test()

    root = tk.Tk()
    EngineeringApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
