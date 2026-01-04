from __future__ import annotations
import argparse
import os

from vrptw.core.solomon_reader import SolomonReader # 读取Solomon实例文件
from vrptw.model import ModelParams, VRPTWMIPBuilder # 建模参数和模型构建
from vrptw.algorithm.branch_and_cut import BranchAndCutSolver # 分支定界求解
from vrptw.utils.solution import build_routes_from_arcs, format_routes # 构建路线和格式化输出
from vrptw.utils.plotting import plot_routes # 可视化路线


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=str, required=True, help="Solomon实例文件路径，如 data/C101.txt")
    ap.add_argument("--limit", type=int, default=None, help="截断客户数（不含仓库），如 25/50/100")

    ap.add_argument("--F", type=float, default=0.0, help="车辆启用固定成本（0 或 1000）")
    ap.add_argument("--P", type=float, default=0.0, help="回库超时罚金系数（0 或 1）")

    ap.add_argument("--time", type=int, default=300, help="Gurobi时间限制（秒）")
    ap.add_argument("--gap", type=float, default=0.01, help="MIPGap")
    ap.add_argument("--speed", type=float, default=1.0, help="行驶速度（默认1，则行驶时间=距离）")
    ap.add_argument("--quiet", action="store_true", help="关闭Gurobi控制台日志")

    ap.add_argument("--plot", action="store_true", help="是否保存路线可视化图片")
    ap.add_argument("--plot_path", type=str, default="routes.png", help="路线图保存路径")
    ap.add_argument("--show_plot", action="store_true", help="是否弹窗显示（有GUI时才建议）")
    ap.add_argument("--plot_use_orig_id", action="store_true", help="标注Solomon原始编号（默认内部索引）")

    return ap.parse_args()


def ensure_parent_dir(path: str): # 确保父目录存在
    parent = os.path.dirname(path) # 获取父目录
    if parent:
        os.makedirs(parent, exist_ok=True) # 创建父目录 


def main(): # 主函数
    args = parse_args() # 解析命令行参数

    # 1) 读实例
    ins = SolomonReader.read(args.data, limit_customers=args.limit) # 读取实例

    # 2) 建模参数
    params = ModelParams( # 建模参数
        fixed_vehicle_cost=args.F, # 车辆启用固定成本
        overtime_penalty=args.P, # 回库超时罚金 
        speed=args.speed, # 行驶速度 默认1，则行驶时间=距离
        time_limit=args.time, # 时间限制 秒
        mip_gap=args.gap, # MIPGap  
        log_to_console=(not args.quiet), # 是否关闭Gurobi控制   日志
    )

    # 3) 建模 + B&C 求解
    builder = VRPTWMIPBuilder(ins, params)  # 构建模型
    artifacts = builder.build() # 构建模型

    solver = BranchAndCutSolver(ins) # 分支定界求解
    res = solver.solve(artifacts) # 求解    

    # 4) 打印基本信息与结果
    print("\n========== 基本信息 ==========")
    print(f"实例: {ins.name}")
    print(f"客户数: {ins.n_customers}")
    print(f"容量Q: {ins.capacity}")
    print(f"车数上限K: {ins.max_vehicles}")

    print("\n========== 求解结果 ==========")
    print(f"状态码: {res.status}")
    print(f"解数量: {res.sol_count}")
    print(f"目标值: {res.obj}")
    print(f"用车数: {res.n_vehicles}")

    # 5) 若有解，提取路线、打印、可视化
    if res.sol_count and res.arcs:
        routes = build_routes_from_arcs(res.arcs, depot=0) # 构建路线

        print("\n========== 路线（内部索引） ==========")
        print(format_routes(routes)) # 格式化输出

        # 可选：输出原始客户编号（Solomon文件里的 id）
        print("\n========== 路线（Solomon原始编号） ==========")
        id_map = {i: ins.nodes[i].orig_id for i in range(len(ins.nodes))}
        routes_orig = [[id_map[i] for i in r] for r in routes] # 格式化输出
        print(format_routes(routes_orig))

        # 可视化（保存/弹窗）
        if args.plot and routes:
            ensure_parent_dir(args.plot_path) # 确保父目录存在
            plot_routes(
                instance=ins, # 实例
                routes=routes, # 路线
                save_path=args.plot_path, # 保存路径
                show=args.show_plot, # 是否弹窗显示
                use_orig_id=args.plot_use_orig_id, # 是否使用原始编号
                title=f"{ins.name} routes (obj={res.obj}, vehicles={res.n_vehicles})" # 标题 目标值和车辆数
            )
            print(f"\n[可视化] 路线图已保存到: {args.plot_path}") # 打印保存路径

    else:
        print("\n未获得可行解或未提取到弧（可能是时间限制太短/参数过紧/实例过大）。") # 打印未获得可行解或未提取到弧
        print("建议先试：--limit 10 或 15，并把 --time 调到 300-600。") # 打印建议先试


if __name__ == "__main__": # 主函数
    main() # 运行主函数
