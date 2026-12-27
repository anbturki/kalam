import type { Edge, Node } from "@xyflow/react";

import type { StepRow, WorkflowSummary } from "@/lib/api";
import { STEP_STATUS } from "@/lib/constants";

export const NODE_ROLE = { INPUTS: "inputs", STEP: "step", RESULT: "result" } as const;
export type NodeRole = (typeof NODE_ROLE)[keyof typeof NODE_ROLE];

export const HANDLE = { LEFT: "l", RIGHT: "r", TOP: "t", BOTTOM: "b" } as const;

export type FlowNodeData = {
  role: NodeRole;
  label: string;
  kind: string;
  status: StepRow["status"] | undefined;
  seconds: number | undefined;
  [key: string]: unknown;
};

export type FlowNode = Node<FlowNodeData, "flow">;

const COLUMNS = 4;
const NODE_WIDTH = 190;
const COLUMN_GAP = 80;
const ROW_HEIGHT = 110;

type Entry = { id: string; role: NodeRole; label: string; kind: string };

function entries(workflow: WorkflowSummary): Entry[] {
  return [
    { id: NODE_ROLE.INPUTS, role: NODE_ROLE.INPUTS, label: "Inputs", kind: NODE_ROLE.INPUTS },
    ...workflow.steps.map((step) => ({ id: step.id, role: NODE_ROLE.STEP, label: step.id, kind: step.kind })),
    { id: NODE_ROLE.RESULT, role: NODE_ROLE.RESULT, label: "Result", kind: NODE_ROLE.RESULT },
  ];
}

function position(index: number): { x: number; y: number } {
  const row = Math.floor(index / COLUMNS);
  const offset = index % COLUMNS;
  const column = row % 2 === 0 ? offset : COLUMNS - 1 - offset;
  return { x: column * (NODE_WIDTH + COLUMN_GAP), y: row * ROW_HEIGHT };
}

function link(from: number, to: number, ids: string[]): Edge {
  const sameRow = Math.floor(from / COLUMNS) === Math.floor(to / COLUMNS);
  const leftToRight = Math.floor(from / COLUMNS) % 2 === 0;
  const sourceHandle = sameRow ? (leftToRight ? HANDLE.RIGHT : HANDLE.LEFT) : HANDLE.BOTTOM;
  const targetHandle = sameRow ? (leftToRight ? HANDLE.LEFT : HANDLE.RIGHT) : HANDLE.TOP;
  return { id: `${ids[from]}-${ids[to]}`, source: ids[from] ?? "", target: ids[to] ?? "", sourceHandle, targetHandle, type: "smoothstep" };
}

export function buildFlow(
  workflow: WorkflowSummary,
  live: readonly StepRow[],
  selectedId: string | null,
): { nodes: FlowNode[]; edges: Edge[] } {
  const byId = new Map(live.map((step) => [step.step_id, step]));
  const all = entries(workflow);
  const ids = all.map((entry) => entry.id);
  const nodes = all.map<FlowNode>((entry, index) => ({
    id: entry.id,
    type: "flow",
    position: position(index),
    selected: entry.id === selectedId,
    draggable: false,
    data: {
      role: entry.role,
      label: entry.label,
      kind: entry.kind,
      status: byId.get(entry.id)?.status,
      seconds: byId.get(entry.id)?.seconds,
    },
  }));
  const edges = ids.slice(1).map((_, index) => link(index, index + 1, ids));
  return { nodes, edges };
}

export function isFinishedStatus(status: StepRow["status"] | undefined): boolean {
  return status === STEP_STATUS.DONE;
}
