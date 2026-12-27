import { formatNumber } from "@/lib/format";
import { textDir } from "@/lib/bidi";

type Entries = readonly (readonly [string, number])[];
type Column = { title: string; entries: Entries };

const VISIBLE = 5;

function Bars({ entries }: { entries: Entries }) {
  const largest = Math.max(1, ...entries.map(([, count]) => count));
  return (
    <ul className="flex flex-col gap-1.5">
      {entries.slice(0, VISIBLE).map(([name, count]) => (
        <li key={name} className="flex items-center gap-2 text-xs">
          <span className="w-28 shrink-0 truncate" dir={textDir(name)}>
            {name}
          </span>
          <span className="h-1 flex-1 rounded-full bg-muted">
            <span className="block h-full rounded-full bg-primary/70" style={{ width: `${(count / largest) * 100}%` }} />
          </span>
          <span className="w-8 text-right text-muted-foreground tabular-nums">{formatNumber(count)}</span>
        </li>
      ))}
    </ul>
  );
}

export function BreakdownCard({ columns }: { columns: readonly Column[] }) {
  return (
    <section className="grid divide-y rounded-lg border bg-card md:grid-cols-3 md:divide-x md:divide-y-0">
      {columns.map(({ title, entries }) => (
        <div key={title} className="flex flex-col gap-2 p-4">
          <h2 className="text-xs font-medium text-muted-foreground">{title}</h2>
          {entries.length === 0 ? <p className="text-xs text-muted-foreground">Nothing yet.</p> : <Bars entries={entries} />}
        </div>
      ))}
    </section>
  );
}
