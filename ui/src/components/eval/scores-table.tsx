import { Progress } from "@/components/ui/progress";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import type { ScoreRow } from "@/lib/api";

const DIGITS = 3;
const PERCENT = 100;

type ScoresTableProps = { label: string; queries: number; rows: ScoreRow[] };

export function ScoresTable({ label, queries, rows }: ScoresTableProps) {
  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm font-medium">
        {label} <span className="text-muted-foreground">over {queries} queries</span>
      </p>
      <div className="rounded-xl border bg-card">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Set</TableHead>
              <TableHead className="text-right">R@5</TableHead>
              <TableHead className="text-right">R@10</TableHead>
              <TableHead className="text-right">nDCG@10</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {rows.map((row) => (
              <TableRow key={row.name}>
                <TableCell className="font-medium">{row.name}</TableCell>
                <TableCell className="text-right tabular-nums">{row.recall_at_5.toFixed(DIGITS)}</TableCell>
                <TableCell className="text-right tabular-nums">{row.recall_at_10.toFixed(DIGITS)}</TableCell>
                <TableCell>
                  <div className="flex items-center justify-end gap-3">
                    <Progress value={row.ndcg_at_10 * PERCENT} className="w-28" />
                    <span className="w-12 text-right tabular-nums">{row.ndcg_at_10.toFixed(DIGITS)}</span>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>
    </div>
  );
}
