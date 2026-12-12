"""Решатель транспортной задачи методом потенциалов (без сторонних библиотек)."""

from collections import deque
import time

EPS = 1e-9
METHODS = {
    "least_cost": "Метод минимального элемента",
    "northwest": "Северо-западный угол",
}


def balance_problem(supplies, demands, costs, supplier_names=None, consumer_names=None, dummy_cost=0.0):
    """Приводит открытую или закрытую задачу к сбалансированному виду."""
    m0, n0 = len(supplies), len(demands)
    if m0 == 0 or n0 == 0 or len(costs) != m0 or any(len(r) != n0 for r in costs):
        raise ValueError("Некорректные размеры таблицы.")

    sup = [float(x) for x in supplies]
    dem = [float(x) for x in demands]
    if any(x < 0 for x in sup) or any(x < 0 for x in dem):
        raise ValueError("Запасы и потребности не могут быть отрицательными.")

    s_names = list(supplier_names) if supplier_names and len(supplier_names) == m0 else [f"Поставщик {i+1}" for i in range(m0)]
    c_names = list(consumer_names) if consumer_names and len(consumer_names) == n0 else [f"Потребитель {j+1}" for j in range(n0)]

    orig_costs = [[None if c is None else float(c) for c in row] for row in costs]
    forbidden = [[c is None for c in row] for row in costs]
    sum_s, sum_d = sum(sup), sum(dem)
    diff = sum_s - sum_d
    d_val = max(0.0, float(dummy_cost))

    balance_type, dummy_row, dummy_col = "closed", None, None
    if diff > EPS:
        balance_type, dummy_col = "excess_supply", n0
        dem.append(diff)
        c_names.append("Фиктивный потр.")
        for i in range(m0):
            orig_costs[i].append(d_val)
            forbidden[i].append(False)
    elif diff < -EPS:
        balance_type, dummy_row = "excess_demand", m0
        sup.append(-diff)
        s_names.append("Фиктивный пост.")
        orig_costs.append([d_val] * n0)
        forbidden.append([False] * n0)

    m, n = len(sup), len(dem)
    finite = [abs(orig_costs[i][j]) for i in range(m) for j in range(n) if not forbidden[i][j]]
    big_m = max(1e6, (max(finite, default=1.0) + 1.0) * 1e5)
    work_costs = [[big_m if forbidden[i][j] else orig_costs[i][j] for j in range(n)] for i in range(m)]

    return {
        "m": m, "n": n, "supplies": sup, "demands": dem,
        "supplier_names": s_names, "consumer_names": c_names,
        "orig_costs": orig_costs, "costs": work_costs, "forbidden": forbidden,
        "balance_type": balance_type, "dummy_row": dummy_row, "dummy_col": dummy_col,
        "dummy_cost": d_val, "total_supply_orig": sum_s, "total_demand_orig": sum_d,
    }


def build_initial_plan(sys_data, method="least_cost"):
    """Строит начальный опорный план с базисом из m + n - 1 клеток."""
    m, n, costs = sys_data["m"], sys_data["n"], sys_data["costs"]
    rem_s, rem_d = list(sys_data["supplies"]), list(sys_data["demands"])
    plan = [[0.0] * n for _ in range(m)]
    basis = []
    act_r, act_c = [True] * m, [True] * n
    rem_r, rem_c = m, n

    while rem_r > 0 and rem_c > 0:
        if method == "northwest":
            i = next(r for r in range(m) if act_r[r])
            j = next(c for c in range(n) if act_c[c])
        else:
            # Метод минимального элемента (при равенстве тарифов берём больший объём)
            i, j = min(
                ((r, c) for r in range(m) if act_r[r] for c in range(n) if act_c[c]),
                key=lambda rc: (costs[rc[0]][rc[1]], -min(rem_s[rc[0]], rem_d[rc[1]]), rc[0], rc[1]),
            )

        qty = min(rem_s[i], rem_d[j])
        plan[i][j] = qty
        basis.append((i, j))
        rem_s[i] = max(0.0, rem_s[i] - qty)
        rem_d[j] = max(0.0, rem_d[j] - qty)

        # Вычёркиваем только одну линию при вырождении, чтобы сохранить связность базиса
        if rem_r == 1 and rem_c == 1:
            act_r[i] = act_c[j] = False
            rem_r, rem_c = 0, 0
        elif (rem_s[i] <= rem_d[j] + EPS and rem_r > 1) or rem_c == 1:
            act_r[i] = False
            rem_r -= 1
        else:
            act_c[j] = False
            rem_c -= 1

    return plan, basis


