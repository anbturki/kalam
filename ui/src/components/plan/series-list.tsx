"use client";

import { Clapperboard, Plus, Upload } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { EmptyState } from "@/components/layout/empty-state";
import { PageHeader } from "@/components/layout/page-header";
import { ImportSheet } from "@/components/plan/import-sheet";
import { StatusBar } from "@/components/plan/status-bar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useAsync } from "@/hooks/use-async";
import { planApi } from "@/lib/plan";
import { textDir } from "@/lib/bidi";

export function SeriesList() {
  const router = useRouter();
  const series = useAsync("plan:series", planApi.series);
  const [title, setTitle] = useState("");
  const [importing, setImporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const create = async (event: FormEvent) => {
    event.preventDefault();
    try {
      const created = await planApi.createSeries(title);
      router.push(`/plan/${created.id}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "could not create the series");
    }
  };

  return (
    <>
      <PageHeader
        title="Plan"
        description="Series of videos: playlists, episodes, their status and the courses they come from."
        actions={
          <Button variant="outline" onClick={() => setImporting(true)}>
            <Upload data-icon="inline-start" />
            Import a plan
          </Button>
        }
      />
      <form onSubmit={(event) => void create(event)} className="flex max-w-md gap-2">
        <Input aria-label="New series title" placeholder="New series title" value={title} onChange={(event) => setTitle(event.target.value)} />
        <Button type="submit" disabled={title.trim() === ""}>
          <Plus data-icon="inline-start" />
          Create
        </Button>
      </form>
      {error ? <p className="text-sm text-destructive">{error}</p> : null}
      {series.data === null && !series.error ? <Skeleton className="h-44 w-full max-w-md rounded-xl" /> : null}
      {series.error ? <p className="text-sm text-destructive">{series.error}</p> : null}
      {series.data?.length === 0 ? <EmptyState icon={Clapperboard} title="No series yet" description="Create one or import a plan document." /> : null}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {series.data?.map((item) => (
          <Link key={item.id} href={`/plan/${item.id}`} className="group rounded-xl outline-none focus-visible:ring-2 focus-visible:ring-ring">
            <Card className="h-full transition-colors group-hover:border-primary/50">
              <CardHeader>
                <CardTitle dir={textDir(item.title)}>{item.title}</CardTitle>
                <CardDescription className="line-clamp-2" dir={textDir(item.summary)}>
                  {item.summary || "No summary yet."}
                </CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-3">
                <StatusBar progress={item.progress} />
                <div className="flex gap-2">
                  <Badge variant="outline">{item.playlists} playlists</Badge>
                  <Badge variant="outline">{item.episodes} episodes</Badge>
                  <Badge variant="secondary">{item.progress.published} published</Badge>
                </div>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
      <ImportSheet open={importing} onOpenChange={setImporting} onImported={(result) => router.push(`/plan/${result.series_id}`)} />
    </>
  );
}
