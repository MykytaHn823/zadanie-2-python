"""Jednotkové a integračné testy pre Zadanie 2 – Python."""

from __future__ import annotations

import math
import tkinter as tk
import unittest

from app import EngineeringApp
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


class TestCalculations(unittest.TestCase):
    """Testy matematických funkcií, generovania poľa a validácie vstupov."""

    def test_parse_float_variants(self) -> None:
        self.assertAlmostEqual(parse_float("42.5"), 42.5)
        self.assertAlmostEqual(parse_float("  42,5  "), 42.5)
        self.assertAlmostEqual(parse_float("-15,25"), -15.25)

        for bad in ("", "   ", "abc", "nan", "inf", "-inf"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    parse_float(bad)

    def test_generate_random_values_constraints(self) -> None:
        values = generate_random_values(50, 200.0, 3000.0, seed=123)
        self.assertEqual(len(values), 50)
        self.assertTrue(all(200.0 <= v <= 3000.0 for v in values))

        values_large = generate_random_values(75, 500.0, 25000.0, seed=42)
        self.assertEqual(len(values_large), 75)

        with self.assertRaises(ValueError):
            generate_random_values(49, 200.0, 3000.0)

        with self.assertRaises(ValueError):
            generate_random_values(50, 3000.0, 200.0)

    def test_sort_values_and_immutability(self) -> None:
        original = [10.5, 2.0, 8.1, 1.4]
        asc = sort_values(original, descending=False)
        desc = sort_values(original, descending=True)

        self.assertEqual(original, [10.5, 2.0, 8.1, 1.4])
        self.assertEqual(asc, [1.4, 2.0, 8.1, 10.5])
        self.assertEqual(desc, [10.5, 8.1, 2.0, 1.4])

    def test_compute_statistics(self) -> None:
        stats = compute_statistics([10.0, 20.0, 30.0, 40.0])
        self.assertEqual(stats["count"], 4.0)
        self.assertAlmostEqual(stats["min"], 10.0)
        self.assertAlmostEqual(stats["max"], 40.0)
        self.assertAlmostEqual(stats["mean"], 25.0)
        self.assertAlmostEqual(stats["median"], 25.0)
        self.assertAlmostEqual(stats["std"], math.sqrt(125.0))

        with self.assertRaises(ValueError):
            compute_statistics([])

    def test_cutting_speed_formula(self) -> None:
        # vc = (pi * D * n) / 1000
        expected = (math.pi * 50.0 * 1000.0) / 1000.0
        self.assertAlmostEqual(calc_cutting_speed(50.0, 1000.0), expected, places=6)
        self.assertAlmostEqual(calc_cutting_speed(25.0, 0.0), 0.0, places=6)

        arr = calc_cutting_speed_array(50.0, [500.0, 1000.0])
        self.assertEqual(len(arr), 2)
        self.assertAlmostEqual(arr[0], (math.pi * 50.0 * 500.0) / 1000.0, places=6)
        self.assertAlmostEqual(arr[1], expected, places=6)

        with self.assertRaises(ValueError):
            calc_cutting_speed(0.0, 1000.0)
        with self.assertRaises(ValueError):
            calc_cutting_speed(50.0, -10.0)

    def test_mechanical_stress_formula(self) -> None:
        # sigma = F / S
        self.assertAlmostEqual(calc_mechanical_stress(10000.0, 100.0), 100.0, places=6)
        self.assertAlmostEqual(calc_mechanical_stress(-5000.0, 50.0), -100.0, places=6)

        arr = calc_mechanical_stress_array([1000.0, 2500.0], 50.0)
        self.assertEqual(arr, [20.0, 50.0])

        with self.assertRaises(ValueError):
            calc_mechanical_stress(1000.0, 0.0)
        with self.assertRaises(ValueError):
            calc_mechanical_stress(1000.0, -5.0)


class TestEngineeringGUI(unittest.TestCase):
    """Integračné testy grafického rozhrania Tkinter + Matplotlib."""

    def setUp(self) -> None:
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = EngineeringApp(self.root)

    def tearDown(self) -> None:
        if self.root.winfo_exists():
            self.root.destroy()

    def test_initial_vc_mode_and_operations(self) -> None:
        self.assertEqual(self.app.active_mode, "vc")
        self.assertGreaterEqual(len(self.app.input_values), 50)
        self.assertEqual(len(self.app.calculated_values), len(self.app.input_values))
        self.assertEqual(len(self.app.tree.get_children()), len(self.app.input_values))
        self.assertGreaterEqual(len(self.app.figure.axes), 2)
        self.assertIn("m/min", self.app.single_result_var.get())

        # Zoradenie vzostupne a zostupne
        self.app.sort_array(descending=False)
        self.assertEqual(self.app.input_values, sorted(self.app.input_values))
        self.assertEqual(self.app.calculated_values, sorted(self.app.calculated_values))

        self.app.sort_array(descending=True)
        self.assertEqual(
            self.app.input_values, sorted(self.app.input_values, reverse=True)
        )

        # Prepočet s novým priemerom D
        self.app.param_var.set("80")
        self.app.recalculate_array()
        expected_first = calc_cutting_speed(80.0, self.app.input_values[0])
        self.assertAlmostEqual(self.app.calculated_values[0], expected_first, places=6)

    def test_sigma_mode_and_arbitrary_calculation(self) -> None:
        self.app.switch_mode("sigma")
        self.assertEqual(self.app.active_mode, "sigma")
        self.assertGreaterEqual(len(self.app.input_values), 50)
        self.assertIn("MPa", self.app.single_result_var.get())

        # Prepnutie na spoločnú os Y a späť na dve osi Y
        self.app.dual_axis_var.set(False)
        self.app.update_chart()
        self.assertEqual(len(self.app.figure.axes), 1)

        self.app.dual_axis_var.set(True)
        self.app.update_chart()
        self.assertEqual(len(self.app.figure.axes), 2)

        # Výpočet vzorca pre ľubovoľné číslo (vrátane desatinnej čiarky)
        self.app.single_a_var.set("12500,5")
        self.app.single_b_var.set("25")
        self.app.calculate_single()
        self.assertIn("500.02 MPa", self.app.single_result_var.get())

    def test_chart_non_overlapping_and_2d_scroll_viewport(self) -> None:
        # Graf vykresľuje pôvodné stĺpce (patches) aj vypočítanú čiaru (lines)
        ax1 = self.app.figure.axes[0]
        ax2 = self.app.figure.axes[1]
        self.assertEqual(len(ax1.patches), len(self.app.input_values))
        self.assertEqual(len(ax2.lines), 1)

        # Prepínanie medzi grafom a tabuľkou v pravom bloku
        self.app.switch_view("table")
        self.assertEqual(self.app.active_view, "table")
        self.app.switch_view("chart")
        self.assertEqual(self.app.active_view, "chart")

        # Pri zmenšenom okne musí byť možné vodorovne aj zvisle listovať pravý blok
        self.root.geometry("600x450")
        self.root.update()
        scrollregion = [
            float(val)
            for val in self.app.viewport_canvas.cget("scrollregion").split()
        ]
        self.assertEqual(len(scrollregion), 4)
        self.assertGreater(scrollregion[2], 600.0)
        self.assertGreater(scrollregion[3], 450.0)

        self.app.viewport_canvas.xview_moveto(0.5)
        self.app.viewport_canvas.yview_moveto(0.5)
        self.root.update()
        self.assertGreater(self.app.viewport_canvas.xview()[0], 0.0)
        self.assertGreater(self.app.viewport_canvas.yview()[0], 0.0)


if __name__ == "__main__":
    unittest.main()
