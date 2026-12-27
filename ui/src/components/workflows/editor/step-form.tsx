import { useState } from "react";

import { OptionSelect } from "@/components/shared/option-select";
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { FIELD_TYPE, STEP_FIELDS, type FieldSpec, type StepDef } from "@/lib/workflow-definition";

type StepFormProps = { step: StepDef; variables: readonly string[]; onChange: (step: StepDef) => void };

const UNSET = "(default)";

function JsonField({ spec, step, onChange }: { spec: FieldSpec } & StepFormProps) {
  const [text, setText] = useState(() => JSON.stringify(step[spec.name] ?? [], null, 1));
  const [invalid, setInvalid] = useState(false);

  const edit = (next: string) => {
    setText(next);
    try {
      const parsed: unknown = JSON.parse(next);
      setInvalid(false);
      onChange({ ...step, [spec.name]: parsed });
    } catch {
      setInvalid(true);
    }
  };

  return (
    <Field data-invalid={invalid}>
      <FieldLabel htmlFor={`step-${spec.name}`}>{spec.label}</FieldLabel>
      <Textarea id={`step-${spec.name}`} rows={10} dir="auto" aria-invalid={invalid} className="font-mono text-xs leading-relaxed" value={text} onChange={(event) => edit(event.target.value)} />
      {invalid ? <FieldDescription>Not valid JSON yet; the last valid version is kept.</FieldDescription> : null}
    </Field>
  );
}

function FieldInput({ spec, step, variables, onChange }: { spec: FieldSpec } & StepFormProps) {
  const value = step[spec.name];
  const text = value === undefined || value === null ? "" : String(value);
  const set = (next: string | number | undefined) => {
    const updated: StepDef = { ...step, [spec.name]: next };
    if (next === undefined || next === "") delete updated[spec.name];
    onChange(updated);
  };

  switch (spec.type) {
    case FIELD_TYPE.JSON:
      return <JsonField key={`${step.id}-${spec.name}`} spec={spec} step={step} variables={variables} onChange={onChange} />;
    case FIELD_TYPE.LONG:
      return (
        <Field>
          <FieldLabel htmlFor={`step-${spec.name}`}>{spec.label}</FieldLabel>
          <Textarea id={`step-${spec.name}`} rows={spec.name === "prompt" ? 10 : 5} dir="auto" className="font-mono text-xs leading-relaxed" value={text} onChange={(event) => set(event.target.value)} />
          {spec.name === "prompt" ? (
            <FieldDescription>
              Use {"{{name}}"} to insert: {variables.map((variable) => `{{${variable}}}`).join(", ") || "nothing yet"}
            </FieldDescription>
          ) : null}
        </Field>
      );
    case FIELD_TYPE.NUMBER:
      return (
        <Field>
          <FieldLabel htmlFor={`step-${spec.name}`}>{spec.label}</FieldLabel>
          <Input id={`step-${spec.name}`} type="number" value={text} onChange={(event) => set(event.target.value === "" ? undefined : Number(event.target.value))} />
        </Field>
      );
    case FIELD_TYPE.CHOICE:
      return (
        <OptionSelect
          label={spec.label}
          value={text === "" ? UNSET : text}
          options={[UNSET, ...(spec.options ?? [])]}
          onChange={(next) => set(next === UNSET ? undefined : next)}
        />
      );
    case FIELD_TYPE.VARIABLE:
      return <OptionSelect label={spec.label} value={text} options={variables.includes(text) ? variables : [text, ...variables]} onChange={set} />;
    default:
      return (
        <Field>
          <FieldLabel htmlFor={`step-${spec.name}`}>{spec.label}</FieldLabel>
          <Input id={`step-${spec.name}`} value={text} onChange={(event) => set(event.target.value)} />
        </Field>
      );
  }
}

export function StepForm(props: StepFormProps) {
  const { step, onChange } = props;
  return (
    <FieldGroup>
      <Field>
        <FieldLabel htmlFor="step-id">Name</FieldLabel>
        <Input id="step-id" value={step.id} onChange={(event) => onChange({ ...step, id: event.target.value.trim().replace(/\s+/g, "_") })} />
        <FieldDescription>Later steps read this step&apos;s result by name.</FieldDescription>
      </Field>
      {STEP_FIELDS[step.kind].map((spec) => (
        <FieldInput key={spec.name} spec={spec} {...props} />
      ))}
    </FieldGroup>
  );
}
