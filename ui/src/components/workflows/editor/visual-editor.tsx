"use client";

import { Save } from "lucide-react";
import { useState } from "react";

import { OptionSelect } from "@/components/shared/option-select";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Field, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { InputsEditor } from "@/components/workflows/editor/inputs-editor";
import { StepForm } from "@/components/workflows/editor/step-form";
import { StepList } from "@/components/workflows/editor/step-list";
import { api } from "@/lib/api";
import { moveItem } from "@/lib/list";
import { newStep, outputOf, variablesBefore, type Definition, type StepDef, type StepKind } from "@/lib/workflow-definition";

type Message = { kind: "ok" | "error"; text: string };

type VisualEditorProps = { initial: Definition; onSaved: () => void };

export function VisualEditor({ initial, onSaved }: VisualEditorProps) {
  const [draft, setDraft] = useState(initial);
  const [selected, setSelected] = useState(0);
  const [message, setMessage] = useState<Message | null>(null);

  const index = Math.min(selected, draft.steps.length - 1);
  const step = draft.steps[index];

  const patch = (change: Partial<Definition>) => setDraft((previous) => ({ ...previous, ...change }));
  const setStep = (next: StepDef) => patch({ steps: draft.steps.map((candidate, position) => (position === index ? next : candidate)) });

  const move = (from: number, to: number) => {
    patch({ steps: moveItem(draft.steps, from, to) });
    setSelected(to);
  };

  const add = (kind: StepKind) => {
    patch({ steps: [...draft.steps, newStep(kind, draft)] });
    setSelected(draft.steps.length);
  };

  const remove = (position: number) => {
    patch({ steps: draft.steps.filter((_, candidate) => candidate !== position) });
    setSelected(Math.max(0, position - 1));
  };

  const save = async () => {
    try {
      await api.saveWorkflow(draft.name, draft);
      setMessage({ kind: "ok", text: "Saved. The next run uses this definition." });
      onSaved();
    } catch (cause) {
      setMessage({ kind: "error", text: cause instanceof Error ? cause.message : "could not save" });
    }
  };

  const results = draft.steps.map(outputOf);

  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field>
          <FieldLabel htmlFor="wf-title">Title</FieldLabel>
          <Input id="wf-title" value={draft.title} onChange={(event) => patch({ title: event.target.value })} />
        </Field>
        <OptionSelect label="Result is the output of" value={results.includes(draft.result) ? draft.result : (results[results.length - 1] ?? "")} options={results} onChange={(result) => patch({ result })} />
        <Field className="sm:col-span-2">
          <FieldLabel htmlFor="wf-description">Description</FieldLabel>
          <Textarea id="wf-description" rows={2} value={draft.description} onChange={(event) => patch({ description: event.target.value })} />
        </Field>
      </div>
      <section className="flex flex-col gap-2">
        <h3 className="text-sm font-medium">Inputs</h3>
        <InputsEditor inputs={draft.inputs} onChange={(inputs) => patch({ inputs })} />
      </section>
      <section className="grid gap-6 lg:grid-cols-[18rem_1fr]">
        <div className="flex flex-col gap-2">
          <h3 className="text-sm font-medium">Steps</h3>
          <StepList steps={draft.steps} selected={index} onSelect={setSelected} onMove={move} onRemove={remove} onAdd={add} />
        </div>
        {step ? (
          <div className="flex flex-col gap-2 rounded-xl border bg-card p-5">
            <h3 className="text-sm font-medium">{step.id}</h3>
            <StepForm step={step} variables={variablesBefore(draft, index)} onChange={setStep} />
          </div>
        ) : null}
      </section>
      {message ? (
        <Alert variant={message.kind === "ok" ? "default" : "destructive"}>
          <AlertDescription>{message.text}</AlertDescription>
        </Alert>
      ) : null}
      <div>
        <Button onClick={() => void save()}>
          <Save data-icon="inline-start" />
          Save
        </Button>
      </div>
    </div>
  );
}
