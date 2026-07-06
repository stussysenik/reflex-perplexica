import { useEffect, useRef } from "react";
import { Network } from "vis-network/standalone";
import { cn } from "../lib/cn.js";

export interface GraphNode {
  id: string;
  label: string;
  title?: string;
  group?: string;
  val?: number;
}

export interface GraphEdge {
  from: string;
  to: string;
  label?: string;
}

export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
}

export interface InteractiveGraphProps {
  data: GraphData;
  onNodeClick?: (nodeId: string) => void;
  className?: string;
}

export function InteractiveGraph({ data, onNodeClick, className }: InteractiveGraphProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const networkRef = useRef<Network | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    // Convert nodes to vis-network format
    const visNodes = data.nodes.map((node) => ({
      id: node.id,
      label: node.label,
      title: node.title || node.label,
      value: node.val || 1,
      shape: "dot",
      color: {
        background: "#0f62fe", // Carbon Blue 60
        border: "#002d9c", // Carbon Blue 80
        highlight: {
          background: "#78a9ff", // Carbon Blue 30
          border: "#0f62fe",
        },
      },
      font: {
        color: "#f4f4f4", // Light text for dark/sleek background compatibility
        face: "Inter, IBM Plex Sans, sans-serif",
        size: 14,
      },
    }));

    const visEdges = data.edges.map((edge) => ({
      from: edge.from,
      to: edge.to,
      label: edge.label,
      color: {
        color: "#393939", // Carbon Gray 80
        highlight: "#0f62fe",
      },
      width: 1,
    }));

    const options = {
      nodes: {
        scaling: {
          min: 10,
          max: 30,
        },
      },
      edges: {
        arrows: {
          to: { enabled: false },
        },
        smooth: {
          enabled: true,
          type: "continuous",
          roundness: 0.5,
        },
      },
      physics: {
        solver: "forceAtlas2Based",
        forceAtlas2Based: {
          gravitationalConstant: -50,
          centralGravity: 0.01,
          springLength: 100,
          springConstant: 0.08,
        },
      },
      interaction: {
        hover: true,
        tooltipDelay: 200,
      },
    };

    const network = new Network(
      containerRef.current,
      { nodes: visNodes, edges: visEdges },
      options
    );

    networkRef.current = network;

    network.on("click", (params) => {
      if (params.nodes && params.nodes.length > 0) {
        const clickedNodeId = String(params.nodes[0]);
        onNodeClick?.(clickedNodeId);
      }
    });

    return () => {
      if (networkRef.current) {
        networkRef.current.destroy();
        networkRef.current = null;
      }
    };
  }, [data, onNodeClick]);

  return (
    <div
      ref={containerRef}
      className={cn("w-full h-full min-h-[400px] bg-[#161616] rounded border border-[#393939]", className)}
      style={{ position: "relative" }}
    />
  );
}
