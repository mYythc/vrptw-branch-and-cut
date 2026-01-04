from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Tuple, Optional, List

import gurobipy as gp
from gurobipy import GRB

from ..core.instance import Instance
from ..model import ModelArtifacts
from .sec_separation import find_unreachable_components_from_depot


@dataclass
class SolveResult: 
    status: int
    sol_count: int
    obj: Optional[float]
    n_vehicles: Optional[int]
    arcs: List[Tuple[int, int]]


class BranchAndCutSolver:
    """
    标准 Branch-and-Cut：
    - 分支：交给 Gurobi
    - Cut：在 callback 中分离 SEC 并 cbLazy 添加
    """

    def __init__(self, instance: Instance):
        self.ins = instance

    def solve(self, art: ModelArtifacts) -> SolveResult: 
        m = art.model 
        x = art.x
        ins = self.ins
        n_nodes = len(ins.nodes)

        # 启用 LazyConstraints
        m.Params.LazyConstraints = 1

        # 在 model 上挂数据，供 callback 使用
        m._x = x
        m._n_nodes = n_nodes

        def callback(model: gp.Model, where: int):
            if where == GRB.Callback.MIPSOL: #回调只发生在找到一个整数可行解
                # 只取 x=1 的弧
                x_sol: Dict[Tuple[int, int], float] = {} #变量字典，放在model里
                for (i, j), var in model._x.items():
                    val = model.cbGetSolution(var) #读取整数解中变量var的值
                    if val > 0.5: #大于0.5就选中这个弧
                        x_sol[(i, j)] = val #添加到x_sol中

                comps = find_unreachable_components_from_depot(x_sol, model._n_nodes, depot=0) #用x_sol做邻接表，从depot做DFS/BFS找到所有可达节点
                # 剩下不可达的可乎集合会形成子环并且返回comps
                if not comps: #所有客户都从仓库可达，没有子环问题
                    return

                V = list(range(model._n_nodes)) #对每个不可达组件S添加SEC约束
                for S in comps:
                    S_set = set(S)
                    outside = [j for j in V if j not in S_set]
                    # SEC: sum_{i in S} sum_{j in V \ S} x_{ij} >= 1
                    expr = gp.quicksum(model._x[(i, j)] for i in S for j in outside if i != j)
                    model.cbLazy(expr >= 1) #在callback里加惰性约束，确保至少有一个弧从S到V\S

        m.optimize(callback)

        status = m.Status
        sol_count = m.SolCount

        if sol_count > 0:
            arcs = [(i, j) for (i, j), var in x.items() if var.X > 0.5]
            obj = m.ObjVal
            n_veh = int(round(sum(x[(0, j)].X for j in ins.N)))
            return SolveResult(status=status, sol_count=sol_count, obj=obj, n_vehicles=n_veh, arcs=arcs)

        return SolveResult(status=status, sol_count=sol_count, obj=None, n_vehicles=None, arcs=[])
