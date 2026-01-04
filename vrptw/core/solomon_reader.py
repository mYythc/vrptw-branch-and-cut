from __future__ import annotations
from typing import List, Optional, Tuple
from .instance import Node, Instance


class SolomonReader:
    """
    解析 Solomon VRPTW 文本文件：
    - VEHICLE 段：车辆数、容量
    - CUSTOMER 段：id x y demand ready due service
    """

    @staticmethod
    def read(path: str, name: Optional[str] = None, limit_customers: Optional[int] = None) -> Instance: 
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            raw_lines = [ln.rstrip("\n") for ln in f.readlines()] # 读取文件行

        lines = [ln.strip() for ln in raw_lines if ln.strip()] # 去除空行

        inst_name = name if name is not None else SolomonReader._infer_name(lines, path) # 实例名称
        max_vehicles, capacity = SolomonReader._parse_vehicle(lines) # 车辆数、容量
        raw_nodes = SolomonReader._parse_customers(lines) # 客户节点

        # depot 必须存在
        depot = [n for n in raw_nodes if n[0] == 0]
        if not depot:
            raise ValueError("未找到 depot(id=0)，请检查Solomon文件格式")

        # customers：按 orig_id 从小到大（Solomon通常就是 1..100）
        customers = [n for n in raw_nodes if n[0] != 0]
        customers.sort(key=lambda x: x[0])

        if limit_customers is not None: # 如果限制客户数，则截断客户数
            customers = customers[:limit_customers] # 截断客户数

        # 构造内部索引：0..m-1
        nodes: List[Node] = [] # 节点列表
        depot0 = depot[0] #  depot节点
        nodes.append(Node(
            idx=0, orig_id=depot0[0], x=depot0[1], y=depot0[2], # 仓库这个节点的索引、原始编号、x坐标、y坐标
            demand=depot0[3], ready=depot0[4], due=depot0[5], service=depot0[6] # 需求量、准备时间、截止时间、服务时间
        ))
        for k, c in enumerate(customers, start=1): # 客户节点
            nodes.append(Node(
                idx=k, orig_id=c[0], x=c[1], y=c[2], # 节点索引、原始编号、x坐标、y坐标
                demand=c[3], ready=c[4], due=c[5], service=c[6] # 需求量、准备时间、截止时间、服务时间
            ))

        return Instance(name=inst_name, nodes=nodes, capacity=capacity, max_vehicles=max_vehicles) # 返回实例

    @staticmethod
    def _infer_name(lines: List[str], path: str) -> str:
        # 许多Solomon文件第一行是实例名
        if lines and len(lines[0].split()) == 1 and any(ch.isalpha() for ch in lines[0]): # 如果第一行是实例名，则返回实例名
            return lines[0]
        return path.split("/")[-1] # 返回文件名

    @staticmethod
    def _parse_vehicle(lines: List[str]) -> Tuple[int, float]:
        # 在出现 "VEHICLE" 后的若干行中找到两个数字：number capacity 车辆数、容量
        for i, ln in enumerate(lines):
            if "VEHICLE" in ln.upper():
                for j in range(i + 1, min(i + 15, len(lines))):
                    parts = lines[j].split() # 把行分割成列表
                    nums = []
                    for p in parts:
                        if p.replace(".", "", 1).isdigit(): # 如果p是小数，则添加到nums列表  replace(".", "", 1) 把小数点替换为空字符串
                            nums.append(float(p)) 
                    if len(nums) >= 2:
                        return int(nums[0]), float(nums[1]) # 返回车辆数、容量  int(nums[0]) 车辆数 float(nums[1]) 容量 整数转整数，小数转浮点数
        raise ValueError("无法解析 VEHICLE 段：未找到车辆数与容量")

    @staticmethod
    def _parse_customers(lines: List[str]) -> List[Tuple[int, float, float, float, float, float, float]]:
        # 找到 CUSTOMER 标记
        start = None # 开始行
        for i, ln in enumerate(lines):
            if "CUSTOMER" in ln.upper():
                start = i # 开始行
                break
        if start is None: # 如果开始行不存在，则抛出异常
            raise ValueError("无法解析 CUSTOMER 段：未找到 CUSTOMER 标记")

        nodes = [] # 节点列表
        for ln in lines[start + 1:]:
            parts = ln.split() # 把行分割成列表
            if len(parts) < 7: # 如果列表长度小于7，则跳过
                continue
            if not parts[0].isdigit(): # 如果第一列不是数字，则跳过
                continue
            try:
                oid = int(parts[0]) # 原始编号
                x = float(parts[1]); y = float(parts[2])
                demand = float(parts[3]) # 需求量
                ready = float(parts[4]); due = float(parts[5]) # 准备时间、截止时间
                service = float(parts[6]) # 服务时间
            except Exception:
                continue
            nodes.append((oid, x, y, demand, ready, due, service))

        if not nodes:
            raise ValueError("CUSTOMER 段解析为空，请检查文件是否为标准Solomon格式")

        return nodes
