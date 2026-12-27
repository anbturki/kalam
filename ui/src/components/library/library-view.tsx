"use client";

import Link from "next/link";
import { LayoutGrid, LibraryBig, List, Search } from "lucide-react";
import { useState } from "react";

import { EmptyState } from "@/components/layout/empty-state";
import { PageHeader } from "@/components/layout/page-header";
import { PipelineCard } from "@/components/overview/pipeline-card";
import { StatStrip } from "@/components/overview/stat-strip";
import { RemoveButton } from "@/components/library/remove-button";
import { Pager } from "@/components/shared/pager";
import { Segmented } from "@/components/shared/segmented";
import { VideoThumb } from "@/components/shared/video-thumb";
import { Badge } from "@/components/ui/badge";
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group";
import { Skeleton } from "@/components/ui/skeleton";
import { useAsync } from "@/hooks/use-async";
import { usePagination } from "@/hooks/use-pagination";
import { api, type Video } from "@/lib/api";
import { formatNumber } from "@/lib/format";
import { isOwnVideo } from "@/lib/video";
import { textDir } from "@/lib/bidi";

const VIEW = { GRID: "grid", LIST: "list" } as const;
type View = (typeof VIEW)[keyof typeof VIEW];
const PAGE_SIZES = [24, 48, 96, 200] as const;
const DEFAULT_PAGE_SIZE = 24;

const SCOPE = { ALL: "all", OWN: "own", REFERENCE: "reference" } as const;
type Scope = (typeof SCOPE)[keyof typeof SCOPE];

const SCOPE_LABEL: Record<Scope, string> = { all: "All", own: "Mine", reference: "Reference" };

function inScope(video: Video, scope: Scope): boolean {
  if (scope === SCOPE.ALL) return true;
  return isOwnVideo(video.video_id) === (scope === SCOPE.OWN);
}

function matches(video: Video, needle: string): boolean {
  if (needle === "") return true;
  return `${video.title} ${video.channel}`.toLowerCase().includes(needle);
}

export function LibraryView() {
  const videos = useAsync("videos", api.videos);
  const overview = useAsync("overview", api.overview);
  const [filter, setFilter] = useState("");
  const [scope, setScope] = useState<Scope>(SCOPE.ALL);
  const [view, setView] = useState<View>(VIEW.GRID);

  const needle = filter.trim().toLowerCase();
  const shown = (videos.data ?? []).filter((video) => inScope(video, scope) && matches(video, needle));
  const pager = usePagination(shown.length, DEFAULT_PAGE_SIZE);
  const visible = pager.slice(shown);
  const reload = () => {
    videos.reload();
    overview.reload();
  };

  return (
    <>
      <PageHeader title="Library" description="Everything indexed and searchable." />
      {overview.data ? (
        <div className="flex flex-col gap-2">
          <StatStrip overview={overview.data} />
          <PipelineCard overview={overview.data} row onChanged={reload} />
          <p className="text-xs text-muted-foreground">
            A new video is stored first. Index adds it to the list; Embed makes it findable by meaning.
          </p>
        </div>
      ) : (
        <Skeleton className="h-28 w-full rounded-lg" />
      )}
      <div className="flex flex-wrap items-center gap-3">
        <InputGroup className="max-w-sm bg-card">
          <InputGroupAddon>
            <Search />
          </InputGroupAddon>
          <InputGroupInput dir={textDir(filter)} value={filter} onChange={(event) => {
              setFilter(event.target.value);
              pager.setPage(1);
            }} placeholder="Filter by title or channel" />
        </InputGroup>
        <Segmented
          label="Whose videos"
          value={scope}
          options={Object.values(SCOPE).map((value) => ({ value, label: SCOPE_LABEL[value] }))}
          onChange={(next) => {
            setScope(next);
            pager.setPage(1);
          }}
        />
        <Segmented
          label="Layout"
          value={view}
          options={[
            { value: VIEW.GRID, label: "Grid", icon: LayoutGrid },
            { value: VIEW.LIST, label: "List", icon: List },
          ]}
          onChange={setView}
        />
        {videos.data ? (
          <span className="text-sm text-muted-foreground tabular-nums">{formatNumber(shown.length)} shown</span>
        ) : null}
      </div>
      {videos.error ? <p className="text-sm text-destructive">{videos.error}</p> : null}
      {videos.loading ? <LibrarySkeleton /> : null}
      {videos.data && videos.data.length === 0 ? (
        <EmptyState icon={LibraryBig} title="No videos yet" description="Add a video, playlist or channel and it shows up here." />
      ) : null}
      {videos.data && videos.data.length > 0 && shown.length === 0 ? (
        <EmptyState icon={Search} title="Nothing matches" description="Clear the filter to see every video." />
      ) : null}
      {view === VIEW.GRID ? (
        <div className="grid grid-cols-1 gap-2.5 lg:grid-cols-2 2xl:grid-cols-3">
          {visible.map((video) => (
            <VideoCard key={video.video_id} video={video} onRemoved={reload} />
          ))}
        </div>
      ) : (
        <ul className="flex flex-col divide-y rounded-xl border bg-card">
          {visible.map((video) => (
            <VideoListRow key={video.video_id} video={video} onRemoved={reload} />
          ))}
        </ul>
      )}
      {shown.length > 0 ? (
        <Pager
          page={pager.page}
          pageCount={pager.pageCount}
          pageSize={pager.pageSize}
          sizes={PAGE_SIZES}
          from={pager.from}
          to={pager.to}
          total={shown.length}
          onPage={pager.setPage}
          onPageSize={pager.setPageSize}
        />
      ) : null}
    </>
  );
}

