"use client";

import { ChevronDown, ChevronRight, History } from "lucide-react";
import { useState } from "react";

import { EmptyState } from "@/components/layout/empty-state";
import { EditableResult } from "@/components/translate/editable-result";
import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { useAsync } from "@/hooks/use-async";
import { usePoll } from "@/hooks/use-poll";
import { api, type Translation } from "@/lib/api";
import { timeAgo } from "@/lib/format";

const HISTORY_LIMIT = 50;
const REFRESH_MS = 8000;

function Detail({ item }: { item: Translation }) {
  const edits = useAsync(`edits:${item.id}`, () => api.editsFor(item.id));
  if (edits.loading) return <Skeleton className="h-16 w-full" />;
  const latest = edits.data?.[0]?.after_text ?? item.result;
  return (
    <div className="flex flex-col gap-3">
      <p className="whitespace-pre-wrap text-sm text-muted-foreground">{item.english}</p>
      <EditableResult key={`${item.id}-${edits.data?.length ?? 0}`} jobId={item.id} english={item.english} text={latest} />
    </div>
  );
}

function Row({ item }: { item: Translation }) {
  const [open, setOpen] = useState(false);
  const Chevron = open ? ChevronDown : ChevronRight;
  return (
    <li className="flex flex-col gap-3 px-4 py-3">
      <button type="button" className="flex items-start gap-3 text-start" onClick={() => setOpen((current) => !current)}>
        <Chevron className="mt-1 size-4 shrink-0 text-muted-foreground" />
        <div className="flex min-w-0 flex-1 flex-col gap-1">
          <span className="line-clamp-1 text-sm font-medium">{item.english}</span>
          <span dir="rtl" className="line-clamp-1 text-start text-sm text-muted-foreground">
            {item.result}
          </span>
        </div>
        <Badge variant="outline">{item.destination}</Badge>
        <span className="w-20 shrink-0 text-end text-xs text-muted-foreground">{timeAgo(item.created_at)}</span>
      </button>
      {open ? <Detail item={item} /> : null}
    </li>
  );
}

export function TranslationHistory() {
  const history = usePoll("translations", () => api.translations(HISTORY_LIMIT), REFRESH_MS);

  if (history.error) return <p className="text-sm text-destructive">{history.error}</p>;
  if (!history.data) return <Skeleton className="h-40 w-full rounded-xl" />;
  if (history.data.length === 0) {
    return <EmptyState icon={History} title="No translations yet" description="Every translation you make is kept here, with the changes you make to it." />;
  }
  return <ul className="flex flex-col divide-y rounded-xl border bg-card">{history.data.map((item) => <Row key={item.id} item={item} />)}</ul>;
}
