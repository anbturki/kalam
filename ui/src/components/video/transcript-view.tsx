"use client";

import { ArrowLeft, Download, Languages, Search, Subtitles } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";

import { Pager } from "@/components/shared/pager";
import { Highlight } from "@/components/shared/highlight";
import { VideoThumb } from "@/components/shared/video-thumb";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group";
import { Skeleton } from "@/components/ui/skeleton";
import { useAsync } from "@/hooks/use-async";
import { usePagination } from "@/hooks/use-pagination";
import { api, exportUrl, type Transcript } from "@/lib/api";
import { EXPORT_FORMATS } from "@/lib/constants";
import { clock, formatNumber } from "@/lib/format";
import { cn } from "@/lib/utils";
import { textDir } from "@/lib/bidi";
import { httpUrl } from "@/lib/url";

const FOCUS_PARAM = "t";
const PAGE_SIZES = [25, 50, 100] as const;
const DEFAULT_PAGE_SIZE = 50;

function pageOf(index: number, size: number): number {
  return index < 0 ? 1 : Math.floor(index / size) + 1;
}

export function TranscriptView({ videoId }: { videoId: string }) {
  const load = useCallback(() => api.transcript(videoId), [videoId]);
  const transcript = useAsync(`transcript:${videoId}`, load);
  const focus = Number(useSearchParams().get(FOCUS_PARAM) ?? Number.NaN);

  if (transcript.error) return <p className="text-sm text-destructive">{transcript.error}</p>;
  if (!transcript.data) return <TranscriptSkeleton />;
  return <TranscriptBody transcript={transcript.data} videoId={videoId} focus={focus} />;
}

type TranscriptBodyProps = { transcript: Transcript; videoId: string; focus: number };

function TranscriptBody({ transcript, videoId, focus }: TranscriptBodyProps) {
  const { title, source, language, cues } = transcript;
  const link = httpUrl(transcript.url);
  const [filter, setFilter] = useState("");
  const focused = useRef<HTMLLIElement | null>(null);
  const focusIndex = cues.findIndex((cue) => cue.end > focus);
  const needle = filter.trim().toLowerCase();
  const matching = cues.map((cue, index) => ({ cue, index })).filter(({ cue }) => needle === "" || cue.text.toLowerCase().includes(needle));
  const pager = usePagination(matching.length, DEFAULT_PAGE_SIZE, pageOf(focusIndex, DEFAULT_PAGE_SIZE));
  const visible = pager.slice(matching);
  const words = cues.reduce((sum, cue) => sum + cue.text.split(/\s+/).length, 0);

  useEffect(() => {
    focused.current?.scrollIntoView({ block: "center" });
  }, []);

  const pagerProps = {
    page: pager.page,
    pageCount: pager.pageCount,
    pageSize: pager.pageSize,
    sizes: PAGE_SIZES,
    from: pager.from,
    to: pager.to,
    total: matching.length,
    onPage: pager.setPage,
    onPageSize: pager.setPageSize,
  };

  return (
    <>
      <Button variant="ghost" size="sm" className="w-fit" nativeButton={false} render={<Link href="/library" />}>
        <ArrowLeft data-icon="inline-start" />
        Library
      </Button>
      <header className="flex flex-col gap-4 sm:flex-row">
        <VideoThumb videoId={videoId} title={title} className="w-full sm:w-72" />
        <div className="flex min-w-0 flex-1 flex-col gap-3">
          <h1 className="text-2xl font-semibold leading-snug" dir={textDir(title)}>
            {title}
          </h1>
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="secondary">
              <Subtitles data-icon="inline-start" />
              {source}
            </Badge>
            <Badge variant="secondary">
              <Languages data-icon="inline-start" />
              {language}
            </Badge>
            <span className="text-sm text-muted-foreground tabular-nums">
              {formatNumber(cues.length)} lines, {formatNumber(words)} words
            </span>
          </div>
          <div className="mt-auto flex flex-wrap gap-2">
            {EXPORT_FORMATS.map((format) => (
              <Button key={format} variant="outline" size="sm" nativeButton={false} render={<a href={exportUrl(videoId, format)} download />}>
                <Download data-icon="inline-start" />
                Export {format}
              </Button>
            ))}
            {link ? (
              <Button variant="outline" size="sm" nativeButton={false} render={<a href={link} target="_blank" rel="noreferrer" />}>
                Watch on YouTube
              </Button>
            ) : null}
          </div>
        </div>
      </header>
      <InputGroup className="max-w-sm bg-card">
        <InputGroupAddon>
          <Search />
        </InputGroupAddon>
        <InputGroupInput dir={textDir(filter)} value={filter} onChange={(event) => setFilter(event.target.value)} placeholder="Find in this transcript" />
      </InputGroup>
      <Pager {...pagerProps} />
      <ol className="flex flex-col rounded-xl border bg-card p-2">
        {visible.map(({ cue, index }) => (
          <li
            key={cue.start}
            ref={index === focusIndex ? focused : undefined}
            className={cn("flex gap-3 rounded-lg px-3 py-1.5", index === focusIndex && "bg-highlight/60")}
          >
            <Badge variant="outline" className="mt-1.5 shrink-0 tabular-nums">
              {clock(cue.start)}
            </Badge>
            <span className="leading-8" dir={textDir(cue.text)}>
              <Highlight text={cue.text} query={filter} />
            </span>
          </li>
        ))}
        {visible.length === 0 ? <li className="p-6 text-center text-sm text-muted-foreground">No line contains that text.</li> : null}
      </ol>
      {pager.pageCount > 1 ? <Pager {...pagerProps} /> : null}
    </>
  );
}

function TranscriptSkeleton() {
  return (
    <div className="flex flex-col gap-4">
      <div className="flex gap-4">
        <Skeleton className="aspect-video w-72 rounded-lg" />
        <div className="flex flex-1 flex-col gap-3">
          <Skeleton className="h-8 w-3/4" />
          <Skeleton className="h-5 w-1/3" />
        </div>
      </div>
      <Skeleton className="h-96 w-full rounded-xl" />
    </div>
  );
}
