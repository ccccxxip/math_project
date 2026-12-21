"""Решение транспортной задачи (Лесная компания):
1) Построение опорного плана двумя методами (СЗ-угол и наименьшие затраты) с сохранением m + n - 1 базисных клеток
2) Проверка и оптимизация плана методом потенциалов
"""

from collections import deque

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


def prepare_balanced_table(task=TASK):
    """Переводит расстояния в тарифы (руб.) и балансирует задачу (избыток, дефицит или закрытая)."""
    rate = task["rate_per_km"]
    costs = [[d * rate for d in row] for row in task["distances"]]
    supplies = list(task["supplies"])
    demands = list(task["demands"])
    suppliers = list(task["suppliers"])
    consumers = list(task["consumers"])

    diff = sum(supplies) - sum(demands)
    dummy_row, dummy_col = None, None
    if diff > 0:
        dummy_col = len(consumers)
        consumers.append("Фиктивный завод")
        demands.append(diff)
        for row in costs:
            row.append(0)
    elif diff < 0:
        dummy_row = len(suppliers)
        suppliers.append("Фиктивная лесосека")
        supplies.append(-diff)
        costs.append([0] * len(consumers))

    return {
        "suppliers": suppliers,
        "consumers": consumers,
        "supplies": supplies,
        "demands": demands,
        "costs": costs,
        "dummy_row": dummy_row,
        "dummy_col": dummy_col,
    }


def solve_northwest(table):
    """Метод северо-западного угла (сохраняет ровно m + n - 1 базисных клеток)."""
    m, n = len(table["supplies"]), len(table["demands"])
    rem_s, rem_d = list(table["supplies"]), list(table["demands"])
    plan = [[0] * n for _ in range(m)]
    basis = []

    i, j = 0, 0
    while i < m and j < n:
        qty = min(rem_s[i], rem_d[j])
        plan[i][j] = qty
        basis.append((i, j))
        rem_s[i] -= qty
        rem_d[j] -= qty

        if i == m - 1 and j == n - 1:
            break
        # При одновременном обнулении сдвигаем только один индекс, сохраняя базисный 0
        if (rem_s[i] == 0 and i < m - 1) or j == n - 1:
            i += 1
        else:
            j += 1

    return _build_full_solution("Метод северо-западного угла", plan, basis, table)


def solve_least_cost(table):
    """Метод наименьших затрат (сохраняет m + n - 1 базисных клеток, фиктивные — в конце)."""
    m, n = len(table["supplies"]), len(table["demands"])
    rem_s, rem_d = list(table["supplies"]), list(table["demands"])
    costs = table["costs"]
    d_row, d_col = table["dummy_row"], table["dummy_col"]
    plan = [[0] * n for _ in range(m)]
    basis = []
    act_r, act_c = [True] * m, [True] * n
    rem_r, rem_c = m, n

    while rem_r > 0 and rem_c > 0:
        candidates = [
            (i == d_row or j == d_col, costs[i][j], -min(rem_s[i], rem_d[j]), i, j)
            for i in range(m) if act_r[i]
            for j in range(n) if act_c[j]
        ]
        _, _, _, bi, bj = min(candidates)
        qty = min(rem_s[bi], rem_d[bj])
        plan[bi][bj] = qty
        basis.append((bi, bj))
        rem_s[bi] -= qty
        rem_d[bj] -= qty

        # Вычёркиваем только одну линию на шаге, чтобы в базисе было m + n - 1 клеток
        if rem_r == 1 and rem_c == 1:
            rem_r = rem_c = 0
        elif (rem_s[bi] == 0 and rem_r > 1) or rem_c == 1:
            act_r[bi] = False
            rem_r -= 1
        else:
            act_c[bj] = False
            rem_c -= 1

    return _build_full_solution("Метод наименьших затрат", plan, basis, table)


def _compute_potentials(costs, basis, m, n):
    """Находит потенциалы u_i и v_j из системы u_i + v_j = c_ij по базисным клеткам."""
    r_adj, c_adj = [[] for _ in range(m)], [[] for _ in range(n)]
    for i, j in basis:
        r_adj[i].append(j)
        c_adj[j].append(i)

    u, v = [None] * m, [None] * n
    u[0] = 0
    q = deque([("r", 0)])
    while q:
        kind, idx = q.popleft()
        if kind == "r":
            for j in r_adj[idx]:
                if v[j] is None:
                    v[j] = costs[idx][j] - u[idx]
                    q.append(("c", j))
        else:
            for i in c_adj[idx]:
                if u[i] is None:
                    u[i] = costs[i][idx] - v[idx]
                    q.append(("r", i))
    return u, v


