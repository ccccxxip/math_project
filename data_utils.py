"""Готовые кейсы, генератор случайных задач и импорт/экспорт CSV."""

import csv
import io
import math
import random


def _make_large_logistics():
    """Реальная логистическая сеть 20×30 (600 переменных)."""
    rng = random.Random(2026)
    m, n = 20, 30
    sup_xy = [(rng.uniform(40, 960), rng.uniform(40, 760)) for _ in range(m)]
    con_xy = [(rng.uniform(40, 960), rng.uniform(40, 760)) for _ in range(n)]
    supplies = [float(rng.randint(180, 460)) for _ in range(m)]
    demands = [float(rng.randint(110, 310)) for _ in range(n)]
    costs = []
    for sx, sy in sup_xy:
        rate = rng.uniform(1.8, 2.5)
        row = [
            None if rng.random() < 0.07 else round(math.hypot(sx - cx, sy - cy) * rate + rng.uniform(30, 90), 1)
            for cx, cy in con_xy
        ]
        for k in range(3):
            if sum(1 for x in row if x is not None) < 3 and row[k] is None:
                row[k] = round(math.hypot(sx - con_xy[k][0], sy - con_xy[k][1]) * 2.2 + 50, 1)
        costs.append(row)
    return {
        "title": "Крупная сеть (20 РЦ × 30 магазинов)",
        "statement": "Региональная логистическая сеть: 20 распределительных центров снабжают 30 магазинов (600 маршрутов, ~7% дорог закрыты). Найти оптимальный план перевозок с минимальными затратами.",
        "supplies": supplies, "demands": demands, "costs": costs,
        "supplier_names": [f"РЦ-{i+1:02d}" for i in range(m)],
        "consumer_names": [f"Магазин-{j+1:02d}" for j in range(n)],
        "dummy_cost": 0.0,
    }


def get_presets():
    """Список готовых задач (2 из методички, учебная, с дефицитом и 20×30)."""
    return {
        "case1_forest": {
            "id": "case1_forest",
            "problem": {
                "title": "Задача 1 (методичка): Лесная компания",
                "statement": "Три лесосеки (запасы 25, 30 и 25 лесовозов в день) снабжают три лесозавода (минимальный спрос — по 25 лесовозов каждому). Стоимость перевозки — 10 руб/км × расстояние. Минимизировать ежедневные затраты на вывоз.",
                "supplies": [25.0, 30.0, 25.0], "demands": [25.0, 25.0, 25.0],
                "costs": [[800.0, 1500.0, 5000.0], [1000.0, 1700.0, 2000.0], [3000.0, 2500.0, 1500.0]],
                "supplier_names": ["Лесосека 1", "Лесосека 2", "Лесосека 3"],
                "consumer_names": ["Лесозавод 1", "Лесозавод 2", "Лесозавод 3"],
                "dummy_cost": 0.0,
            },
        },
        "case2_aviation": {
            "id": "case2_aviation",
            "problem": {
                "title": "Задача 2 (методичка): Авиакомпания",
                "statement": "Авиакомпания закупает бензин у трёх поставщиков (в наличии 2K, 6K и 6K галлонов) для трёх точек (требуется 5K, 4K и 2K галлонов). В таблице даны цены доставки за 1K галлонов. Минимизировать затраты и проверить наличие альтернативного решения.",
                "supplies": [2.0, 6.0, 6.0], "demands": [5.0, 4.0, 2.0],
                "costs": [[1.0, 1.0, 2.0], [5.0, 2.0, 4.0], [9.0, 8.0, 1.0]],
                "supplier_names": ["Поставщик 1", "Поставщик 2", "Поставщик 3"],
                "consumer_names": ["Точка A", "Точка B", "Точка C"],
                "dummy_cost": 0.0,
            },
        },
        "case3_closed": {
            "id": "case3_closed",
            "problem": {
                "title": "Закрытая задача (3 × 4)",
                "statement": "Три склада с запасами 30, 40 и 30 т снабжают четыре магазина с потребностями 20, 35, 25 и 20 т. Известны тарифы перевозки 1 т груза. Найти план перевозок с минимальной суммарной стоимостью.",
                "supplies": [30.0, 40.0, 30.0], "demands": [20.0, 35.0, 25.0, 20.0],
                "costs": [[2.0, 3.0, 5.0, 1.0], [7.0, 3.0, 4.0, 6.0], [4.0, 1.0, 7.0, 2.0]],
                "supplier_names": ["Склад А", "Склад Б", "Склад В"],
                "consumer_names": ["Магазин 1", "Магазин 2", "Магазин 3", "Магазин 4"],
                "dummy_cost": 0.0,
            },
        },
        "case4_deficit": {
            "id": "case4_deficit",
            "problem": {
                "title": "Задача с дефицитом и запретами (X)",
                "statement": "Три завода (запас 90 ед.) поставляют груз четырём клиентам (общий спрос 120 ед.). Два маршрута закрыты (X), штраф за единицу недопоставки — 12 тыс. руб. Найти оптимальный план.",
                "supplies": [35.0, 25.0, 30.0], "demands": [30.0, 40.0, 30.0, 20.0],
                "costs": [[4.0, 8.0, None, 3.0], [6.0, 5.0, 2.0, 7.0], [3.0, None, 5.0, 4.0]],
                "supplier_names": ["Завод 1", "Завод 2", "Завод 3"],
                "consumer_names": ["Клиент A", "Клиент B", "Клиент C", "Клиент D"],
                "dummy_cost": 12.0,
            },
        },
        "case5_large": {
            "id": "case5_large",
            "problem": _make_large_logistics(),
        },
    }


