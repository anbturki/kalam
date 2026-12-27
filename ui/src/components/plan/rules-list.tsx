import type { Rule } from "@/lib/plan";
import { textDir } from "@/lib/bidi";

export function RulesList({ rules }: { rules: Rule[] }) {
  if (rules.length === 0) return <p className="text-sm text-muted-foreground">No rules recorded.</p>;
  return (
    <ul className="flex flex-col divide-y rounded-xl border bg-card">
      {rules.map((item) => (
        <li key={item.rule} className="flex flex-col gap-0.5 px-4 py-3">
          <span className="text-sm font-medium" dir={textDir(item.rule)}>
            {item.rule}
          </span>
          {item.why ? <span className="text-xs text-muted-foreground">{item.why}</span> : null}
        </li>
      ))}
    </ul>
  );
}
