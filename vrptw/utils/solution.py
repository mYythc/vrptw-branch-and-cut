from __future__ import annotations
from typing import List, Tuple, Dict


def build_routes_from_arcs(arcs: List[Tuple[int, int]], depot: int = 0) -> List[List[int]]:
    """
    将弧集合转为若干条路线（整数解假设下：每客户入度=1出度=1）
    返回：每条路线的节点序列（含 depot 起止）
    """
    succ: Dict[int, int] = {i: j for (i, j) in arcs}

    # 找所有从 depot 出发的后继作为路线起点
    starts = [j for (i, j) in arcs if i == depot]

    routes: List[List[int]] = []
    for s in starts:
        route = [depot, s]
        cur = s
        # 直到回到 depot
        while True:
            nxt = succ.get(cur, None)
            if nxt is None:
                break
            route.append(nxt)
            if nxt == depot:
                break
            cur = nxt
            # 防御：避免异常死循环
            if len(route) > len(succ) + 5:
                break
        routes.append(route)

    return routes


def format_routes(routes: List[List[int]]) -> str:
    lines = []
    for k, r in enumerate(routes, 1):
        lines.append(f"Route {k}: " + " -> ".join(map(str, r)))
    return "\n".join(lines) if lines else "(no routes)"
