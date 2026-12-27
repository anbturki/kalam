import { Plus, Trash2 } from "lucide-react";

import { OptionSelect } from "@/components/shared/option-select";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { INPUT_TYPE } from "@/lib/constants";
import { uniqueId, type InputDef, type InputType } from "@/lib/workflow-definition";

const INPUT_TYPES: readonly InputType[] = [INPUT_TYPE.TEXT, INPUT_TYPE.CHOICE];

type InputsEditorProps = { inputs: InputDef[]; onChange: (inputs: InputDef[]) => void };

export function InputsEditor({ inputs, onChange }: InputsEditorProps) {
  const update = (index: number, patch: Partial<InputDef>) =>
    onChange(inputs.map((input, position) => (position === index ? { ...input, ...patch } : input)));

  const add = () =>
    onChange([...inputs, { name: uniqueId("input", inputs.map((input) => input.name)), label: "Input", type: INPUT_TYPE.TEXT }]);

  return (
    <div className="flex flex-col gap-3">
      <ul className="flex flex-col gap-2">
        {inputs.map((input, index) => (
          <li key={index} className="grid items-end gap-2 rounded-lg border bg-card p-3 sm:grid-cols-[1fr_1fr_8rem_auto]">
            <Input aria-label="Input name" value={input.name} onChange={(event) => update(index, { name: event.target.value.trim().replace(/\s+/g, "_") })} />
            <Input aria-label="Input label" value={input.label} onChange={(event) => update(index, { label: event.target.value })} />
            <OptionSelect label="Type" value={input.type} options={INPUT_TYPES} onChange={(type) => update(index, { type })} />
            <Button size="icon-sm" variant="ghost" aria-label="Remove input" onClick={() => onChange(inputs.filter((_, position) => position !== index))}>
              <Trash2 />
            </Button>
            {input.type === INPUT_TYPE.CHOICE ? (
              <Input
                className="sm:col-span-4"
                aria-label="Choices, comma separated"
                placeholder="Choices, comma separated"
                value={(input.options ?? []).join(", ")}
                onChange={(event) =>
                  update(index, { options: event.target.value.split(",").map((option) => option.trim()).filter(Boolean) })
                }
              />
            ) : null}
          </li>
        ))}
      </ul>
      <Button size="sm" variant="outline" className="w-fit" onClick={add}>
        <Plus data-icon="inline-start" />
        Add input
      </Button>
    </div>
  );
}
