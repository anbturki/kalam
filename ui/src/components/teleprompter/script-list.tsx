"use client";

import { Plus, ScrollText } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { EmptyState } from "@/components/layout/empty-state";
import { PageHeader } from "@/components/layout/page-header";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useAsync } from "@/hooks/use-async";
import { textDir } from "@/lib/bidi";
import { scriptHref, SCRIPTS_KEY, teleprompterApi } from "@/lib/teleprompter";

export function ScriptList() {
  const router = useRouter();
  const scripts = useAsync(SCRIPTS_KEY, () => teleprompterApi.list());
  const [title, setTitle] = useState("");
  const [error, setError] = useState<string | null>(null);

  const create = async (event: FormEvent) => {
    event.preventDefault();
    try {
      const created = await teleprompterApi.create({ title });
      router.push(scriptHref(created.slug));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "could not create the script");
    }
  };

  return (
    <>
      <PageHeader title="Teleprompter" description="Scripts to read on camera, one card per line, saved in kalam and linked to plan episodes." />
      <form onSubmit={(event) => void create(event)} className="flex max-w-md gap-2">
        <Input aria-label="New script title" placeholder="New script title" dir={textDir(title)} value={title} onChange={(event) => setTitle(event.target.value)} />
        <Button type="submit" disabled={title.trim() === ""}>
          <Plus data-icon="inline-start" />
          Create
        </Button>
      </form>
      {error ? <p className="text-sm text-destructive">{error}</p> : null}
      {scripts.error ? <p className="text-sm text-destructive">{scripts.error}</p> : null}
      {scripts.data === null && !scripts.error ? <Skeleton className="h-36 w-full max-w-md rounded-xl" /> : null}
      {scripts.data?.length === 0 ? (
        <EmptyState icon={ScrollText} title="No scripts yet" description="Create one here, or from an episode in the plan." />
      ) : null}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {scripts.data?.map((script) => (
          <Link key={script.slug} href={scriptHref(script.slug)} className="group rounded-xl outline-none focus-visible:ring-2 focus-visible:ring-ring">
            <Card className="h-full transition-colors group-hover:border-primary/50">
              <CardHeader>
                <CardTitle dir={textDir(script.title)}>{script.title}</CardTitle>
                <CardDescription dir={textDir(script.episode_title ?? "")}>{script.episode_title ?? "Not linked to an episode"}</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-wrap gap-2">
                <Badge variant="outline">{script.cards} cards</Badge>
                {script.open > 0 ? <Badge variant="secondary">{script.open} open comments</Badge> : null}
                {script.suggested > 0 ? <Badge variant="secondary">{script.suggested} suggested</Badge> : null}
                {script.updated_at ? <Badge variant="outline">{script.updated_at.slice(0, 10)}</Badge> : null}
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </>
  );
}
