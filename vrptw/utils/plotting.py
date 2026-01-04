from __future__ import annotations
from typing import List, Optional

import matplotlib.pyplot as plt

from ..core.instance import Instance


def plot_routes(
    instance: Instance,
    routes: List[List[int]],
    save_path: Optional[str] = None,
    show: bool = False,
    use_orig_id: bool = True,
    title: Optional[str] = None,
):
    """
    画 VRPTW 路线图（2D 坐标）：
    - depot 用方形
    - customer 用圆点
    - 每条 route 画折线连接
    - 标注节点编号（可选：内部索引 or Solomon 原始 id）

    routes: 形如 [[0, a, b, 0], [0, c, d, 0], ...]，节点使用内部索引
    """

    nodes = instance.nodes
    xs = [n.x for n in nodes]
    ys = [n.y for n in nodes]

    fig = plt.figure()
    ax = plt.gca()

    # 画所有客户点
    # matplotlib 默认颜色即可，不显式指定
    ax.scatter(xs[1:], ys[1:], marker="o", label="Customers")

    # 画 depot
    ax.scatter([xs[0]], [ys[0]], marker="s", s=80, label="Depot")

    # 标注点编号
    for i in range(len(nodes)):
        label = str(nodes[i].orig_id) if use_orig_id else str(i)
        ax.annotate(label, (xs[i], ys[i]), textcoords="offset points", xytext=(3, 3), fontsize=8)

    # 画每条路线
    for k, route in enumerate(routes, start=1):
        if len(route) < 2:
            continue
        rx = [xs[i] for i in route]
        ry = [ys[i] for i in route]
        ax.plot(rx, ry, linewidth=1.5, label=f"Route {k}")

    ax.set_aspect("equal", adjustable="datalim")
    ax.set_xlabel("X")
    ax.set_ylabel("Y")

    if title is None:
        title = f"VRPTW Routes - {instance.name} (n={instance.n_customers})"
    ax.set_title(title)

    ax.legend(loc="best", fontsize=8)

    if save_path is not None:
        plt.tight_layout()
        plt.savefig(save_path, dpi=200)

    if show:
        plt.show()

    plt.close(fig)
