import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import type { SeriesTree, Source, SourceStatus } from "@/lib/plan";
import { textDir } from "@/lib/bidi";

const STATUS_VARIANT: Record<SourceStatus, "secondary" | "outline" | "destructive"> = {
  used: "secondary",
  repeat: "outline",
  dropped: "destructive",
};

type Row = { source: Source; playlist: string };

function rowsOf(tree: SeriesTree): Row[] {
  return [
    ...tree.playlists.flatMap((item) => item.sources.map((source) => ({ source, playlist: item.playlist.name }))),
    ...tree.loose_sources.map((source) => ({ source, playlist: "" })),
  ];
}

export function SourcesTable({ tree }: { tree: SeriesTree }) {
  const rows = rowsOf(tree);
  if (rows.length === 0) return <p className="text-sm text-muted-foreground">No source courses recorded.</p>;

  return (
    <div className="rounded-xl border bg-card">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Course</TableHead>
            <TableHead className="w-20">Length</TableHead>
            <TableHead>Playlist</TableHead>
            <TableHead>Lessons used</TableHead>
            <TableHead className="w-24">Status</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {rows.map(({ source, playlist }) => (
            <TableRow key={source.id}>
              <TableCell className="font-medium">{source.course}</TableCell>
              <TableCell className="text-muted-foreground">{source.length}</TableCell>
              <TableCell className="max-w-48 truncate" dir={textDir(playlist)}>
                {playlist}
              </TableCell>
              <TableCell className="max-w-96 whitespace-normal text-muted-foreground">{source.lessons || source.note}</TableCell>
              <TableCell>
                <Badge variant={STATUS_VARIANT[source.status]}>{source.status}</Badge>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
