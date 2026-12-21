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

"""Главная цель — подготовить таблицу к решению: перевести километры в рубли и сделать задачу закрытой"""
def prepare_balanced_table(task=TASK):
    """Переводит расстояния в тарифы (руб.) и балансирует задачу (избыток, дефицит или закрытая)."""
    rate = task["rate_per_km"] # цена перевозки за 1 км 
    costs = [[d * rate for d in row] for row in task["distances"]] # переводим матрицу расстояний в матрицу тарифов (расстояние * 10)
    supplies = list(task["supplies"]) # список запасов
    demands = list(task["demands"]) # список потребностей
    suppliers = list(task["suppliers"]) # названия поставщиков
    consumers = list(task["consumers"]) # названия потребителей

    diff = sum(supplies) - sum(demands) # разница между запасами и потребностями 
    dummy_row, dummy_col = None, None # создаём две переменные под индекс фиктивной строки или фиктивного столбца
    if diff > 0: # если запасов больше, чем потребностей — фиктивный потребитель
        dummy_col = len(consumers)
        consumers.append("Фиктивный завод")
        demands.append(diff) # добавляем разницу в фиктильный столбец 
        for row in costs: # проставляем затраты на перевозку нулями в фиктивных ячейках 
            row.append(0)
    elif diff < 0: # если потребностей больше, чем запасов — фиктивная строка 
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
    """Метод северо-западного угла (сохраняет ровно m + n - 1 базисных клеток)"""
    m, n = len(table["supplies"]), len(table["demands"]) # размеры таблицы (строки, столбцы)
    rem_s, rem_d = list(table["supplies"]), list(table["demands"]) # копии остатков запасов и потребностей 
    plan = [[0] * n for _ in range(m)] # пустая матрица плана m*n заполненная нулями 
    basis = [] 

    i, j = 0, 0 # начало пути левый верхний угол 
    while i < m and j < n:
        qty = min(rem_s[i], rem_d[j]) # берем мин(потребностей, запасов)
        plan[i][j] = qty # записываем это значение в план 
        basis.append((i, j)) # запоминаем эту клетку как базисную 
        rem_s[i] -= qty # уменьшаем остаток у поставщика 
        rem_d[j] -= qty # уменьшаем потребность у потребителя 

        if i == m - 1 and j == n - 1: # если дошли до самой правой нижней клетки - выход 
            break
        if (rem_s[i] == 0 and i < m - 1) or j == n - 1:
            i += 1 # шагаем вниз если у текущ лесосеки запас = 0, есть куда идти вниз, уперлись в последний столбец 
        else:
            j += 1 # иначе шаг вправо 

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
        r_adj[i].append(j) # в каких столбцах у каждой строки есть базисные клетки
        c_adj[j].append(i) # в каких строках у столбца есть базисные клетки

    u, v = [None] * m, [None] * n
    u[0] = 0 # первый потенциал 
    q = deque([("r", 0)]) # лежат строки и столбцы, чьи потенциалы мы уже нашли, но ещё не использовали
    while q:
        kind, idx = q.popleft()
        if kind == "r": # если достали строку 
            for j in r_adj[idx]: # берем все столбцы j, которые образуют базисные клетки с этой строкой idx
                if v[j] is None: # берем только тот, который мы еще не посчитали
                    v[j] = costs[idx][j] - u[idx] # считаем его 
                    q.append(("c", j)) # добавляем в конец списка в меткой С-столбец 
        else:
            for i in c_adj[idx]: # если из списка достали столбец -> перебираем все строки i, у которых есть базисная клетка
                if u[i] is None: # берем только те, которые мы не считали
                    u[i] = costs[i][idx] - v[idx] # считаем 
                    q.append(("r", i)) # добавляем в конец списка 
    return u, v


def _find_cycle(basis, start, m, n):
    """Находит цикл пересчёта для вводимой клетки start"""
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