function VideoListRow({ video, onRemoved }: { video: Video; onRemoved: () => void }) {
  const href = `/videos/${encodeURIComponent(video.video_id)}`;
  return (
    <li className="flex items-center gap-3 px-3 py-1.5">
      <Link href={href} className="w-20 shrink-0">
        <VideoThumb videoId={video.video_id} title={video.title} className="w-full" />
      </Link>
      <div className="flex min-w-0 flex-1 flex-col gap-0.5">
        <Link href={href} className="line-clamp-1 text-sm font-medium hover:text-primary" dir={textDir(video.title)}>
          {video.title}
        </Link>
        <span className="truncate text-xs text-muted-foreground" dir={textDir(video.channel)}>
          {isOwnVideo(video.video_id) ? "Your recording" : video.channel || "Unknown channel"}
        </span>
      </div>
      <span className="hidden text-xs text-muted-foreground tabular-nums sm:block">
        {passageCount(video)}
      </span>
      {video.indexed ? null : <Badge variant="outline">not indexed</Badge>}
      <Badge variant="secondary">{isOwnVideo(video.video_id) ? "mine" : video.source}</Badge>
      <RemoveButton videoId={video.video_id} onRemoved={onRemoved} />
    </li>
  );
}

function passageCount(video: Video): string {
  if (!video.indexed) return "Stored, waiting for Index";
  return `${formatNumber(video.chunks)} passages, ${formatNumber(video.words)} words`;
}

function VideoCard({ video, onRemoved }: { video: Video; onRemoved: () => void }) {
  const href = `/videos/${encodeURIComponent(video.video_id)}`;
  return (
    <article className="group flex gap-3 rounded-lg border bg-card p-2 transition-colors hover:border-primary/40">
      <Link href={href} className="w-28 shrink-0 self-start">
        <VideoThumb videoId={video.video_id} title={video.title} className="w-full rounded-md" />
      </Link>
      <div className="flex min-w-0 flex-1 flex-col gap-0.5">
        <Link href={href} className="line-clamp-2 text-sm font-medium leading-snug hover:text-primary" dir={textDir(video.title)}>
          {video.title}
        </Link>
        <span className="truncate text-xs text-muted-foreground" dir={textDir(video.channel)}>
          {isOwnVideo(video.video_id) ? "Your recording" : video.channel || "Unknown channel"}
        </span>
        <div className="mt-auto flex items-center gap-1.5 pt-1">
          <Badge variant="secondary">{isOwnVideo(video.video_id) ? "mine" : video.source}</Badge>
          {video.indexed ? null : <Badge variant="outline">not indexed</Badge>}
          <span className="ml-auto truncate text-xs text-muted-foreground tabular-nums">{passageCount(video)}</span>
          <RemoveButton videoId={video.video_id} onRemoved={onRemoved} />
        </div>
      </div>
    </article>
  );
}

function LibrarySkeleton() {
  return (
    <div className="grid grid-cols-1 gap-2.5 lg:grid-cols-2 2xl:grid-cols-3">
      {Array.from({ length: 6 }, (_, index) => (
        <Skeleton key={index} className="h-24 rounded-lg" />
      ))}
    </div>
  );
}
