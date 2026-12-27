import { X } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { StepRow, WorkflowSummary } from "@/lib/api";
import { NODE_ROLE } from "@/lib/flow-layout";
import { cn } from "@/lib/utils";
import { textDir } from "@/lib/bidi";

export type StepConfig = Record<string, unknown>;

const HIDDEN_FIELDS = new Set(["id", "kind", "system_file"]);

type StepPanelProps = {
  selectedId: string;
  workflow: WorkflowSummary;
  configs: readonly StepConfig[];
  live: readonly StepRow[];
  result: string | null;
  onClose: () => void;
};

function Field({ name, value }: { name: string; value: unknown }) {
  const text = typeof value === "string" ? value : JSON.stringify(value);
  const long = text.length > 60 || text.includes("\n");
  return (
    <div className="flex flex-col gap-1">
      <span className="text-xs text-muted-foreground">{name}</span>
      {long ? (
        <pre className="max-h-56 overflow-auto whitespace-pre-wrap rounded-md bg-muted p-2 text-xs leading-relaxed" dir="auto">
          {text}
        </pre>
      ) : (
        <span className="text-sm" dir={textDir(text)}>
          {text}
        </span>
      )}
    </div>
  );
}

function Output({ title, text, tone }: { title: string; text: string; tone?: "error" }) {
  return (
    <div className="flex flex-col gap-1">
      <span className="text-xs text-muted-foreground">{title}</span>
      <pre
        className={cn("max-h-72 overflow-auto whitespace-pre-wrap rounded-md bg-muted p-2 text-xs leading-relaxed", tone === "error" && "text-destructive")}
        dir="auto"
      >
        {text}
      </pre>
    </div>
  );
}

function Body({ selectedId, workflow, configs, live, result }: Omit<StepPanelProps, "onClose">) {
  if (selectedId === NODE_ROLE.INPUTS) {
    return (
      <>
        {workflow.inputs.map((input) => (
          <Field key={input.name} name={input.label} value={input.type} />
        ))}
      </>
    );
  }
  if (selectedId === NODE_ROLE.RESULT) {
    return result ? <Output title="Final result" text={result} /> : <p className="text-sm text-muted-foreground">Appears when a run finishes.</p>;
  }
  const config = configs.find((candidate) => candidate.id === selectedId);
  const step = live.find((candidate) => candidate.step_id === selectedId);
  return (
    <>
      {step?.output ? <Output title="Output" text={step.output} /> : null}
      {step?.error ? <Output title="Error" text={step.error} tone="error" /> : null}
      {step?.seconds === undefined ? null : <Field name="Took" value={`${step.seconds}s`} />}
      {Object.entries(config ?? {})
        .filter(([key]) => !HIDDEN_FIELDS.has(key))
        .map(([key, value]) => (
          <Field key={key} name={key} value={value} />
        ))}
    </>
  );
}

export function StepPanel({ onClose, ...body }: StepPanelProps) {
  const kind = body.workflow.steps.find((step) => step.id === body.selectedId)?.kind;
  return (
    <aside className="flex h-full w-80 shrink-0 flex-col border-l bg-card">
      <div className="flex items-center gap-2 border-b px-4 py-2.5">
        <span className="min-w-0 flex-1 truncate font-medium">{body.selectedId}</span>
        {kind ? <Badge variant="outline">{kind}</Badge> : null}
        <Button size="icon-sm" variant="ghost" aria-label="Close details" onClick={onClose}>
          <X />
        </Button>
      </div>
      <div className="flex flex-1 flex-col gap-3 overflow-y-auto p-4">
        <Body {...body} />
      </div>
    </aside>
  );
}