def _find_cycle(basis, start, m, n):
    """Находит цикл пересчёта для вводимой клетки start."""
    r_adj, c_adj = [[] for _ in range(m)], [[] for _ in range(n)]
    for i, j in basis:
        r_adj[i].append(j)
        c_adj[j].append(i)

    src, dst = ("c", start[1]), ("r", start[0])
    parent = {src: None}
    q = deque([src])
    while q:
        cur = q.popleft()
        if cur == dst:
            break
        nxts = [("r", i) for i in c_adj[cur[1]]] if cur[0] == "c" else [("c", j) for j in r_adj[cur[1]]]
        for nxt in nxts:
            if nxt not in parent:
                parent[nxt] = cur
                q.append(nxt)

    nodes, cur = [], dst
    while cur is not None:
        nodes.append(cur)
        cur = parent[cur]
    nodes.reverse()

    cycle = [start]
    for k in range(len(nodes) - 1):
        a, b = nodes[k], nodes[k + 1]
        cycle.append((a[1], b[1]) if a[0] == "r" else (b[1], a[1]))
    return cycle


def optimize_potentials(init_plan, init_basis, table):
    """Проверяет опорный план по методу потенциалов и доводит его до оптимума."""
    m, n = len(table["supplies"]), len(table["demands"])
    costs = table["costs"]
    plan = [row[:] for row in init_plan]
    basis = set(init_basis)
    iterations, stalled = 0, 0

    for _ in range(m * n * 10):
        u, v = _compute_potentials(costs, basis, m, n)
        pos = [
            (u[i] + v[j] - costs[i][j], i, j)
            for i in range(m) for j in range(n)
            if (i, j) not in basis and (u[i] + v[j] - costs[i][j]) > 0
        ]
        if not pos:
            break

        _, ei, ej = min(pos, key=lambda x: (x[1], x[2])) if stalled >= 4 else max(pos, key=lambda x: (x[0], -x[1], -x[2]))
        entering = (ei, ej)
        cycle = _find_cycle(basis, entering, m, n)
        minus_cells = cycle[1::2]
        theta = min(plan[r][c] for r, c in minus_cells)
        leaving = min((r, c) for r, c in minus_cells if plan[r][c] == theta)

        for k, (r, c) in enumerate(cycle):
            plan[r][c] += theta if k % 2 == 0 else -theta
        basis.remove(leaving)
        basis.add(entering)
        iterations += 1
        stalled = stalled + 1 if theta == 0 else 0

    u, v = _compute_potentials(costs, basis, m, n)
    return plan, sorted(basis), u, v, iterations


def _plan_summary(plan, basis, table):
    costs = table["costs"]
    m, n = len(plan), len(plan[0])
    total = sum(plan[i][j] * costs[i][j] for i in range(m) for j in range(n))
    routes, parts = [], []
    for i in range(m):
        for j in range(n):
            qty = plan[i][j]
            if qty > 0:
                c = costs[i][j]
                parts.append(f"{qty} × {c}")
                routes.append({
                    "from": table["suppliers"][i],
                    "to": table["consumers"][j],
                    "qty": qty,
                    "cost": c,
                    "subtotal": qty * c,
                    "is_dummy": (i == table["dummy_row"] or j == table["dummy_col"]),
                })
    return {
        "plan": plan,
        "basis": [list(cell) for cell in basis],
        "total_cost": total,
        "formula": " + ".join(parts) + f" = {total:,}".replace(",", " ") + " руб.",
        "routes": routes,
    }


def _build_full_solution(name, init_plan, init_basis, table):
    initial = _plan_summary(init_plan, init_basis, table)
    opt_plan, opt_basis, u, v, iters = optimize_potentials(init_plan, init_basis, table)
    optimal = _plan_summary(opt_plan, opt_basis, table)
    return {
        "name": name,
        "initial": initial,
        "optimal": optimal,
        "u": u,
        "v": v,
        "iterations": iters,
    }


def solve_all(task=TASK):
    table = prepare_balanced_table(task)
    return {
        "task": task,
        "table": table,
        "northwest": solve_northwest(table),
        "least_cost": solve_least_cost(table),
    }
