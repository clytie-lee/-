# backend/main.py
import json
from pathlib import Path
from typing import List, Any, Dict

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# 读取图数据
DATA_PATH = Path(__file__).parent / "pine.graph.json"

with DATA_PATH.open("r", encoding="utf-8") as f:
    data = json.load(f)

NODES: List[Dict[str, Any]] = data["nodes"]
EDGES: List[Dict[str, Any]] = data["edges"]

# 节点索引
NODE_BY_ID: Dict[str, Dict[str, Any]] = {n["id"]: n for n in NODES}

# 邻接表：id -> list[edge]
ADJ: Dict[str, List[Dict[str, Any]]] = {}
for e in EDGES:
    src = e["source"]
    tgt = e["target"]
    ADJ.setdefault(src, []).append(e)
    ADJ.setdefault(tgt, []).append(e)


class GraphResponse(BaseModel):
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]


app = FastAPI()

# CORS 配置：允许前端 localhost 访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发阶段先放开，生产可以改成具体域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/search")
def search_nodes(q: str):
    """
    按 label 模糊搜索节点，返回最多 20 条
    """
    q = q.strip()
    if not q:
        return {"results": []}

    results = []
    for n in NODES:
        label = n.get("label", "") or ""
        if q in label:
            results.append({"id": n["id"], "label": label})
            if len(results) >= 20:
                break

    return {"results": results}


@app.get("/node/{node_id}", response_model=GraphResponse)
def get_node_neighbors(node_id: str):
    """
    查询某个节点的一跳邻居子图：
    - 中心节点
    - 与中心节点直接相连的邻居节点
    - 相关的边
    """
    if node_id not in NODE_BY_ID:
        raise HTTPException(status_code=404, detail="node not found")

    center = NODE_BY_ID[node_id]

    # 所有与 node_id 相连的边
    rel_edges = ADJ.get(node_id, [])

    neighbor_ids = set()
    for e in rel_edges:
        if e["source"] == node_id:
            neighbor_ids.add(e["target"])
        elif e["target"] == node_id:
            neighbor_ids.add(e["source"])

    nodes = [center] + [NODE_BY_ID[nid] for nid in neighbor_ids]

    return GraphResponse(nodes=nodes, edges=rel_edges)
