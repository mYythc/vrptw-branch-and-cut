from __future__ import annotations
from typing import Dict, Tuple, List, Set


def find_unreachable_components_from_depot(
    x_sol: Dict[Tuple[int, int], float],
    n_nodes: int,
    depot: int = 0
) -> List[List[int]]:
    """
    基于当前整数解（x=1的弧）：
    1) 从 depot 做可达性搜索
    2) 找出所有不可达的客户节点集合（每个集合对应一个子环/子组件）
    返回：若干个客户集合（不含depot）
    """
    adj = {i: [] for i in range(n_nodes)}
    for (i, j), val in x_sol.items():
        if val > 0.5:
            adj[i].append(j)

    # BFS/DFS from depot
    reachable: Set[int] = set()
    stack = [depot]
    while stack:
        u = stack.pop()
        if u in reachable:
            continue
        reachable.add(u)
        for v in adj.get(u, []):
            if v not in reachable:
                stack.append(v)

    # 找不可达客户
    remaining = set(range(1, n_nodes)) - reachable
    components: List[List[int]] = []

    # 在剩余子图中按可达关系提取组件（用栈）
    while remaining:
        start = next(iter(remaining))
        comp = []
        stack = [start]
        while stack:
            u = stack.pop()
            if u not in remaining:
                continue
            remaining.remove(u)
            comp.append(u)
            for v in adj.get(u, []):
                if v in remaining:
                    stack.append(v)
        if comp:
            components.append(comp)

    return components
