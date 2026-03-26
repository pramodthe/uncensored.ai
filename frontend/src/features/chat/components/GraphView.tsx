import { useEffect, useRef, useState } from 'react';
import ForceGraph2D from 'react-force-graph-2d';

interface Node {
  id: string;
  label: string;
  type: string;
}

interface Edge {
  source: string;
  target: string;
  relation: string;
}

interface GraphNodeRender extends Node {
  x: number;
  y: number;
}

interface GraphEdgeRender {
  source: GraphNodeRender | string;
  target: GraphNodeRender | string;
  relation: string;
}

interface GraphData {
  nodes: Node[];
  links: Edge[];
}

interface GraphViewProps {
  data: GraphData;
}

export function GraphView({ data }: GraphViewProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [dimensions, setDimensions] = useState({ width: 0, height: 0 });

  useEffect(() => {
    if (containerRef.current) {
      const { clientWidth, clientHeight } = containerRef.current;
      setDimensions({ width: clientWidth, height: clientHeight });
    }

    const handleResize = () => {
      if (containerRef.current) {
        setDimensions({
          width: containerRef.current.clientWidth,
          height: containerRef.current.clientHeight,
        });
      }
    };

    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  return (
    <div ref={containerRef} className="w-full h-full bg-card/50 rounded-2xl border border-border/50 overflow-hidden relative group">
      <div className="absolute top-4 left-4 z-10 flex flex-col gap-2">
        <div className="px-3 py-1.5 rounded-full bg-background/80 backdrop-blur-md border border-border/50 text-[10px] font-bold uppercase tracking-wider text-muted-foreground shadow-sm">
          Knowledge Graph Preview
        </div>
      </div>
      
      {dimensions.width > 0 && (
        <ForceGraph2D
          graphData={data as never}
          width={dimensions.width}
          height={dimensions.height}
          nodeLabel={(node: Node) => `${node.label} (${node.type})`}
          nodeColor={(node: Node) => {
            switch (node.type?.toLowerCase()) {
              case 'person': return '#3b82f6';
              case 'organization': return '#10b981';
              case 'concept': return '#f59e0b';
              case 'technology': return '#8b5cf6';
              default: return '#6366f1';
            }
          }}
          nodeRelSize={6}
          linkColor={() => '#94a3b8'}
          linkWidth={1.5}
          linkDirectionalParticles={2}
          linkDirectionalParticleSpeed={0.005}
          linkCanvasObjectMode={() => 'after'}
          linkCanvasObject={(link: GraphEdgeRender, ctx: CanvasRenderingContext2D) => {
            const MAX_FONT_SIZE = 4;

            const start = link.source;
            const end = link.target;

            if (typeof start !== 'object' || typeof end !== 'object') return;

            const textPos = {
              x: start.x + (end.x - start.x) / 2,
              y: start.y + (end.y - start.y) / 2
            };

            const relLink = { x: end.x - start.x, y: end.y - start.y };
            let textAngle = Math.atan2(relLink.y, relLink.x);
            if (textAngle > Math.PI / 2) textAngle -= Math.PI;
            if (textAngle < -Math.PI / 2) textAngle += Math.PI;

            const label = link.relation;
            ctx.font = `${MAX_FONT_SIZE}px Inter, sans-serif`;
            ctx.save();
            ctx.translate(textPos.x, textPos.y);
            ctx.rotate(textAngle);
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillStyle = '#64748b';
            ctx.fillText(label, 0, -2);
            ctx.restore();
          }}
          cooldownTicks={100}
        />
      )}
      
      <div className="absolute bottom-4 right-4 z-10 opacity-0 group-hover:opacity-100 transition-opacity">
        <div className="px-3 py-1.5 rounded-lg bg-background/80 backdrop-blur-md border border-border/50 text-xs text-muted-foreground">
          Drag to pan • Scroll to zoom
        </div>
      </div>
    </div>
  );
}
