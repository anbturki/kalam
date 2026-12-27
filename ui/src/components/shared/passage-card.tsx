import Link from "next/link";
import { ArrowUpRight, Sparkles } from "lucide-react";

import { Highlight } from "@/components/shared/highlight";
import { VideoThumb } from "@/components/shared/video-thumb";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import type { Passage } from "@/lib/api";
import { clock } from "@/lib/format";
import { textDir } from "@/lib/bidi";

type PassageCardProps = {
  passage: Passage;
  rank: number;
  query?: string;
  onSimilar?: (passage: Passage) => void;
};

export function PassageCard({ passage, rank, query = "", onSimilar }: PassageCardProps) {
  const transcriptHref = `/videos/${encodeURIComponent(passage.video_id)}?t=${Math.floor(passage.start)}`;

  return (
    <article className="flex gap-4 rounded-xl border bg-card p-3 transition-colors hover:border-primary/40">
      <Link href={transcriptHref} className="hidden w-44 shrink-0 sm:block">
        <VideoThumb videoId={passage.video_id} title={passage.title} className="w-full" />
      </Link>
      <div className="flex min-w-0 flex-1 flex-col gap-2">
        <div className="flex items-start gap-2">
          <span className="mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full bg-secondary text-xs font-medium tabular-nums">
            {rank}
          </span>
          <Link href={transcriptHref} className="line-clamp-1 font-medium hover:text-primary" dir={textDir(passage.title)}>
            {passage.title}
          </Link>
        </div>
        <p className="text-sm leading-7 text-foreground/80" dir={textDir(passage.text)}>
          <Highlight text={passage.text} query={query} />
        </p>
        <div className="mt-auto flex flex-wrap items-center gap-1.5">
          <Badge variant="secondary" className="tabular-nums">
            {clock(passage.start)}
          </Badge>
          <Button variant="ghost" size="xs" nativeButton={false} render={<Link href={transcriptHref} />}>
            Open transcript
          </Button>
          {passage.url ? (
            <Button variant="ghost" size="xs" nativeButton={false} render={<a href={passage.url} target="_blank" rel="noreferrer" />}>
              <ArrowUpRight data-icon="inline-start" />
              YouTube
            </Button>
          ) : null}
          {onSimilar ? (
            <Button variant="ghost" size="xs" onClick={() => onSimilar(passage)}>
              <Sparkles data-icon="inline-start" />
              Similar
            </Button>
          ) : null}
        </div>
      </div>
    </article>
  );
}
