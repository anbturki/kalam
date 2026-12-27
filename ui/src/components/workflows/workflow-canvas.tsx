"use client";

import { useCallback, useState } from "react";

import { FlowCanvas } from "@/components/workflows/flow-canvas";
import { StepPanel, type StepConfig } from "@/components/workflows/step-panel";
import { useAsync } from "@/hooks/use-async";
import { api, type StepRow, type WorkflowSummary } from "@/lib/api";

type WorkflowCanvasProps = { workflow: WorkflowSummary; live?: readonly StepRow[]; result?: string | null };

function stepConfigs(definition: Record<string, unknown> | null): StepConfig[] {
  const steps = definition?.steps;
  return Array.isArray(steps) ? steps.filter((step): step is StepConfig => typeof step === "object" && step !== null) : [];
}

export function WorkflowCanvas({ workflow, live = [], result = null }: WorkflowCanvasProps) {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const load = useCallback(() => api.workflow(workflow.name), [workflow.name]);
  const definition = useAsync(`workflow:${workflow.name}`, load);

  return (
    <div className="flex aspect-[2/1] overflow-hidden rounded-xl border bg-zinc-950">
      <FlowCanvas workflow={workflow} live={live} selectedId={selectedId} onSelect={setSelectedId} />
      {selectedId ? (
        <StepPanel
          selectedId={selectedId}
          workflow={workflow}
          configs={stepConfigs(definition.data)}
          live={live}
          result={result}
          onClose={() => setSelectedId(null)}
        />
      ) : null}
    </div>
  );
}
