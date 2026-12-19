"""Решение задачи лесной компании двумя методами:
1) Метод северо-западного угла
2) Метод наименьших затрат (минимального элемента)
"""

TASK = {
    "title": "Задача: Лесная компания",
    "text": (
        "Три лесосеки снабжают древесиной три лесозавода. Затраты на вывоз — 10 руб. за 1 км. "
        "Каждому заводу требуется минимум по 25 лесовозов в день. "
        "Максимальная вырубка по лесосекам: 25, 30 и 25 лесовозов."
    ),
    "suppliers": ["Лесосека 1", "Лесосека 2", "Лесосека 3"],
    "consumers": ["Лесозавод 1", "Лесозавод 2", "Лесозавод 3"],
    "distances": [
        [80, 150, 500],
        [100, 170, 200],
        [300, 250, 150],
    ],
    "rate_per_km": 10,
    "supplies": [25, 30, 25],
    "demands": [25, 25, 25],
}


def prepare_balanced_table():
    """Переводит расстояния в тарифы (руб.) и балансирует открытую задачу."""
    rate = TASK["rate_per_km"]
    costs = [[d * rate for d in row] for row in TASK["distances"]]
    supplies = list(TASK["supplies"])
    demands = list(TASK["demands"])
    suppliers = list(TASK["suppliers"])
    consumers = list(TASK["consumers"])

    diff = sum(supplies) - sum(demands)
    dummy_col = None
    if diff > 0:
        dummy_col = len(consumers)
        consumers.append("Фиктивный завод")
        demands.append(diff)
        for row in costs:
            row.append(0)

    return {
        "suppliers": suppliers,
        "consumers": consumers,
        "supplies": supplies,
        "demands": demands,
        "costs": costs,
        "dummy_col": dummy_col,
    }


def solve_northwest(table):
    """Метод северо-западного угла."""
    m, n = len(table["supplies"]), len(table["demands"])
    rem_s = list(table["supplies"])
    rem_d = list(table["demands"])
    plan = [[0] * n for _ in range(m)]
    steps = []

    i, j = 0, 0
    while i < m and j < n:
        qty = min(rem_s[i], rem_d[j])
        if qty > 0:
            plan[i][j] = qty
            steps.append((i, j, qty))
        rem_s[i] -= qty
        rem_d[j] -= qty
        if rem_s[i] == 0 and rem_d[j] == 0:
            i += 1
            j += 1
        elif rem_s[i] == 0:
            i += 1
        else:
            j += 1

    return _format_result("Метод северо-западного угла", plan, steps, table)


def solve_least_cost(table):
    """Метод наименьших затрат (фиктивный столбец заполняется в конце)."""
    m, n = len(table["supplies"]), len(table["demands"])
    rem_s = list(table["supplies"])
    rem_d = list(table["demands"])
    costs = table["costs"]
    dummy_col = table["dummy_col"]
    plan = [[0] * n for _ in range(m)]
    steps = []

    while sum(rem_s) > 0 and sum(rem_d) > 0:
        # Сначала выбираем минимальный тариф среди реальных заводов, в конце — фиктивный
        candidates = [
            (j == dummy_col, costs[i][j], i, j)
            for i in range(m) if rem_s[i] > 0
            for j in range(n) if rem_d[j] > 0
        ]
        _, _, bi, bj = min(candidates)
        qty = min(rem_s[bi], rem_d[bj])
        plan[bi][bj] = qty
        steps.append((bi, bj, qty))
        rem_s[bi] -= qty
        rem_d[bj] -= qty

    return _format_result("Метод наименьших затрат", plan, steps, table)


def _format_result(name, plan, steps, table):
    costs = table["costs"]
    total = sum(plan[i][j] * costs[i][j] for i in range(len(plan)) for j in range(len(plan[0])))
    routes = []
    formula_parts = []
    for i, j, qty in steps:
        c = costs[i][j]
        is_dummy = (j == table["dummy_col"])
        formula_parts.append(f"{qty} × {c}")
        routes.append({
            "from": table["suppliers"][i],
            "to": table["consumers"][j],
            "qty": qty,
            "cost": c,
            "subtotal": qty * c,
            "is_dummy": is_dummy,
        })
    return {
        "name": name,
        "plan": plan,
        "total_cost": total,
        "formula": " + ".join(formula_parts) + f" = {total:,}".replace(",", " ") + " руб.",
        "routes": routes,
    }


def solve_all():
    table = prepare_balanced_table()
    return {
        "task": TASK,
        "table": table,
        "northwest": solve_northwest(table),
        "least_cost": solve_least_cost(table),
    }
