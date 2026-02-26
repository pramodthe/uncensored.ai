import { useRef, useEffect, useState } from 'react';
import ForceGraph2D from 'react-force-graph-2d';
import { fetchKnowledgeGraph } from '../services/ai';

interface Node {
  id: string;
  group: number;
  val: number;
}

interface Link {
  source: string;
  target: string;
}

interface GraphData {
  nodes: Node[];
  links: Link[];
}

export function KnowledgeGraph({ query }: { query: string }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [dimensions, setDimensions] = useState({ width: 800, height: 400 });
  const [data, setData] = useState<GraphData>({ nodes: [], links: [] });

  useEffect(() => {
    // Try fetching real graph data from the backend; fall back to mock data
    fetchKnowledgeGraph("case_demo", 350)
      .then((graphData) => {
        if (graphData?.nodes?.length) {
          // Map backend nodes/links to force-graph format
          const nodes: Node[] = graphData.nodes.map((n: any, i: number) => ({
            id: n.id || n.label || `node_${i}`,
            group: n.labels?.includes("Entity") ? 2 : 1,
            val: n.size || 10,
          }));
          const nodeIds = new Set(nodes.map((n) => n.id));
          const links: Link[] = (graphData.links || graphData.edges || [])
            .filter((l: any) => nodeIds.has(l.source) && nodeIds.has(l.target))
            .map((l: any) => ({ source: l.source, target: l.target }));
          setData({ nodes, links });
        } else {
          setMockData(query);
        }
      })
      .catch(() => {
        setMockData(query);
      });
  }, [query]);

  function setMockData(q: string) {
    const nodes = [
      { id: q, group: 1, val: 20 },
      { id: "Concept A", group: 2, val: 10 },
      { id: "Concept B", group: 2, val: 10 },
      { id: "Concept C", group: 2, val: 10 },
      { id: "Detail 1", group: 3, val: 5 },
      { id: "Detail 2", group: 3, val: 5 },
      { id: "Detail 3", group: 3, val: 5 },
    ];
    const links = [
      { source: q, target: "Concept A" },
      { source: q, target: "Concept B" },
      { source: q, target: "Concept C" },
      { source: "Concept A", target: "Detail 1" },
      { source: "Concept B", target: "Detail 2" },
      { source: "Concept C", target: "Detail 3" },
      { source: "Concept A", target: "Concept B" },
    ];
    setData({ nodes, links });
  }

  useEffect(() => {
    if (containerRef.current) {
      setDimensions({
        width: containerRef.current.offsetWidth,
        height: 400
      });
    }
  }, []);

  return (
    <div ref={containerRef} className="w-full h-[400px] border border-gray-200 rounded-xl overflow-hidden bg-white shadow-sm my-6">
      <div className="p-3 border-b border-gray-100 bg-gray-50 flex items-center gap-2">
        <div className="w-2 h-2 rounded-full bg-purple-500"></div>
        <span className="text-xs font-semibold text-gray-600 uppercase tracking-wider">Knowledge Graph</span>
      </div>
      <ForceGraph2D
        width={dimensions.width}
        height={dimensions.height}
        graphData={data}
        nodeLabel="id"
        nodeColor={(node: any) => node.group === 1 ? '#4F46E5' : node.group === 2 ? '#9333EA' : '#CBD5E1'}
        linkColor={() => '#E2E8F0'}
        nodeRelSize={6}
        linkWidth={1.5}
        enableNodeDrag={false}
      />
    </div>
  );
}
