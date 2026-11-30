"""Grafická desktopová aplikácia pre Zadanie 2 – Python (vzorce z Mendixu)."""

from __future__ import annotations

import ctypes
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


def _enable_dpi_awareness() -> None:
    """Zapne podporu High-DPI na Windows pre ostré písmo a správnu mierku."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


_enable_dpi_awareness()

# Moderná paleta farieb inšpirovaná dizajnom Mendix
BG_APP = "#F1F5F9"
BG_CARD = "#FFFFFF"
BG_SUBTLE = "#F8FAFC"
BG_PILL = "#F1F5F9"
COLOR_PRIMARY = "#2563EB"
COLOR_PRIMARY_HOVER = "#1D4ED8"
COLOR_SOFT_BLUE = "#EFF6FF"
COLOR_SOFT_BLUE_HOVER = "#DBEAFE"
COLOR_SECONDARY = "#E2E8F0"
COLOR_SECONDARY_HOVER = "#CBD5E1"
COLOR_TEXT = "#0F172A"
COLOR_MUTED = "#64748B"
COLOR_BORDER = "#E2E8F0"
COLOR_INPUT_BORDER = "#CBD5E1"
COLOR_INPUT_LINE = "#2563EB"
COLOR_INPUT_BAR = "#3B82F6"
COLOR_CALC_LINE = "#F97316"
COLOR_CALC_LABEL = "#EA580C"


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
        button_label="Rezná rýchlosť (vc)",
        formula_text="vc = (π · D · n) / 1000  [m/min]",
        description=(
            "Výpočet obvodovej reznej rýchlosti nástroja pri trieskovom "
            "obrábaní kovov (sústruženie, frézovanie, vŕtanie)."
        ),
        array_input_name="Otáčky n",
        array_input_unit="ot/min",
        array_low=200.0,
        array_high=3000.0,
        param_label="Priemer D [mm]",
        param_unit="mm",
        param_default="50",
        output_name="Rezná rýchlosť vc",
        output_symbol="vc",
        output_unit="m/min",
        single_a_label="Priemer D [mm]",
        single_a_default="50",
        single_b_label="Otáčky n [ot/min]",
        single_b_default="1000",
    ),
    "sigma": FormulaConfig(
        key="sigma",
        title="2. Mechanické napätie (σ)",
        button_label="Mechanické napätie (σ)",
        formula_text="σ = F / S  [MPa]",
        description=(
            "Inžiniersky výpočet normálového mechanického napätia v ťahu/tlaku "
            "pre pevnostnú kontrolu a dimenzovanie materiálu."
        ),
        array_input_name="Sila F",
        array_input_unit="N",
        array_low=500.0,
        array_high=25000.0,
        param_label="Prierez S [mm²]",
        param_unit="mm²",
        param_default="100",
        output_name="Mechanické napätie σ",
        output_symbol="σ",
        output_unit="MPa",
        single_a_label="Sila F [N]",
        single_a_default="10000",
        single_b_label="Prierez S [mm²]",
        single_b_default="100",
    ),
}


class EngineeringApp:
    """Hlavné grafické rozhranie aplikácie pre Zadanie 2 – Python."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Zadanie 2 – Python | Inžinierske výpočty")

        raw_dpi = self.root.winfo_fpixels("1i") / 96.0
        self.ui_scale = max(1.0, min(raw_dpi, 2.0))

        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        init_w = min(int(1280 * self.ui_scale), max(580, screen_w - 60))
        init_h = min(int(820 * self.ui_scale), max(440, screen_h - 80))
        self.root.geometry(f"{init_w}x{init_h}")
        self.root.minsize(560, 420)
        self.root.configure(bg=BG_APP)

        self.active_mode: str = "vc"
        self.active_view: str = "chart"
        self.sort_state: str = "Nezoradené"
        self.input_values: list[float] = []
        self.calculated_values: list[float] = []
        self._last_viewport_size: tuple[int, int] | None = None

        self.count_var = tk.StringVar(value="50")
        self.param_var = tk.StringVar(value=FORMULAS["vc"].param_default)
        self.single_a_var = tk.StringVar(value=FORMULAS["vc"].single_a_default)
        self.single_b_var = tk.StringVar(value=FORMULAS["vc"].single_b_default)
        self.single_result_var = tk.StringVar(value="")
        self.dual_axis_var = tk.BooleanVar(value=True)

        self.stat_labels: dict[tuple[str, str], tk.Label] = {}
        self.mode_buttons: dict[str, tk.Button] = {}
        self.view_buttons: dict[str, tk.Button] = {}
        self._button_palettes: dict[tk.Button, tuple[str, str]] = {}

        self._configure_styles()
        self._build_scrollable_viewport()
        self._build_ui()
        self._bind_mousewheel()
        self.switch_mode("vc")
        self.switch_view("chart")
        self._sync_viewport_scrollregion()

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure(
            "Treeview",
            font=("Segoe UI", 9),
            rowheight=26,
            background=BG_CARD,
            fieldbackground=BG_CARD,
            foreground=COLOR_TEXT,
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 9, "bold"),
            background=BG_SUBTLE,
            foreground=COLOR_TEXT,
            relief=tk.FLAT,
            padding=(8, 6),
        )
        style.map(
            "Treeview",
            background=[("selected", COLOR_SOFT_BLUE)],
            foreground=[("selected", COLOR_PRIMARY)],
        )

    def _build_scrollable_viewport(self) -> None:
        """Vytvorí hlavný 2D posuvný priestor pre pohodlné listovanie pri zmene mierky."""
        container = tk.Frame(self.root, bg=BG_APP)
        container.pack(fill=tk.BOTH, expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        self.viewport_canvas = tk.Canvas(
            container, bg=BG_APP, highlightthickness=0, bd=0
        )
        self.v_scrollbar = ttk.Scrollbar(
            container, orient=tk.VERTICAL, command=self.viewport_canvas.yview
        )
        self.h_scrollbar = ttk.Scrollbar(
            container, orient=tk.HORIZONTAL, command=self.viewport_canvas.xview
        )
        self.viewport_canvas.configure(
            yscrollcommand=self.v_scrollbar.set,
            xscrollcommand=self.h_scrollbar.set,
        )

        self.viewport_canvas.grid(row=0, column=0, sticky="nsew")
        self.v_scrollbar.grid(row=0, column=1, sticky="ns")
        self.h_scrollbar.grid(row=1, column=0, sticky="ew")

        self.content_frame = tk.Frame(self.viewport_canvas, bg=BG_APP)
        self._canvas_window_id = self.viewport_canvas.create_window(
            (0, 0), window=self.content_frame, anchor="nw"
        )

        self.viewport_canvas.bind(
            "<Configure>", lambda _e: self._sync_viewport_scrollregion()
        )
        self.content_frame.bind(
            "<Configure>", lambda _e: self._sync_viewport_scrollregion()
        )

    def _sync_viewport_scrollregion(self) -> None:
        canvas_w = self.viewport_canvas.winfo_width()
        canvas_h = self.viewport_canvas.winfo_height()
        if canvas_w <= 1:
            canvas_w = self.root.winfo_width() or int(1280 * self.ui_scale)
        if canvas_h <= 1:
            canvas_h = self.root.winfo_height() or int(820 * self.ui_scale)

        min_w = max(int(1060 * self.ui_scale), self.content_frame.winfo_reqwidth())
        min_h = max(int(700 * self.ui_scale), self.content_frame.winfo_reqheight())

        target_w = max(canvas_w, min_w)
        target_h = max(canvas_h, min_h)

        if self._last_viewport_size == (target_w, target_h):
            return
        self._last_viewport_size = (target_w, target_h)

        self.viewport_canvas.itemconfigure(
            self._canvas_window_id, width=target_w, height=target_h
        )
        self.viewport_canvas.configure(scrollregion=(0, 0, target_w, target_h))

    def _is_inside_tree(self, widget: tk.Widget | None) -> bool:
        curr = widget
        while curr is not None:
            if curr is self.tree:
                return True
            curr = getattr(curr, "master", None)
        return False

    def _wheel_step(self, delta: int) -> int:
        if delta == 0:
            return 0
        steps = int(-delta / 120)
        if steps == 0:
            return -1 if delta > 0 else 1
        return steps

    def _on_mousewheel(self, event: tk.Event) -> None:
        if self._is_inside_tree(event.widget):
            return
        first, last = self.viewport_canvas.yview()
        if first > 0.0 or last < 1.0:
            step = self._wheel_step(event.delta)
            if step:
                self.viewport_canvas.yview_scroll(step, "units")

    def _on_shift_mousewheel(self, event: tk.Event) -> None:
        first, last = self.viewport_canvas.xview()
        if first > 0.0 or last < 1.0:
            step = self._wheel_step(event.delta)
            if step:
                self.viewport_canvas.xview_scroll(step, "units")

    def _bind_mousewheel(self) -> None:
        self.root.bind("<MouseWheel>", self._on_mousewheel, add="+")
        self.root.bind("<Shift-MouseWheel>", self._on_shift_mousewheel, add="+")

    def _set_button_palette(
        self, btn: tk.Button, normal_bg: str, hover_bg: str, fg: str
    ) -> None:
        self._button_palettes[btn] = (normal_bg, hover_bg)
        btn.configure(bg=normal_bg, fg=fg, activebackground=hover_bg, activeforeground=fg)

    def _make_button(
        self,
        parent: tk.Widget,
        text: str,
        command,
        bg: str,
        fg: str,
        hover_bg: str,
        font: tuple[str, int, str] | tuple[str, int] = ("Segoe UI", 9, "bold"),
        padx: int = 12,
        pady: int = 7,
    ) -> tk.Button:
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            font=font,
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            cursor="hand2",
            padx=padx,
            pady=pady,
        )
        self._set_button_palette(btn, bg, hover_bg, fg)
        btn.bind(
            "<Enter>",
            lambda _e, b=btn: b.configure(bg=self._button_palettes[b][1]),
        )
        btn.bind(
            "<Leave>",
            lambda _e, b=btn: b.configure(bg=self._button_palettes[b][0]),
        )
        return btn

    def _make_entry(
        self, parent: tk.Widget, textvariable: tk.StringVar, width: int = 14
    ) -> tuple[tk.Frame, tk.Entry]:
        box = tk.Frame(
            parent,
            bg=BG_CARD,
            highlightbackground=COLOR_INPUT_BORDER,
            highlightcolor=COLOR_PRIMARY,
            highlightthickness=1,
            padx=8,
            pady=5,
        )
        entry = tk.Entry(
            box,
            textvariable=textvariable,
            width=width,
            bd=0,
            highlightthickness=0,
            bg=BG_CARD,
            fg=COLOR_TEXT,
            insertbackground=COLOR_PRIMARY,
            font=("Segoe UI", 9),
        )
        entry.pack(fill=tk.X)
        entry.bind(
            "<FocusIn>",
            lambda _e, f=box: f.configure(highlightbackground=COLOR_PRIMARY),
        )
        entry.bind(
            "<FocusOut>",
            lambda _e, f=box: f.configure(highlightbackground=COLOR_INPUT_BORDER),
        )
        return box, entry

    def _make_card(
        self,
        parent: tk.Widget,
        title: str = "",
        padx: int = 14,
        pady: int = 11,
        bottom_gap: int = 10,
    ) -> tk.Frame:
        card = tk.Frame(
            parent,
            bg=BG_CARD,
            highlightbackground=COLOR_BORDER,
            highlightthickness=1,
            padx=padx,
            pady=pady,
        )
        card.pack(fill=tk.X, pady=(0, bottom_gap))
        if title:
            tk.Label(
                card,
                text=title,
                bg=BG_CARD,
                fg=COLOR_TEXT,
                font=("Segoe UI", 10, "bold"),
                anchor="w",
            ).pack(fill=tk.X, pady=(0, 8))
        return card

    def _build_ui(self) -> None:
        # Horná lišta
        header = tk.Frame(self.content_frame, bg=BG_CARD, padx=20, pady=12)
        header.pack(fill=tk.X)
        tk.Frame(self.content_frame, bg=COLOR_BORDER, height=1).pack(fill=tk.X)

        title_row = tk.Frame(header, bg=BG_CARD)
        title_row.pack(side=tk.LEFT)
        tk.Label(
            title_row,
            text="Inžinierske výpočty",
            bg=BG_CARD,
            fg=COLOR_TEXT,
            font=("Segoe UI", 14, "bold"),
        ).pack(side=tk.LEFT)
        tk.Label(
            title_row,
            text="Zadanie 2 · Mendix",
            bg=COLOR_SOFT_BLUE,
            fg=COLOR_PRIMARY,
            font=("Segoe UI", 8, "bold"),
            padx=9,
            pady=3,
        ).pack(side=tk.LEFT, padx=(10, 0))

        pill_bar = tk.Frame(header, bg=BG_PILL, padx=4, pady=4)
        pill_bar.pack(side=tk.RIGHT)
        for idx, (key, cfg) in enumerate(FORMULAS.items()):
            btn = self._make_button(
                pill_bar,
                text=cfg.button_label,
                command=lambda m=key: self.switch_mode(m),
                bg=BG_PILL,
                fg=COLOR_MUTED,
                hover_bg=COLOR_SECONDARY,
                font=("Segoe UI", 9, "bold"),
                padx=14,
                pady=6,
            )
            btn.pack(side=tk.LEFT, padx=(4 if idx > 0 else 0, 0))
            self.mode_buttons[key] = btn

        # Hlavné rozloženie: ľavý panel ovládania + pravý blok vizualizácie
        body = tk.Frame(self.content_frame, bg=BG_APP, padx=16, pady=14)
        body.pack(fill=tk.BOTH, expand=True)

        left_container = tk.Frame(body, bg=BG_APP)
        left_container.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 14))
        # Zaručí minimálnu šírku ľavého panelu, no umožní prirodzenú výšku pre scrollovanie
        tk.Frame(
            left_container, width=int(395 * self.ui_scale), height=1, bg=BG_APP
        ).pack()

        self._build_left_cards(left_container)

        right_panel = tk.Frame(body, bg=BG_APP)
        right_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._build_right_panel(right_panel)

    def _build_left_cards(self, parent: tk.Frame) -> None:
        # 1. Karta aktívneho vzorca
        formula_card = self._make_card(parent, "Aktívny vzorec")
        formula_strip = tk.Frame(formula_card, bg=BG_SUBTLE)
        formula_strip.pack(fill=tk.X, pady=(0, 7))
        tk.Frame(formula_strip, bg=COLOR_PRIMARY, width=4).pack(
            side=tk.LEFT, fill=tk.Y
        )
        self.formula_title_lbl = tk.Label(
            formula_strip,
            text="",
            bg=BG_SUBTLE,
            fg=COLOR_PRIMARY,
            font=("Consolas", 11, "bold"),
            anchor="w",
            padx=10,
            pady=7,
        )
        self.formula_title_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.formula_desc_lbl = tk.Label(
            formula_card,
            text="",
            bg=BG_CARD,
            fg=COLOR_MUTED,
            font=("Segoe UI", 9),
            justify=tk.LEFT,
            wraplength=int(360 * self.ui_scale),
            anchor="w",
        )
        self.formula_desc_lbl.pack(fill=tk.X)

        # 2. Karta: Pole vstupných hodnôt a práca s poľom
        array_card = self._make_card(parent, "Pole hodnôt")
        inputs_row = tk.Frame(array_card, bg=BG_CARD)
        inputs_row.pack(fill=tk.X, pady=(0, 10))
        inputs_row.columnconfigure(0, weight=1, uniform="arr_in")
        inputs_row.columnconfigure(1, weight=1, uniform="arr_in")

        tk.Label(
            inputs_row,
            text="Počet hodnôt (≥ 50)",
            bg=BG_CARD,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=(0, 6), pady=(0, 3))
        self.param_name_lbl = tk.Label(
            inputs_row,
            text="",
            bg=BG_CARD,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        )
        self.param_name_lbl.grid(row=0, column=1, sticky="w", padx=(6, 0), pady=(0, 3))

        count_box, self.count_entry = self._make_entry(inputs_row, self.count_var)
        count_box.grid(row=1, column=0, sticky="ew", padx=(0, 6))
        param_box, self.param_entry = self._make_entry(inputs_row, self.param_var)
        param_box.grid(row=1, column=1, sticky="ew", padx=(6, 0))

        action_row = tk.Frame(array_card, bg=BG_CARD)
        action_row.pack(fill=tk.X, pady=(0, 8))
        action_row.columnconfigure(0, weight=1, uniform="arr_act")
        action_row.columnconfigure(1, weight=1, uniform="arr_act")

        self.generate_btn = self._make_button(
            action_row,
            text="Vygenerovať pole",
            command=self.generate_array,
            bg=COLOR_PRIMARY,
            fg="#FFFFFF",
            hover_bg=COLOR_PRIMARY_HOVER,
            font=("Segoe UI", 9, "bold"),
            pady=7,
        )
        self.generate_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.recalc_btn = self._make_button(
            action_row,
            text="Prepočítať",
            command=self.recalculate_array,
            bg=COLOR_SOFT_BLUE,
            fg=COLOR_PRIMARY_HOVER,
            hover_bg=COLOR_SOFT_BLUE_HOVER,
            font=("Segoe UI", 9, "bold"),
            pady=7,
        )
        self.recalc_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        sort_bar = tk.Frame(array_card, bg=BG_PILL, padx=3, pady=3)
        sort_bar.pack(fill=tk.X)
        sort_bar.columnconfigure(0, weight=1, uniform="sort_btn")
        sort_bar.columnconfigure(1, weight=1, uniform="sort_btn")

        self.sort_asc_btn = self._make_button(
            sort_bar,
            text="Zoradiť ↑ (min → max)",
            command=lambda: self.sort_array(descending=False),
            bg=BG_PILL,
            fg=COLOR_TEXT,
            hover_bg=COLOR_SECONDARY,
            font=("Segoe UI", 8, "bold"),
            pady=5,
        )
        self.sort_asc_btn.grid(row=0, column=0, sticky="ew", padx=(0, 2))

        self.sort_desc_btn = self._make_button(
            sort_bar,
            text="Zoradiť ↓ (max → min)",
            command=lambda: self.sort_array(descending=True),
            bg=BG_PILL,
            fg=COLOR_TEXT,
            hover_bg=COLOR_SECONDARY,
            font=("Segoe UI", 8, "bold"),
            pady=5,
        )
        self.sort_desc_btn.grid(row=0, column=1, sticky="ew", padx=(2, 0))

        # 3. Karta: Štatistika poľa
        stats_card = self._make_card(parent, "Štatistika poľa")
        stats_grid = tk.Frame(stats_card, bg=BG_CARD)
        stats_grid.pack(fill=tk.X)
        stats_grid.columnconfigure(0, weight=1)
        stats_grid.columnconfigure(1, weight=1)
        stats_grid.columnconfigure(2, weight=1)

        header_specs = [
            ("Metrika", COLOR_MUTED, "w"),
            ("● Pôvodné", COLOR_PRIMARY, "e"),
            ("● Vypočítané", COLOR_CALC_LABEL, "e"),
        ]
        for col_idx, (h_text, h_color, anchor) in enumerate(header_specs):
            tk.Label(
                stats_grid,
                text=h_text,
                bg=BG_SUBTLE,
                fg=h_color,
                font=("Segoe UI", 8, "bold"),
                anchor=anchor,
                padx=8,
                pady=5,
            ).grid(row=0, column=col_idx, sticky="ew", pady=(0, 2))

        metrics = [
            ("count", "Počet"),
            ("min", "Min"),
            ("max", "Max"),
            ("mean", "Priemer"),
            ("median", "Medián"),
        ]
        for row_idx, (metric_key, metric_label) in enumerate(metrics, start=1):
            row_bg = BG_SUBTLE if row_idx % 2 == 0 else BG_CARD
            tk.Label(
                stats_grid,
                text=metric_label,
                bg=row_bg,
                fg=COLOR_MUTED,
                font=("Segoe UI", 9),
                anchor="w",
                padx=8,
                pady=3,
            ).grid(row=row_idx, column=0, sticky="ew")

            for col_idx, series_key in enumerate(("input", "calc"), start=1):
                lbl = tk.Label(
                    stats_grid,
                    text="-",
                    bg=row_bg,
                    fg=COLOR_TEXT,
                    font=("Consolas", 9),
                    anchor="e",
                    padx=8,
                    pady=3,
                )
                lbl.grid(row=row_idx, column=col_idx, sticky="ew")
                self.stat_labels[(series_key, metric_key)] = lbl

        # 4. Karta: Rýchly výpočet pre ľubovoľné číslo
        single_card = self._make_card(
            parent, "Rýchly výpočet (ľubovoľné číslo)", bottom_gap=0
        )
        single_grid = tk.Frame(single_card, bg=BG_CARD)
        single_grid.pack(fill=tk.X, pady=(0, 10))
        single_grid.columnconfigure(0, weight=1, uniform="s_in")
        single_grid.columnconfigure(1, weight=1, uniform="s_in")

        self.single_a_lbl = tk.Label(
            single_grid,
            text="",
            bg=BG_CARD,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        )
        self.single_a_lbl.grid(row=0, column=0, sticky="w", padx=(0, 6), pady=(0, 3))
        self.single_b_lbl = tk.Label(
            single_grid,
            text="",
            bg=BG_CARD,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8, "bold"),
            anchor="w",
        )
        self.single_b_lbl.grid(row=0, column=1, sticky="w", padx=(6, 0), pady=(0, 3))

        box_a, self.single_a_entry = self._make_entry(single_grid, self.single_a_var)
        box_a.grid(row=1, column=0, sticky="ew", padx=(0, 6))
        box_b, self.single_b_entry = self._make_entry(single_grid, self.single_b_var)
        box_b.grid(row=1, column=1, sticky="ew", padx=(6, 0))
        self.single_a_entry.bind("<Return>", lambda _e: self.calculate_single())
        self.single_b_entry.bind("<Return>", lambda _e: self.calculate_single())

        self.single_calc_btn = self._make_button(
            single_card,
            text="Vypočítať",
            command=self.calculate_single,
            bg=COLOR_PRIMARY,
            fg="#FFFFFF",
            hover_bg=COLOR_PRIMARY_HOVER,
            font=("Segoe UI", 9, "bold"),
            pady=7,
        )
        self.single_calc_btn.pack(fill=tk.X, pady=(0, 8))

        result_strip = tk.Frame(single_card, bg=COLOR_SOFT_BLUE)
        result_strip.pack(fill=tk.X)
        tk.Frame(result_strip, bg=COLOR_PRIMARY, width=4).pack(
            side=tk.LEFT, fill=tk.Y
        )
        self.single_result_lbl = tk.Label(
            result_strip,
            textvariable=self.single_result_var,
            bg=COLOR_SOFT_BLUE,
            fg=COLOR_TEXT,
            font=("Consolas", 9, "bold"),
            anchor="w",
            justify=tk.LEFT,
            wraplength=int(345 * self.ui_scale),
            padx=10,
            pady=8,
        )
        self.single_result_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

    def _build_right_panel(self, parent: tk.Frame) -> None:
        right_card = tk.Frame(
            parent,
            bg=BG_CARD,
            highlightbackground=COLOR_BORDER,
            highlightthickness=1,
        )
        right_card.pack(fill=tk.BOTH, expand=True)

        # Hlavička pravého bloku s prepínačom pohľadov
        top_bar = tk.Frame(right_card, bg=BG_CARD, padx=14, pady=10)
        top_bar.pack(fill=tk.X)

        view_pills = tk.Frame(top_bar, bg=BG_PILL, padx=3, pady=3)
        view_pills.pack(side=tk.LEFT)
        for idx, (v_key, v_label) in enumerate(
            (("chart", "Graf porovnania"), ("table", "Tabuľka hodnôt"))
        ):
            btn = self._make_button(
                view_pills,
                text=v_label,
                command=lambda k=v_key: self.switch_view(k),
                bg=BG_PILL,
                fg=COLOR_MUTED,
                hover_bg=COLOR_SECONDARY,
                font=("Segoe UI", 9, "bold"),
                padx=12,
                pady=5,
            )
            btn.pack(side=tk.LEFT, padx=(3 if idx > 0 else 0, 0))
            self.view_buttons[v_key] = btn

        controls_right = tk.Frame(top_bar, bg=BG_CARD)
        controls_right.pack(side=tk.RIGHT)

        self.dual_axis_chk = tk.Checkbutton(
            controls_right,
            text="Dve osi Y",
            variable=self.dual_axis_var,
            command=self.update_chart,
            bg=BG_CARD,
            fg=COLOR_TEXT,
            activebackground=BG_CARD,
            selectcolor=BG_CARD,
            font=("Segoe UI", 9),
            cursor="hand2",
        )
        self.dual_axis_chk.pack(side=tk.LEFT, padx=(0, 10))

        self.chart_info_lbl = tk.Label(
            controls_right,
            text="",
            bg=BG_SUBTLE,
            fg=COLOR_MUTED,
            font=("Segoe UI", 8, "bold"),
            padx=9,
            pady=4,
        )
        self.chart_info_lbl.pack(side=tk.LEFT)

        tk.Frame(right_card, bg=COLOR_BORDER, height=1).pack(fill=tk.X)

        # Kontajner na prepínanie medzi grafom a tabuľkou
        self.view_container = tk.Frame(right_card, bg=BG_CARD)
        self.view_container.pack(fill=tk.BOTH, expand=True)

        # Pohľad 1: Graf
        self.chart_frame = tk.Frame(self.view_container, bg=BG_CARD, padx=12, pady=8)
        self.figure = Figure(
            figsize=(6.8, 4.7), dpi=round(100 * self.ui_scale), facecolor=BG_CARD
        )
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.chart_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        toolbar_frame = tk.Frame(self.chart_frame, bg=BG_CARD)
        toolbar_frame.pack(fill=tk.X, pady=(2, 0))
        self.toolbar = NavigationToolbar2Tk(self.canvas, toolbar_frame)
        self.toolbar.configure(background=BG_CARD)
        for child in self.toolbar.winfo_children():
            try:
                child.configure(background=BG_CARD)
            except tk.TclError:
                pass
        self.toolbar.update()

        # Pohľad 2: Tabuľka
        self.table_frame = tk.Frame(self.view_container, bg=BG_CARD, padx=14, pady=12)
        self.table_frame.grid_rowconfigure(0, weight=1)
        self.table_frame.grid_columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            self.table_frame,
            columns=("index", "input", "calculated"),
            show="headings",
        )
        self.tree.heading("index", text="#")
        self.tree.heading("input", text="Pôvodná hodnota")
        self.tree.heading("calculated", text="Vypočítaná hodnota")
        self.tree.column("index", width=70, anchor="center", stretch=False)
        self.tree.column("input", width=250, anchor="e")
        self.tree.column("calculated", width=250, anchor="e")
        self.tree.tag_configure("odd", background=BG_SUBTLE)
        self.tree.tag_configure("even", background=BG_CARD)

        tree_vscroll = ttk.Scrollbar(
            self.table_frame, orient=tk.VERTICAL, command=self.tree.yview
        )
        tree_hscroll = ttk.Scrollbar(
            self.table_frame, orient=tk.HORIZONTAL, command=self.tree.xview
        )
        self.tree.configure(
            yscrollcommand=tree_vscroll.set, xscrollcommand=tree_hscroll.set
        )
        self.tree.grid(row=0, column=0, sticky="nsew")
        tree_vscroll.grid(row=0, column=1, sticky="ns")
        tree_hscroll.grid(row=1, column=0, sticky="ew")

    @property
    def current_config(self) -> FormulaConfig:
        return FORMULAS[self.active_mode]

    def switch_view(self, view: str) -> None:
        """Prepne pravý blok medzi porovnávacím grafom a tabuľkou hodnôt."""
        if view not in ("chart", "table"):
            raise ValueError(f"Neznámy pohľad: {view}")
        self.active_view = view

        for v_key, btn in self.view_buttons.items():
            if v_key == view:
                self._set_button_palette(btn, BG_CARD, BG_CARD, COLOR_PRIMARY)
            else:
                self._set_button_palette(btn, BG_PILL, COLOR_SECONDARY, COLOR_MUTED)

        if view == "chart":
            self.table_frame.pack_forget()
            self.chart_frame.pack(fill=tk.BOTH, expand=True)
            self.dual_axis_chk.configure(state=tk.NORMAL)
        else:
            self.chart_frame.pack_forget()
            self.table_frame.pack(fill=tk.BOTH, expand=True)
            self.dual_axis_chk.configure(state=tk.DISABLED)

    def switch_mode(self, mode: str) -> None:
        """Prepne aktívny vzorec z Mendixu a obnoví predvolené údaje."""
        if mode not in FORMULAS:
            raise ValueError(f"Neznámy režim vzorca: {mode}")
        self.active_mode = mode
        cfg = self.current_config

        for key, btn in self.mode_buttons.items():
            if key == mode:
                self._set_button_palette(
                    btn, COLOR_PRIMARY, COLOR_PRIMARY_HOVER, "#FFFFFF"
                )
            else:
                self._set_button_palette(btn, BG_PILL, COLOR_SECONDARY, COLOR_MUTED)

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

    def _update_sort_buttons(self) -> None:
        if self.sort_state == "Zoradené vzostupne":
            self._set_button_palette(
                self.sort_asc_btn, BG_CARD, BG_CARD, COLOR_PRIMARY
            )
            self._set_button_palette(
                self.sort_desc_btn, BG_PILL, COLOR_SECONDARY, COLOR_MUTED
            )
        elif self.sort_state == "Zoradené zostupne":
            self._set_button_palette(
                self.sort_asc_btn, BG_PILL, COLOR_SECONDARY, COLOR_MUTED
            )
            self._set_button_palette(
                self.sort_desc_btn, BG_CARD, BG_CARD, COLOR_PRIMARY
            )
        else:
            self._set_button_palette(
                self.sort_asc_btn, BG_PILL, COLOR_SECONDARY, COLOR_TEXT
            )
            self._set_button_palette(
                self.sort_desc_btn, BG_PILL, COLOR_SECONDARY, COLOR_TEXT
            )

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
        self._update_sort_buttons()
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
        self._update_sort_buttons()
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
            tag = "odd" if idx % 2 else "even"
            self.tree.insert(
                "", tk.END, values=(idx, f"{inp:.2f}", f"{calc:.2f}"), tags=(tag,)
            )

    def update_chart(self) -> None:
        """Vykreslí pôvodné (stĺpce) aj vypočítané (čiara) hodnoty v jednom grafe."""
        if not self.input_values or not self.calculated_values:
            return

        cfg = self.current_config
        indices = list(range(1, len(self.input_values) + 1))

        self.figure.clear()
        ax1 = self.figure.add_subplot(111)
        ax1.set_facecolor(BG_CARD)

        input_label = f"Pôvodné: {cfg.array_input_name} [{cfg.array_input_unit}]"
        calc_label = f"Vypočítané: {cfg.output_name} [{cfg.output_unit}]"

        bars = ax1.bar(
            indices,
            self.input_values,
            width=0.72,
            color=COLOR_INPUT_BAR,
            alpha=0.28,
            edgecolor=COLOR_INPUT_LINE,
            linewidth=0.6,
            label=input_label,
            zorder=2,
        )
        ax1.set_xlabel("Poradové číslo prvku v poli", fontsize=9, color=COLOR_MUTED)
        ax1.grid(
            True, axis="y", linestyle="--", alpha=0.32, color="#94A3B8", zorder=0
        )
        ax1.spines["top"].set_visible(False)
        ax1.spines["left"].set_color(COLOR_INPUT_BORDER)
        ax1.spines["bottom"].set_color(COLOR_INPUT_BORDER)
        ax1.tick_params(axis="x", colors=COLOR_MUTED, labelsize=8.5)

        if self.dual_axis_var.get():
            ax1.set_ylabel(
                f"{cfg.array_input_name} [{cfg.array_input_unit}]",
                fontsize=9,
                color=COLOR_PRIMARY,
                fontweight="bold",
            )
            ax1.tick_params(axis="y", labelcolor=COLOR_PRIMARY, labelsize=8.5)

            min_in, max_in = min(self.input_values), max(self.input_values)
            if min_in >= 0 and max_in > 0:
                ax1.set_ylim(0, max_in * 1.12)

            ax2 = ax1.twinx()
            line = ax2.plot(
                indices,
                self.calculated_values,
                color=COLOR_CALC_LINE,
                linewidth=2.1,
                marker="o",
                markersize=4.5,
                markerfacecolor=COLOR_CALC_LINE,
                markeredgecolor="#FFFFFF",
                markeredgewidth=0.8,
                label=calc_label,
                zorder=4,
            )
            ax2.set_ylabel(
                f"{cfg.output_name} [{cfg.output_unit}]",
                fontsize=9,
                color=COLOR_CALC_LABEL,
                fontweight="bold",
            )
            ax2.tick_params(axis="y", labelcolor=COLOR_CALC_LABEL, labelsize=8.5)
            ax2.spines["top"].set_visible(False)
            ax2.spines["left"].set_visible(False)
            ax2.spines["right"].set_color(COLOR_INPUT_BORDER)

            min_calc, max_calc = min(self.calculated_values), max(self.calculated_values)
            if min_calc >= 0 and max_calc > 0:
                ax2.set_ylim(0, max_calc * 1.28)

            ax2.legend(
                [bars, line[0]],
                [input_label, calc_label],
                loc="upper left",
                fontsize=8.5,
                frameon=True,
                facecolor=BG_CARD,
                edgecolor=COLOR_BORDER,
            )
        else:
            ax1.spines["right"].set_visible(False)
            line = ax1.plot(
                indices,
                self.calculated_values,
                color=COLOR_CALC_LINE,
                linewidth=2.1,
                marker="o",
                markersize=4.5,
                markerfacecolor=COLOR_CALC_LINE,
                markeredgecolor="#FFFFFF",
                markeredgewidth=0.8,
                label=calc_label,
                zorder=4,
            )
            ax1.set_ylabel(
                f"Hodnota ({cfg.array_input_unit} / {cfg.output_unit})",
                fontsize=9,
                color=COLOR_TEXT,
                fontweight="bold",
            )
            ax1.tick_params(axis="y", labelcolor=COLOR_TEXT, labelsize=8.5)
            ax1.legend(
                [bars, line[0]],
                [input_label, calc_label],
                loc="upper left",
                fontsize=8.5,
                frameon=True,
                facecolor=BG_CARD,
                edgecolor=COLOR_BORDER,
            )

        ax1.set_title(
            f"{cfg.title} · {self.sort_state}",
            fontsize=10.5,
            fontweight="bold",
            color=COLOR_TEXT,
            pad=10,
        )

        self.chart_info_lbl.configure(
            text=f"{len(self.input_values)} prvkov · {self.sort_state}"
        )
        self.figure.tight_layout()
        self.canvas.draw()


def run_smoke_test() -> int:
    """Overí spustenie GUI, oba vzorce, prepínanie pohľadov aj 2D posuvník."""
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
        app.switch_view("table")
        app.switch_view("chart")
        root.update()
        assert len(app.input_values) >= 50
        assert len(app.calculated_values) == len(app.input_values)
        assert app.single_result_var.get()

    # Overenie 2D posuvníka pri zmenšenom okne (napr. pri zmene mierky vo Windows)
    root.geometry("620x460")
    root.update()
    scrollregion = tuple(
        float(x) for x in app.viewport_canvas.cget("scrollregion").split()
    )
    assert len(scrollregion) == 4
    assert scrollregion[2] > 620
    assert scrollregion[3] > 460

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
