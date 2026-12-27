"use client";

import { Background, BackgroundVariant, ConnectionMode, Controls, ReactFlow, useReactFlow, type NodeMouseHandler } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { useEffect, useMemo } from "react";

import { FlowNodeView } from "@/components/workflows/flow-node";
import type { StepRow, WorkflowSummary } from "@/lib/api";
import { buildFlow, type FlowNode } from "@/lib/flow-layout";

const NODE_TYPES = { flow: FlowNodeView };
const FIT_PADDING = 0.15;
const FIT_DELAY_MS = 60;
const FIT_DURATION_MS = 200;

function RefitOnResize({ trigger }: { trigger: boolean }) {
  const { fitView } = useReactFlow();
  useEffect(() => {
    const timer = setTimeout(() => void fitView({ padding: FIT_PADDING, duration: FIT_DURATION_MS }), FIT_DELAY_MS);
    return () => clearTimeout(timer);
  }, [trigger, fitView]);
  return null;
}

type FlowCanvasProps = {
  workflow: WorkflowSummary;
  live: readonly StepRow[];
  selectedId: string | null;
  onSelect: (id: string) => void;
};

export function FlowCanvas({ workflow, live, selectedId, onSelect }: FlowCanvasProps) {
  const { nodes, edges } = useMemo(() => buildFlow(workflow, live, selectedId), [workflow, live, selectedId]);
  const click: NodeMouseHandler<FlowNode> = (_, node) => onSelect(node.id);

  return (
    <div className="h-full min-w-0 flex-1">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={NODE_TYPES}
        onNodeClick={click}
        connectionMode={ConnectionMode.Loose}
        nodesDraggable={false}
        nodesConnectable={false}
        elementsSelectable
        colorMode="dark"
        fitView
        fitViewOptions={{ padding: FIT_PADDING }}
        proOptions={{ hideAttribution: true }}
      >
        <Background variant={BackgroundVariant.Dots} gap={16} size={1} />
        <Controls showInteractive={false} />
        <RefitOnResize trigger={selectedId !== null} />
      </ReactFlow>
    </div>
  );
}
