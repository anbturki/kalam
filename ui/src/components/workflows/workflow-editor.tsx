"use client";

import { Save } from "lucide-react";
import { useCallback, useMemo, useState } from "react";

import { Segmented } from "@/components/shared/segmented";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import { VisualEditor } from "@/components/workflows/editor/visual-editor";
import { useAsync } from "@/hooks/use-async";
import { api } from "@/lib/api";
import { parseDefinition } from "@/lib/workflow-definition";

const MODE = { VISUAL: "visual", JSON: "json" } as const;
type Mode = (typeof MODE)[keyof typeof MODE];
const MODES = [
  { value: MODE.VISUAL, label: "Visual" },
  { value: MODE.JSON, label: "JSON" },
] as const;

type Message = { kind: "ok" | "error"; text: string };

function JsonEditor({ name, text, onSaved }: { name: string; text: string; onSaved: () => void }) {
  const [draft, setDraft] = useState<string | null>(null);
  const [message, setMessage] = useState<Message | null>(null);
  const value = draft ?? text;

  const save = async () => {
    try {
      await api.saveWorkflow(name, JSON.parse(value) as Record<string, unknown>);
      setDraft(null);
      setMessage({ kind: "ok", text: "Saved. The next run uses this definition." });
      onSaved();
    } catch (cause) {
      setMessage({ kind: "error", text: cause instanceof Error ? cause.message : "could not save" });
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <Textarea
        value={value}
        onChange={(event) => setDraft(event.target.value)}
        rows={28}
        spellCheck={false}
        className="bg-card font-mono text-xs leading-relaxed"
        aria-label="Workflow definition (JSON)"
      />
      <div className="flex items-center gap-3">
        <Button onClick={() => void save()}>
          <Save data-icon="inline-start" />
          Save JSON
        </Button>
        {message ? <p className={message.kind === "ok" ? "text-sm text-success" : "text-sm text-destructive"}>{message.text}</p> : null}
      </div>
    </div>
  );
}

export function WorkflowEditor({ name, onSaved }: { name: string; onSaved: () => void }) {
  const [mode, setMode] = useState<Mode>(MODE.VISUAL);
  const load = useCallback(() => api.workflow(name), [name]);
  const saved = useAsync(`workflow:${name}`, load);
  const definition = useMemo(() => parseDefinition(saved.data), [saved.data]);

  const afterSave = () => {
    saved.reload();
    onSaved();
  };

  if (!saved.data) return <Skeleton className="h-64 w-full rounded-xl" />;

  return (
    <div className="flex flex-col gap-5">
      <Segmented label="Editor" value={mode} options={MODES} onChange={setMode} />
      {mode === MODE.VISUAL && definition ? (
        <VisualEditor key={name} initial={definition} onSaved={afterSave} />
      ) : (
        <JsonEditor key={name} name={name} text={JSON.stringify(saved.data, null, 2)} onSaved={afterSave} />
      )}
    </div>
  );
}
