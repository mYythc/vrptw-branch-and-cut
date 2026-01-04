from __future__ import annotations
from dataclasses import dataclass
from typing import List


@dataclass(frozen=True) # 冻结数据类，不可变
class Node:
    """节点数据（内部索引由列表位置决定；orig_id为Solomon原始编号）"""
    # 节点数据包括内部索引、Solomon原始编号、x坐标、y坐标、需求量、准备时间、截止时间、服务时间
    idx: int       # 内部索引：0..m-1
    orig_id: int   # Solomon文件中的编号：0..100
    x: float
    y: float
    demand: float
    ready: float
    due: float
    service: float


@dataclass # 可变数据类
class Instance:
    name: str # 实例名称
    nodes: List[Node]  # nodes[0] is depot
    capacity: float # 容量
    max_vehicles: int # 最大车辆数

    @property # 客户数量
    def n_customers(self) -> int: # 客户数量
        return len(self.nodes) - 1  # 减去 depot

    @property # 所有节点
    def V(self) -> List[int]: # 所有节点
        return list(range(len(self.nodes))) # 0..m-1

    @property # 客户节点
    def N(self) -> List[int]: # 客户节点
        return list(range(1, len(self.nodes))) # 1..m-1 
