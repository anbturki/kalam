"use client";

import { Play } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { OptionSelect } from "@/components/shared/option-select";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { api, type WorkflowSummary } from "@/lib/api";
import { INPUT_TYPE } from "@/lib/constants";
import { textDir } from "@/lib/bidi";

function defaults(workflow: WorkflowSummary): Record<string, string> {
  return Object.fromEntries(workflow.inputs.map((input) => [input.name, input.default]));
}

export function RunForm({ workflow }: { workflow: WorkflowSummary }) {
  const router = useRouter();
  const [edits, setEdits] = useState<Record<string, string>>({});
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const values = { ...defaults(workflow), ...edits };

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setStarting(true);
    setError(null);
    try {
      const job = await api.startWorkflow(workflow.name, values);
      router.push(`/workflows/${workflow.name}/runs/${job.id}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "could not start the run");
      setStarting(false);
    }
  };

  return (
    <form onSubmit={(event) => void submit(event)} className="flex flex-col gap-5 rounded-xl border bg-card p-5">
      <FieldGroup>
        {workflow.inputs.map((input) =>
          input.type === INPUT_TYPE.CHOICE ? (
            <OptionSelect
              key={input.name}
              label={input.label}
              value={values[input.name] ?? input.default}
              options={input.options}
              onChange={(value) => setEdits((previous) => ({ ...previous, [input.name]: value }))}
            />
          ) : (
            <Field key={input.name}>
              <FieldLabel htmlFor={`input-${input.name}`}>{input.label}</FieldLabel>
              <Textarea
                id={`input-${input.name}`}
                rows={7}
                dir={textDir(values[input.name] ?? "")}
                className="text-base leading-7"
                value={values[input.name] ?? ""}
                onChange={(event) => setEdits((previous) => ({ ...previous, [input.name]: event.target.value }))}
              />
            </Field>
          ),
        )}
      </FieldGroup>
      {error ? (
        <Alert variant="destructive">
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      <div className="flex items-center gap-3">
        <Button type="submit" disabled={starting}>
          {starting ? <Spinner data-icon="inline-start" /> : <Play data-icon="inline-start" />}
          Run
        </Button>
        <span className="text-xs text-muted-foreground">{workflow.steps.length} steps. The run opens on its own page.</span>
      </div>
    </form>
  );
}
