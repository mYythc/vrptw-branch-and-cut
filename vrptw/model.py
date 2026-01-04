from __future__ import annotations
from dataclasses import dataclass
from typing import Dict, Tuple, Optional, Any

import gurobipy as gp
from gurobipy import GRB

from .core.instance import Instance
from .core.distance import build_cost_time


@dataclass
class ModelParams:
    fixed_vehicle_cost: float = 0.0   # F：车辆启用固定成本
    overtime_penalty: float = 0.0     # P：回库超时罚金
    speed: float = 1.0
    time_limit: Optional[int] = None
    mip_gap: Optional[float] = None
    log_to_console: bool = True


@dataclass
class ModelArtifacts:
    model: gp.Model
    x: Dict[Tuple[int, int], gp.Var] # 弧变量，是否走弧(i,j)
    T: Dict[int, gp.Var] # 时间变量
    U: Dict[int, gp.Var] # 容量变量，到达 i 时已装载量
    r: Dict[int, gp.Var] # 回库时间变量
    o: Dict[int, gp.Var] # 超时变量
    cost: Any # 成本
    tau: Any # 时间


class VRPTWMIPBuilder:
    """
    VRPTW紧凑模型 + 两个改动：
    (A) 车辆启用固定成本：F * sum_j x_{0j} 仓库出发的车辆数 * 固定成本
    (B) 仓库回库截止时间软化：允许超时回库并罚 P * sum_i o_i 超时回库的车辆数 * 超时罚金
    """

    def __init__(self, instance: Instance, params: ModelParams):
        self.ins = instance # 实例
        self.params = params # 参数
        self.c, self.tau = build_cost_time(instance, speed=params.speed) # 构建成本和时间

    def build(self) -> ModelArtifacts:
        ins = self.ins
        p = self.params 

        m = gp.Model(f"VRPTW_{ins.name}") # 创建模型

        # 参数
        if not p.log_to_console:
            m.Params.OutputFlag = 0
        if p.time_limit is not None:
            m.Params.TimeLimit = p.time_limit
        if p.mip_gap is not None:
            m.Params.MIPGap = p.mip_gap

        V = ins.V 
        N = ins.N
        Q = ins.capacity
        K = ins.max_vehicles
        F = p.fixed_vehicle_cost
        P = p.overtime_penalty

        depot_due = ins.nodes[0].due # 仓库截止时间

        # 变量
        x: Dict[Tuple[int, int], gp.Var] = {} # 弧变量
        for i in V:
            for j in V:
                if i == j: # 如果i和j相同，则跳过
                    continue
                x[(i, j)] = m.addVar(vtype=GRB.BINARY, name=f"x[{i},{j}]") # 添加弧变量 

        T: Dict[int, gp.Var] = {i: m.addVar(lb=0.0, vtype=GRB.CONTINUOUS, name=f"T[{i}]") for i in V}
        U: Dict[int, gp.Var] = {i: m.addVar(lb=0.0, vtype=GRB.CONTINUOUS, name=f"U[{i}]") for i in V}

        # 回库时间与超时：只对客户定义
        r: Dict[int, gp.Var] = {i: m.addVar(lb=0.0, vtype=GRB.CONTINUOUS, name=f"r[{i}]") for i in N}
        o: Dict[int, gp.Var] = {i: m.addVar(lb=0.0, vtype=GRB.CONTINUOUS, name=f"o[{i}]") for i in N}

        m.update()

        # 目标：路程 + 用车固定成本 + 超时罚金
        travel_cost = gp.quicksum(self.c[i][j] * x[(i, j)] for i in V for j in V if i != j)
        vehicle_cost = F * gp.quicksum(x[(0, j)] for j in N)
        overtime_cost = P * gp.quicksum(o[i] for i in N)
        m.setObjective(travel_cost + vehicle_cost + overtime_cost, GRB.MINIMIZE)

        # 约束 (1)：每个客户出度=1 入度=1
        for i in N:
            m.addConstr(gp.quicksum(x[(i, j)] for j in V if j != i) == 1, name=f"out[{i}]")
            m.addConstr(gp.quicksum(x[(j, i)] for j in V if j != i) == 1, name=f"in[{i}]")

        # 约束 (2)：仓库出发/回库 与 车辆数上限
        m.addConstr(gp.quicksum(x[(0, j)] for j in N) == gp.quicksum(x[(i, 0)] for i in N), name="depot_flow")
        m.addConstr(gp.quicksum(x[(0, j)] for j in N) <= K, name="vehicle_limit")

        # 固定仓库时间为0（避免T[0]自由导致时间传播松弛怪异）
        m.addConstr(T[0] == 0.0, name="T_depot")

        # 约束 (3)：客户时间窗
        for i in N:
            ni = ins.nodes[i]
            m.addConstr(T[i] >= ni.ready, name=f"ready[{i}]")
            m.addConstr(T[i] <= ni.due, name=f"due[{i}]")

        # 约束 (4)：时间传播（i->j，j为客户）
        # Big-M 采用：M_ij = b_i + s_i + tau_ij - a_j 的非负版本
        for i in V:
            ni = ins.nodes[i]
            for j in N:
                if i == j:
                    continue
                nj = ins.nodes[j]
                Mij = (ni.due + ni.service + self.tau[i][j]) - nj.ready
                if Mij < 0:
                    Mij = 0.0
                m.addConstr(
                    T[j] >= T[i] + ni.service + self.tau[i][j] - Mij * (1 - x[(i, j)]),
                    name=f"timeprop[{i},{j}]"
                )

        # 约束 (5)：容量传播（MTZ-load）
        m.addConstr(U[0] == 0.0, name="U_depot")
        for i in N:
            di = ins.nodes[i].demand
            m.addConstr(U[i] >= di, name=f"U_lb[{i}]")
            m.addConstr(U[i] <= Q, name=f"U_ub[{i}]")

        for i in V:
            for j in N:
                if i == j:
                    continue
                dj = ins.nodes[j].demand
                m.addConstr(
                    U[j] >= U[i] + dj - Q * (1 - x[(i, j)]),
                    name=f"loadprop[{i},{j}]"
                )

        # 约束 (6)：回库时间与超时罚金线性化（改动B）
        for i in N:
            ni = ins.nodes[i]
            # 足够大的 Mret：b_i + s_i + tau_{i0}
            Mret = ni.due + ni.service + self.tau[i][0]
            m.addConstr(
                r[i] >= T[i] + ni.service + self.tau[i][0] - Mret * (1 - x[(i, 0)]),
                name=f"ret_time[{i}]"
            )
            m.addConstr(o[i] >= r[i] - depot_due, name=f"overtime_lb[{i}]")
            # o[i]>=0 已由变量下界保证

        return ModelArtifacts(model=m, x=x, T=T, U=U, r=r, o=o, cost=self.c, tau=self.tau)
