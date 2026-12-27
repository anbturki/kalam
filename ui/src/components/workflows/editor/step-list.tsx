import { DragDropProvider } from "@dnd-kit/react";
import { isSortable, useSortable } from "@dnd-kit/react/sortable";
import { ArrowDown, ArrowUp, GripVertical, Trash2 } from "lucide-react";
import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { STEP_KIND } from "@/lib/constants";
import { KIND_ICON } from "@/lib/step-kinds";
import { STEP_KIND_LABEL, type StepDef, type StepKind } from "@/lib/workflow-definition";
import { cn } from "@/lib/utils";

const KINDS = Object.values(STEP_KIND);

type StepListProps = {
  steps: readonly StepDef[];
  selected: number;
  onSelect: (index: number) => void;
  onMove: (from: number, to: number) => void;
  onRemove: (index: number) => void;
  onAdd: (kind: StepKind) => void;
};

type RowProps = {
  step: StepDef;
  index: number;
  count: number;
  selected: boolean;
  onSelect: (index: number) => void;
  onMove: (from: number, to: number) => void;
  onRemove: (index: number) => void;
};

function StepRow({ step, index, count, selected, onSelect, onMove, onRemove }: RowProps) {
  const [element, setElement] = useState<Element | null>(null);
  const handle = useRef<HTMLButtonElement | null>(null);
  const { isDragging } = useSortable({ id: step.id, index, element, handle });
  const Icon = KIND_ICON[step.kind];

  return (
    <li
      ref={setElement}
      className={cn("flex items-center gap-1 border-b bg-card px-2 py-1.5 last:border-b-0", selected && "bg-accent", isDragging && "opacity-60 shadow-md")}
    >
      <button ref={handle} type="button" aria-label={`Drag ${step.id}`} className="cursor-grab touch-none rounded-md p-1 text-muted-foreground hover:text-foreground">
        <GripVertical className="size-4" />
      </button>
      <button type="button" className="flex min-w-0 flex-1 items-center gap-2 rounded-md px-1 py-1 text-left text-sm" onClick={() => onSelect(index)}>
        <span className="w-5 text-xs text-muted-foreground tabular-nums">{index + 1}</span>
        <Icon className="size-3.5 shrink-0 text-muted-foreground" />
        <span className="truncate font-medium">{step.id}</span>
      </button>
      <Button size="icon-xs" variant="ghost" aria-label={`Move ${step.id} up`} disabled={index === 0} onClick={() => onMove(index, index - 1)}>
        <ArrowUp />
      </Button>
      <Button size="icon-xs" variant="ghost" aria-label={`Move ${step.id} down`} disabled={index === count - 1} onClick={() => onMove(index, index + 1)}>
        <ArrowDown />
      </Button>
      <Button size="icon-xs" variant="ghost" aria-label={`Remove ${step.id}`} disabled={count === 1} onClick={() => onRemove(index)}>
        <Trash2 />
      </Button>
    </li>
  );
}

export function StepList({ steps, selected, onSelect, onMove, onRemove, onAdd }: StepListProps) {
  return (
    <div className="flex flex-col gap-3">
      <DragDropProvider
        onDragEnd={(event) => {
          if (event.canceled) return;
          const { source } = event.operation;
          if (isSortable(source) && source.initialIndex !== source.index) onMove(source.initialIndex, source.index);
        }}
      >
        <ol className="flex flex-col overflow-hidden rounded-lg border bg-card">
          {steps.map((step, index) => (
            <StepRow key={step.id} step={step} index={index} count={steps.length} selected={index === selected} onSelect={onSelect} onMove={onMove} onRemove={onRemove} />
          ))}
        </ol>
      </DragDropProvider>
      <div className="flex flex-wrap gap-2">
        {KINDS.map((kind) => {
          const Icon = KIND_ICON[kind];
          return (
            <Button key={kind} size="sm" variant="outline" onClick={() => onAdd(kind)}>
              <Icon data-icon="inline-start" />
              {STEP_KIND_LABEL[kind]}
            </Button>
          );
        })}
      </div>
    </div>
  );
}