def generate_random_problem(m=4, n=5, mode="closed", cost_min=1, cost_max=50, forbidden_prob=0.0, dummy_cost=0.0, seed=None):
    """Генератор случайных транспортных задач."""
    m, n = max(1, min(int(m), 80)), max(1, min(int(n), 80))
    c_min, c_max = int(round(float(cost_min))), max(int(round(float(cost_min))), int(round(float(cost_max))))
    f_prob = max(0.0, min(0.4, float(forbidden_prob)))
    rng = random.Random(seed)

    supplies = [float(rng.randint(15, 70)) for _ in range(m)]
    demands = [float(rng.randint(15, 70)) for _ in range(n)]
    if mode == "random":
        mode = rng.choice(["closed", "excess_supply", "excess_demand"])

    diff = int(round(sum(demands) - sum(supplies)))
    if mode == "closed":
        for k in range(abs(diff)):
            (supplies if diff > 0 else demands)[k % (m if diff > 0 else n)] += 1.0
    elif mode == "excess_supply" and diff >= 0:
        supplies[0] += diff + rng.randint(10, 30)
    elif mode == "excess_demand" and diff <= 0:
        demands[0] += -diff + rng.randint(10, 30)

    costs = []
    for _ in range(m):
        row = [None if rng.random() < f_prob else float(rng.randint(c_min, c_max)) for _ in range(n)]
        if all(x is None for x in row):
            row[rng.randrange(n)] = float(rng.randint(c_min, c_max))
        costs.append(row)

    return {
        "title": f"Случайная задача ({m}×{n})",
        "statement": f"Сгенерированная задача для {m} поставщиков и {n} потребителей. Подобрать план перевозок с минимальными затратами.",
        "supplies": supplies, "demands": demands, "costs": costs,
        "supplier_names": [f"Поставщик {i+1}" for i in range(m)],
        "consumer_names": [f"Потребитель {j+1}" for j in range(n)],
        "dummy_cost": max(0.0, float(dummy_cost)),
    }


def _to_cost(raw):
    t = raw.strip().lower()
    return None if t in ("x", "х", "inf", "∞", "-", "—") else float(t.replace(",", "."))


def parse_csv_text(text):
    """Разбор таблицы из CSV или текста из Excel (разделители ';', ',', Tab)."""
    cleaned = text.strip().lstrip("\ufeff")
    if not cleaned:
        raise ValueError("Пустой текст или файл.")
    first = cleaned.splitlines()[0]
    delim = "\t" if "\t" in first else (";" if ";" in first else ",")
    rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(cleaned), delimiter=delim) if any(c.strip() for c in r)]
    if len(rows) < 3 or len(rows[0]) < 3:
        raise ValueError("Нужны заголовок, минимум 1 поставщик и строка потребностей.")

    n = len(rows[0]) - 2
    c_names = [h or f"Потребитель {j+1}" for j, h in enumerate(rows[0][1:1 + n])]
    s_names, supplies, costs = [], [], []
    for r in rows[1:-1]:
        if len(r) < n + 2:
            raise ValueError("Не хватает столбцов в строке матрицы.")
        s_names.append(r[0] or f"Поставщик {len(s_names)+1}")
        costs.append([_to_cost(c) for c in r[1:1 + n]])
        supplies.append(float(r[1 + n].replace(",", ".")))
    demands = [float(c.replace(",", ".")) for c in rows[-1][1:1 + n]]
    return {
        "title": "Импортированная задача",
        "statement": f"Задача загружена из таблицы ({len(supplies)} поставщиков × {len(demands)} потребителей). Минимизировать затраты на перевозки.",
        "supplies": supplies, "demands": demands, "costs": costs,
        "supplier_names": s_names, "consumer_names": c_names, "dummy_cost": 0.0,
    }


def export_csv_text(problem, solution=None):
    """Экспорт отчёта решения в CSV для Excel."""
    buf = io.StringIO()
    buf.write("\ufeff")
    w = csv.writer(buf, delimiter=";", lineterminator="\n")
    if solution is None:
        w.writerow(["Поставщик \\ Потребитель", *problem["consumer_names"], "Запасы"])
        for i, row in enumerate(problem["costs"]):
            w.writerow([problem["supplier_names"][i], *("X" if c is None else c for c in row), problem["supplies"][i]])
        w.writerow(["Потребности", *problem["demands"], ""])
        return buf.getvalue()

    sys_d = solution["system"]
    w.writerow(["Задача", problem.get("title", "Транспортная задача")])
    w.writerow(["Метод", solution["method_label"]])
    w.writerow(["Итоговые затраты", solution["optimal_cost"] if solution["feasible"] else "Неразрешима"])
    w.writerow(["Альтернативный план", solution["alternative_message"]])
    w.writerow([])
    w.writerow(["Поставщик \\ Потребитель", *sys_d["consumer_names"], "Запасы"])
    for i in range(sys_d["m"]):
        w.writerow([sys_d["supplier_names"][i], *(round(x, 4) for x in solution["plan"][i]), sys_d["supplies"][i]])
    w.writerow(["Потребности", *sys_d["demands"], ""])
    return buf.getvalue()
