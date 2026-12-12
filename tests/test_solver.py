"""Автотесты решателя транспортной задачи."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from data_utils import export_csv_text, generate_random_problem, get_presets, parse_csv_text
from solver import solve_transport


class TestTransportSolver(unittest.TestCase):
    def _check_constraints(self, sol):
        s, plan = sol["system"], sol["plan"]
        self.assertEqual(len(sol["basis"]), s["m"] + s["n"] - 1)
        for i in range(s["m"]):
            self.assertAlmostEqual(sum(plan[i]), s["supplies"][i], places=5)
            for j in range(s["n"]):
                self.assertGreaterEqual(plan[i][j], -1e-7)
                if s["forbidden"][i][j] and sol["feasible"]:
                    self.assertAlmostEqual(plan[i][j], 0.0, places=6)
        for j in range(s["n"]):
            self.assertAlmostEqual(sum(plan[i][j] for i in range(s["m"])), s["demands"][j], places=5)

    def test_pdf_cases(self):
        presets = get_presets()
        p1 = presets["case1_forest"]["problem"]
        for m in ("northwest", "least_cost"):
            sol = solve_transport(p1["supplies"], p1["demands"], p1["costs"], method=m, compare_methods=False)
            self.assertTrue(sol["feasible"])
            self._check_constraints(sol)
            self.assertAlmostEqual(sol["optimal_cost"], 100000.0, places=4)
            self.assertTrue(sol["has_alternative"])

        p2 = presets["case2_aviation"]["problem"]
        for m in ("northwest", "least_cost"):
            sol = solve_transport(p2["supplies"], p2["demands"], p2["costs"], method=m, compare_methods=False)
            self.assertTrue(sol["feasible"])
            self._check_constraints(sol)
            self.assertAlmostEqual(sol["optimal_cost"], 31.0, places=4)
            self.assertFalse(sol["has_alternative"])

    def test_deficit_and_infeasible(self):
        p4 = get_presets()["case4_deficit"]["problem"]
        sol = solve_transport(p4["supplies"], p4["demands"], p4["costs"], dummy_cost=p4["dummy_cost"])
        self.assertTrue(sol["feasible"])
        self._check_constraints(sol)
        self.assertEqual(sol["system"]["balance_type"], "excess_demand")
        self.assertAlmostEqual(sol["optimal_cost"], 670.0, places=4)

        bad = solve_transport([20, 20], [25, 15], [[1, None], [2, None]])
        self.assertFalse(bad["feasible"])
        self.assertIsNone(bad["optimal_cost"])

    def test_large_20x30_and_csv(self):
        p5 = get_presets()["case5_large"]["problem"]
        sol = solve_transport(p5["supplies"], p5["demands"], p5["costs"], method="least_cost")
        self.assertTrue(sol["feasible"])
        self._check_constraints(sol)
        self.assertAlmostEqual(sol["optimal_cost"], 1930728.3, places=1)
        for row in sol["comparison"]:
            self.assertAlmostEqual(row["optimal_cost"], 1930728.3, places=1)

        p3 = get_presets()["case3_closed"]["problem"]
        parsed = parse_csv_text(export_csv_text(p3))
        self.assertEqual(parsed["supplies"], p3["supplies"])
        self.assertEqual(parsed["demands"], p3["demands"])
        self.assertEqual(parsed["costs"], p3["costs"])

    def test_random_against_scipy(self):
        try:
            import numpy as np
            from scipy.optimize import linprog
        except ImportError:
            self.skipTest("SciPy не установлен")

        for seed in range(20):
            p = generate_random_problem(3 + seed % 4, 3 + (seed + 2) % 4, mode="random", forbidden_prob=0.12 if seed % 3 == 0 else 0.0, seed=100 + seed)
            sol = solve_transport(p["supplies"], p["demands"], p["costs"], method="least_cost")
            s = sol["system"]
            m, n = s["m"], s["n"]
            c = np.array([0.0 if s["forbidden"][i][j] else s["orig_costs"][i][j] for i in range(m) for j in range(n)])
            bounds = [(0.0, 0.0) if s["forbidden"][i][j] else (0.0, None) for i in range(m) for j in range(n)]
            a_eq = np.zeros((m + n, m * n))
            for i in range(m):
                a_eq[i, i * n:(i + 1) * n] = 1.0
            for j in range(n):
                for i in range(m):
                    a_eq[m + j, i * n + j] = 1.0
            lp = linprog(c, A_eq=a_eq, b_eq=np.array(s["supplies"] + s["demands"]), bounds=bounds, method="highs")
            self.assertEqual(sol["feasible"], lp.success)
            if lp.success:
                self.assertAlmostEqual(sol["optimal_cost"], float(lp.fun), places=5)


if __name__ == "__main__":
    unittest.main()
