// frontend/src/App.jsx
import { useState, useRef, useEffect } from "react";
import ReactECharts from "echarts-for-react";

// 优先使用 env（Vite），否则回退到 localhost（避免出现 ":8000" 这种无主机的地址）
const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

function App() {
  const chartRef = useRef(null);
  const [query, setQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] });
  const [loadingSearch, setLoadingSearch] = useState(false);
  const [loadingGraph, setLoadingGraph] = useState(false);
  const [error, setError] = useState("");

  // 调用 /search 接口
  const handleSearch = async (e) => {
    e.preventDefault();
    setError("");
    setLoadingSearch(true);
    try {
      const url = `${API_BASE}/search?q=${encodeURIComponent(query)}`;
      console.log("请求 URL:", url);
      const res = await fetch(url, { method: "GET" });
      if (!res.ok) {
        const text = await res.text().catch(() => "");
        throw new Error(`HTTP ${res.status} ${res.statusText} ${text}`);
      }
      const data = await res.json();
      setSearchResults(data.results || []);
    } catch (err) {
      console.error("搜索失败:", err);
      setError(err.message || "请求失败");
    } finally {
      setLoadingSearch(false);
    }
  };

  // 调用 /node/{id} 接口
  const handleSelectNode = async (nodeId) => {
    setError("");
    setLoadingGraph(true);
    try {
      const url = `${API_BASE}/node/${encodeURIComponent(nodeId)}`;
      console.log("请求 URL:", url);
      const res = await fetch(url, { method: "GET" });
      if (!res.ok) {
        const text = await res.text().catch(() => "");
        throw new Error(`HTTP ${res.status} ${res.statusText} ${text}`);
      }
      const data = await res.json();
      setGraphData({ nodes: data.nodes || [], edges: data.edges || [] });
    } catch (err) {
      console.error("加载子图失败:", err);
      setError(err.message || "请求失败");
    } finally {
      setLoadingGraph(false);
    }
  };

  // 将后端返回的 nodes/edges 转成 ECharts 需要的格式
  const buildChartOption = () => {
    const { nodes, edges } = graphData;

    const echartsNodes = nodes.map((n) => ({
      id: n.id,
      name: n.label || n.id,
      // 用 group 做分类；如果没有 group，就归为“其他”
      category: n.group || "default",
      symbolSize: n.id === nodes[0]?.id ? 60 : 40, // 中心节点大一点
    }));

    const echartsEdges = edges.map((e) => ({
      source: e.source,
      target: e.target,
      label: {
        show: true,
        formatter: e.relation || "", // relation 在 graph.json 里
      },
      lineStyle: {
        curveness: 0.1,
      },
    }));

    // 分类列表（用于 legend）
    const categoriesMap = {};
    echartsNodes.forEach((n) => {
      const cat = n.category || "default";
      if (!categoriesMap[cat]) {
        categoriesMap[cat] = { name: cat };
      }
    });
    const categories = Object.values(categoriesMap);

    return {
      tooltip: {
        show: true,
        formatter: (params) => {
          if (params.dataType === "node") {
            return params.data.name;
          } else if (params.dataType === "edge") {
            return params.data.label?.formatter || "";
          }
          return "";
        },
      },
      legend: [
        {
          data: categories.map((c) => c.name),
        },
      ],
      series: [
        {
          type: "graph",
          layout: "force",
          roam: true,
          draggable: true,
          data: echartsNodes,          
          links: echartsEdges,
          categories,
          label: {
            show: true,
            position: "right",
          },
          edgeLabel: {
            show: true,
            formatter: (param) => param.data.label?.formatter || "",
          },
          force: {
            repulsion: 200,
            edgeLength: 120,
          },
        },
      ],
    };
  };

  useEffect(() => {
    // 数据变更后确保 echarts 自适应容器
    const chart =
      chartRef.current && chartRef.current.getEchartsInstance
        ? chartRef.current.getEchartsInstance()
        : null;
    if (chart) {
      setTimeout(() => chart.resize(), 50);
    }
  }, [graphData]);

  return (
    <div className="app-root">
      {/* 顶部可放 header（如果不需要可留空），下面 main 占满剩余高度 */}
      <header style={{ padding: 12 }}>
        <h1 style={{ margin: 0 }}>知识图谱</h1>
      </header>
      {/* 主内容区：左右两栏，flex:1 才能占满剩余页面高度 */}
      <main style={{ display: "flex", flex: 1, minHeight: 0 }}>
        {/* 左侧：搜索 + 结果 */}
        <div
          style={{
            width: 320,
            padding: 16,
            borderRight: "1px solid #ddd",
            boxSizing: "border-box",
            display: "flex",
            flexDirection: "column",
            minHeight: 0, // 允许内部滚动
          }}
        >
          <h2>知识图谱查询</h2>
          <form onSubmit={handleSearch} style={{ marginBottom: "12px" }}>
            <input
              type="text"
              placeholder="请输入关键字，如：松材线虫病"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              style={{ width: "100%", padding: "8px", boxSizing: "border-box" }}
            />
            <button
              type="submit"
              style={{ marginTop: "8px", width: "100%", padding: "8px" }}
              disabled={loadingSearch}
            >
              {loadingSearch ? "搜索中..." : "搜索"}
            </button>
          </form>

          {error && (
            <div style={{ color: "red", marginBottom: "8px" }}>{error}</div>
          )}

          <div style={{ display: "flex", flexDirection: "column", flex: 1, minHeight: 0 }}>
            <h3>搜索结果</h3>
            {searchResults.length === 0 && <div>暂无结果</div>}
            <ul style={{ listStyle: "none", padding: 0, margin: 0, flex: 1, overflowY: "auto" }}>
              {searchResults.map((item) => (
                <li
                  key={item.id}
                  style={{
                    padding: "6px 4px",
                    borderBottom: "1px solid #eee",
                    cursor: "pointer",
                  }}
                  onClick={() => handleSelectNode(item.id)}
                >
                  <div style={{ fontWeight: "bold" }}>{item.label}</div>
                  <div style={{ fontSize: "12px", color: "#666" }}>
                    ID: {item.id}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </div>
        {/* 右侧：图谱展示 */}
        <div style={{ flex: 3, padding: 16, minWidth: 420, minHeight: 0, height: "100%" }}>
          <h2>关联子图</h2>
          {loadingGraph && <div>加载子图中...</div>}
          {!loadingGraph && graphData.nodes.length === 0 && (
            <div>请选择左侧一个节点查看其关联关系</div>
          )}
          {graphData.nodes.length > 0 && (
            <ReactECharts
              ref={chartRef}
              option={buildChartOption()}
              style={{ height: "100%", width: "100%" }}
              onChartReady={(chart) => setTimeout(() => chart.resize(), 50)}
            />
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