def compute_potentials(costs, basis, m, n):
    """Находит потенциалы u_i и v_j по системе u_i + v_j = C_ij."""
    r_adj, c_adj = [[] for _ in range(m)], [[] for _ in range(n)]
    for i, j in basis:
        r_adj[i].append(j)
        c_adj[j].append(i)

    u, v = [None] * m, [None] * n
    u[0] = 0.0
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
    return [0.0 if x is None else x for x in u], [0.0 if x is None else x for x in v]


def find_cycle(basis, start, m, n):
    """Поиск единственного цикла пересчёта (BFS по базисным клеткам)."""
    r_adj, c_adj = [[] for _ in range(m)], [[] for _ in range(n)]
    for i, j in basis:
        r_adj[i].append(j)
        c_adj[j].append(i)

    si, sj = start
    src, dst = ("c", sj), ("r", si)
    parent = {src: None}
    q = deque([src])
    while q:
        cur = q.popleft()
        if cur == dst:
            break
        kind, idx = cur
        nxts = [("r", i) for i in c_adj[idx]] if kind == "c" else [("c", j) for j in r_adj[idx]]
        for nxt in nxts:
            if nxt not in parent:
                parent[nxt] = cur
                q.append(nxt)

    nodes = []
    cur = dst
    while cur is not None:
        nodes.append(cur)
        cur = parent[cur]
    nodes.reverse()

    cycle = [start]
    for k in range(len(nodes) - 1):
        a, b = nodes[k], nodes[k + 1]
        cycle.append((a[1], b[1]) if a[0] == "r" else (b[1], a[1]))
    return cycle


def _total_cost(plan, sys_data):
    return sum(
        plan[i][j] * sys_data["orig_costs"][i][j]
        for i in range(sys_data["m"])
        for j in range(sys_data["n"])
        if not sys_data["forbidden"][i][j]
    )


def _run_modi(sys_data, method, record_steps=True):
    """Итерации метода потенциалов от начального плана до оптимального."""
    t0 = time.perf_counter()
    m, n, costs = sys_data["m"], sys_data["n"], sys_data["costs"]
    plan, basis_list = build_initial_plan(sys_data, method)
    basis = set(basis_list)
    init_cost = _total_cost(plan, sys_data)

    steps, stalled, iters = [], 0, 0
    save_steps = record_steps and (m * n <= 225)

    for it in range(max(200, m * n * 4)):
        u, v = compute_potentials(costs, basis, m, n)
        deltas = [[None if (i, j) in basis else (u[i] + v[j] - costs[i][j]) for j in range(n)] for i in range(m)]
        pos = [(deltas[i][j], i, j) for i in range(m) for j in range(n) if deltas[i][j] is not None and deltas[i][j] > EPS]

        if not pos:
            if save_steps:
                steps.append({
                    "step": it, "u": u, "v": v, "deltas": deltas, "cycle": [], "entering": None, "theta": None,
                    "plan": [r[:] for r in plan], "basis": [list(c) for c in sorted(basis)],
                    "cost": round(_total_cost(plan, sys_data), 6),
                    "title": f"Шаг {it}: Оптимальный план найден" if it > 0 else "Шаг 0: Начальный план уже оптимален",
                    "description": "Все оценки свободных клеток Δ_ij ≤ 0.",
                })
            break

        _, ei, ej = min(pos, key=lambda x: (x[1], x[2])) if stalled >= 4 else max(pos, key=lambda x: (x[0], -x[1], -x[2]))
        entering = (ei, ej)
        cycle = find_cycle(basis, entering, m, n)
        minus = cycle[1::2]
        theta = min(plan[r][c] for r, c in minus)
        leaving = min((r, c) for r, c in minus if plan[r][c] <= theta + EPS)

        if save_steps:
            steps.append({
                "step": it, "u": u, "v": v, "deltas": deltas,
                "cycle": [list(c) for c in cycle], "entering": list(entering), "theta": theta,
                "plan": [r[:] for r in plan], "basis": [list(c) for c in sorted(basis)],
                "cost": round(_total_cost(plan, sys_data), 6),
                "title": f"Шаг {it}: {'Начальный план' if it == 0 else f'Итерация {it}'}",
                "description": f"Входит ({ei+1},{ej+1}), Δ={deltas[ei][ej]:.2f}; θ={theta:g}, выходит ({leaving[0]+1},{leaving[1]+1}).",
            })

        for k, (r, c) in enumerate(cycle):
            plan[r][c] += theta if k % 2 == 0 else -theta
            if abs(plan[r][c]) < 1e-10:
                plan[r][c] = 0.0
        basis.remove(leaving)
        basis.add(entering)
        iters += 1
        stalled = stalled + 1 if theta <= EPS else 0

    u, v = compute_potentials(costs, basis, m, n)
    deltas = [[None if (i, j) in basis else (u[i] + v[j] - costs[i][j]) for j in range(n)] for i in range(m)]
    feasible = not any(sys_data["forbidden"][i][j] and plan[i][j] > 1e-6 for i in range(m) for j in range(n))
    return {
        "plan": plan, "basis": basis, "u": u, "v": v, "deltas": deltas, "steps": steps,
        "initial_cost": round(init_cost, 6),
        "optimal_cost": round(_total_cost(plan, sys_data), 6) if feasible else None,
        "iterations": iters, "time_ms": round((time.perf_counter() - t0) * 1000.0, 3), "feasible": feasible,
    }


