from __future__ import annotations
import math
from typing import List, Tuple
from .instance import Instance


def euclidean(ax: float, ay: float, bx: float, by: float) -> float: # 欧几里得距离
    return math.hypot(ax - bx, ay - by)


def build_cost_time(instance: Instance, speed: float = 1.0) -> Tuple[List[List[float]], List[List[float]]]: # 构建成本和时间
    """
    返回 (c_ij, tau_ij)，默认 tau_ij = c_ij / speed 
    """
    n = len(instance.nodes) # 节点数
    c = [[0.0] * n for _ in range(n)] # 成本矩阵，成本=距离
    t = [[0.0] * n for _ in range(n)] # 时间矩阵，时间=距离/速度
    for i in range(n): # 遍历所有节点
        ni = instance.nodes[i] # 当前节点
        for j in range(n): # 遍历所有节点
            if i == j: # 如果当前节点和目标节点相同，则跳过
                continue
            nj = instance.nodes[j] # 目标节点
            dist = euclidean(ni.x, ni.y, nj.x, nj.y) # 欧几里得距离
            c[i][j] = dist # 成本
            t[i][j] = dist / speed # 时间
    return c, t # 返回成本和时间
