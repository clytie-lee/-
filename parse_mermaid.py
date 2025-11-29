# -*- coding: utf-8 -*-
"""
使用方法：
    1. 将 Mermaid 图保存为文件，例如：graph.mmd
    2. 将本脚本保存为 parse_mermaid.py
    3. 在命令行运行：
        python parse_mermaid.py graph.mmd

输出：
    - triples.csv  : 三元组 (head_id, head_label, relation, tail_id, tail_label)
    - graph.json   : 图结构 {nodes: [...], edges: [...]}
"""

import sys
import re
import csv
import json
from pathlib import Path


# =========================
# 基础解析函数
# =========================

def parse_mermaid(lines):
    """
    解析 Mermaid graph TD 源码：
    - 节点：ID[Label]
    - 子图：subgraph XXX ... end
    - 带标签的边：A -- 关系 --> B
    - 无标签链：A --> B --> C
    - 虚线无标签边：A --- B
    """
    node_pattern = re.compile(r'^\s*([A-Za-z0-9_]+)\[(.+?)\]\s*$')
    # 带标签的有向边：A -- label --> B
    edge_pattern_labeled = re.compile(
        r'([A-Za-z0-9_]+)\s*--\s*([^>-]+?)\s*-->\s*([A-Za-z0-9_]+)'
    )
    # 虚线无标签边：A --- B
    edge_pattern_dashed = re.compile(
        r'([A-Za-z0-9_]+)\s*---\s*([A-Za-z0-9_]+)'
    )

    nodes = {}  # id -> {"label": ..., "group": ...}
    edges = []  # (head, relation, tail)

    current_group = None  # subgraph 名称
    in_subgraph = False

    for raw_line in lines:
        line = raw_line.strip()

        # 跳过空行和注释
        if not line or line.startswith("%%"):
            continue

        # 进入 subgraph
        if line.startswith("subgraph"):
            # e.g. "subgraph 宿主与易感性"
            parts = line.split(maxsplit=1)
            if len(parts) == 2:
                current_group = parts[1].strip()
            else:
                current_group = None
            in_subgraph = True
            continue

        # 结束 subgraph
        if line == "end":
            current_group = None
            in_subgraph = False
            continue

        # 解析节点：ID[Label]
        m_node = node_pattern.match(line)
        if m_node:
            node_id, raw_label = m_node.groups()
            # 去掉 <br/> 等换行标记
            label = raw_label.replace("<br/>", " ")
            nodes[node_id] = {
                "id": node_id,
                "label": label,
                "group": current_group,
            }
            continue

        # 先尝试解析带标签的边：A -- 关系 --> B
        m_edge_label = edge_pattern_labeled.search(line)
        if m_edge_label:
            head, relation, tail = m_edge_label.groups()
            edges.append((
                head.strip(),
                relation.strip(),
                tail.strip()
            ))
            # 已经解析为带标签边，则不再作为无标签链处理
            continue

        # 解析虚线无标签边：A --- B
        m_edge_dash = edge_pattern_dashed.search(line)
        if m_edge_dash:
            head, tail = m_edge_dash.groups()
            edges.append((
                head.strip(),
                "关联",   # 你可以改成自己的默认关系名
                tail.strip()
            ))
            continue

        # 解析无标签链式箭头：A --> B --> C
        if "-->" in line:
            # 示例：A1 --> A2 --> A3
            parts = line.split("-->")
            # 提取每一段中的 ID
            ids = []
            for part in parts:
                part = part.strip()
                m_id = re.match(r'^([A-Za-z0-9_]+)$', part)
                if m_id:
                    ids.append(m_id.group(1))

            # 相邻两两形成边
            for h, t in zip(ids, ids[1:]):
                edges.append((
                    h,
                    "流程",   # 默认关系名，可自行调整，如 "进展到" 等
                    t
                ))

    # 去重边
    unique_edges = []
    seen = set()
    for h, r, t in edges:
        key = (h, r, t)
        if key not in seen:
            seen.add(key)
            unique_edges.append((h, r, t))

    return nodes, unique_edges


def export_csv(nodes, edges, out_path):
    """
    输出三元组 CSV：
    head_id, head_label, relation, tail_id, tail_label
    """
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["head_id", "head_label", "relation", "tail_id", "tail_label"])
        for h, r, t in edges:
            head_label = nodes.get(h, {}).get("label", "")
            tail_label = nodes.get(t, {}).get("label", "")
            writer.writerow([h, head_label, r, t, tail_label])


def export_json(nodes, edges, out_path):
    """
    输出 JSON 图结构：
    {
      "nodes": [{id, label, group}, ...],
      "edges": [{source, target, relation}, ...]
    }
    """
    node_list = list(nodes.values())
    edge_list = [
        {"source": h, "target": t, "relation": r}
        for h, r, t in edges
    ]
    data = {"nodes": node_list, "edges": edge_list}
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    if len(sys.argv) < 2:
        print("用法: python parse_mermaid.py <mermaid_file>")
        sys.exit(1)

    mermaid_file = Path(sys.argv[1])
    if not mermaid_file.exists():
        print(f"文件不存在: {mermaid_file}")
        sys.exit(1)

    with mermaid_file.open("r", encoding="utf-8") as f:
        lines = f.readlines()

    nodes, edges = parse_mermaid(lines)

    # 输出文件
    csv_path = mermaid_file.with_suffix(".triples.csv")
    json_path = mermaid_file.with_suffix(".graph.json")

    export_csv(nodes, edges, csv_path)
    export_json(nodes, edges, json_path)

    print(f"解析完成：")
    print(f"  三元组 CSV: {csv_path}")
    print(f"  图 JSON   : {json_path}")
    print(f"  节点数量: {len(nodes)}, 边数量: {len(edges)}")


if __name__ == "__main__":
    main()