def _find_alternative(sys_data, res):
    """Проверяет критерий альтернативного оптимума (Δ_ij = 0, θ > 0) и строит 2-й план."""
    if not res["feasible"]:
        return None, "Задача неразрешима — альтернативные планы не строятся."

    for i in range(sys_data["m"]):
        for j in range(sys_data["n"]):
            d = res["deltas"][i][j]
            if d is not None and not sys_data["forbidden"][i][j] and abs(d) <= 1e-7:
                cycle = find_cycle(res["basis"], (i, j), sys_data["m"], sys_data["n"])
                theta = min(res["plan"][r][c] for r, c in cycle[1::2])
                if theta > 1e-7:
                    alt = [r[:] for r in res["plan"]]
                    for k, (r, c) in enumerate(cycle):
                        alt[r][c] += theta if k % 2 == 0 else -theta
                        if abs(alt[r][c]) < 1e-10:
                            alt[r][c] = 0.0
                    return {"plan": alt}, (
                        f"Критерий выполнен: клетка ({i+1}, {j+1}) имеет Δ = 0 и сдвиг θ = {theta:g}. "
                        f"Найден альтернативный оптимальный план с итогом {res['optimal_cost']:g}."
                    )
    return None, "Критерий не выполнен: для всех свободных допустимых клеток Δ_ij < 0 (или θ = 0). План единственен."


def solve_transport(supplies, demands, costs, method="least_cost", dummy_cost=0.0, supplier_names=None, consumer_names=None, compare_methods=True):
    """Полное решение транспортной задачи методом потенциалов."""
    method = method if method in METHODS else "least_cost"
    sys_data = balance_problem(supplies, demands, costs, supplier_names, consumer_names, dummy_cost)
    res = _run_modi(sys_data, method, record_steps=True)
    alt, alt_msg = _find_alternative(sys_data, res)

    comparison = []
    if compare_methods:
        for key, label in METHODS.items():
            c_res = res if key == method else _run_modi(sys_data, key, record_steps=False)
            comparison.append({
                "method": key, "label": label,
                "initial_cost": c_res["initial_cost"], "optimal_cost": c_res["optimal_cost"],
                "iterations": c_res["iterations"], "time_ms": c_res["time_ms"],
            })

    routes = []
    if res["feasible"]:
        for i in range(sys_data["m"]):
            for j in range(sys_data["n"]):
                qty = res["plan"][i][j]
                if qty > 1e-7:
                    c_val = sys_data["orig_costs"][i][j]
                    routes.append({
                        "from": sys_data["supplier_names"][i], "to": sys_data["consumer_names"][j],
                        "qty": round(qty, 4), "cost": c_val, "subtotal": round(qty * c_val, 4),
                        "is_dummy": (i == sys_data["dummy_row"] or j == sys_data["dummy_col"]),
                    })

    return {
        "feasible": res["feasible"],
        "status": "Оптимальное решение найдено методом потенциалов." if res["feasible"] else "Задача неразрешима из-за запрещённых маршрутов.",
        "method": method, "method_label": METHODS[method], "system": sys_data,
        "initial_cost": res["initial_cost"], "optimal_cost": res["optimal_cost"],
        "iterations": res["iterations"], "time_ms": res["time_ms"],
        "plan": res["plan"], "basis": [list(c) for c in sorted(res["basis"])],
        "steps": res["steps"], "routes": routes,
        "has_alternative": alt is not None, "alternative": alt, "alternative_message": alt_msg,
        "comparison": comparison,
    }
