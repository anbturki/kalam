import { Handle, Position, type NodeProps } from "@xyflow/react";
import { ArrowLeftRight, BookMarked, Check, FileInput, Flag, ScanText, Search, Sparkles, SpellCheck, TriangleAlert, type LucideIcon } from "lucide-react";

import { Spinner } from "@/components/ui/spinner";
import { STEP_KIND, STEP_STATUS } from "@/lib/constants";
import { HANDLE, NODE_ROLE, type FlowNode, type FlowNodeData } from "@/lib/flow-layout";
import { cn } from "@/lib/utils";

const KIND_ICON: Record<string, LucideIcon> = {
  [STEP_KIND.LLM]: Sparkles,
  [STEP_KIND.FIND]: Search,
  [STEP_KIND.COVER]: ScanText,
  [STEP_KIND.DIRECTION]: ArrowLeftRight,
  [STEP_KIND.GLOSSARY]: BookMarked,
  [STEP_KIND.NORMALIZE]: SpellCheck,
  [NODE_ROLE.INPUTS]: FileInput,
  [NODE_ROLE.RESULT]: Flag,
};

const HANDLES = [
  [HANDLE.LEFT, Position.Left],
  [HANDLE.RIGHT, Position.Right],
  [HANDLE.TOP, Position.Top],
  [HANDLE.BOTTOM, Position.Bottom],
] as const;

function StatusMark({ status }: { status: FlowNodeData["status"] }) {
  if (status === STEP_STATUS.RUNNING) return <Spinner className="size-3 text-emerald-400" />;
  if (status === STEP_STATUS.FAILED) return <TriangleAlert className="size-3 text-red-400" />;
  if (status === STEP_STATUS.DONE) return <Check className="size-3 text-emerald-400" />;
  return <span className="size-2 rounded-full bg-zinc-600" />;
}

export function FlowNodeView({ data, selected }: NodeProps<FlowNode>) {
  const Icon = KIND_ICON[data.kind] ?? Sparkles;
  return (
    <div
      className={cn(
        "flex w-[190px] cursor-pointer items-center gap-2 border bg-zinc-950 px-3 py-2.5 font-mono text-sm text-zinc-100 transition-colors hover:border-zinc-300",
        selected ? "border-sky-400" : "border-zinc-500",
        data.status === STEP_STATUS.RUNNING && "border-emerald-400",
        data.status === STEP_STATUS.FAILED && "border-red-400",
      )}
    >
      <StatusMark status={data.status} />
      <Icon className="size-3.5 shrink-0 text-zinc-400" />
      <span className="truncate">{data.label}</span>
      {data.seconds === undefined ? null : <span className="ml-auto text-xs text-zinc-500 tabular-nums">{data.seconds}s</span>}
      {HANDLES.map(([id, position]) => (
        <Handle key={id} id={id} type="source" position={position} className="!size-1 !border-0 !bg-zinc-500" />
      ))}
    </div>
  );
}
