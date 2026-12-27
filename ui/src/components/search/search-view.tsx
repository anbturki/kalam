"use client";

import { Search, SearchX } from "lucide-react";
import { useState, type FormEvent } from "react";

import { EmptyState } from "@/components/layout/empty-state";
import { PageHeader } from "@/components/layout/page-header";
import { OptionToggle } from "@/components/shared/option-toggle";
import { PassageCard } from "@/components/shared/passage-card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { InputGroup, InputGroupAddon, InputGroupButton, InputGroupInput } from "@/components/ui/input-group";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { useDefaults } from "@/hooks/use-defaults";
import { api, type Passage } from "@/lib/api";
import {
  DEFAULT_MODE,
  EMBED_MODELS,
  RESULT_LIMIT,
  SEARCH_MODES,
  type EmbedModel,
  type SearchMode,
} from "@/lib/constants";
import { clock } from "@/lib/format";
import { textDir } from "@/lib/bidi";

type Results = { heading: string; query: string; passages: Passage[] };

const EXAMPLES = ["ازاي اركز في المذاكرة", "how to stop procrastinating", "الفرق بين الهدف والعادة"] as const;

export function SearchView() {
  const [query, setQuery] = useState("");
  const [mode, setMode] = useState<SearchMode>(DEFAULT_MODE);
  const defaults = useDefaults();
  const [pickedModel, setModel] = useState<EmbedModel | null>(null);
  const model = pickedModel ?? defaults.model;
  const [results, setResults] = useState<Results | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async (heading: string, searched: string, load: () => Promise<Passage[]>) => {
    setLoading(true);
    setError(null);
    try {
      setResults({ heading, query: searched, passages: await load() });
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "search failed");
    } finally {
      setLoading(false);
    }
  };

  const start = (text: string) => {
    const trimmed = text.trim();
    if (trimmed === "") return;
    setQuery(trimmed);
    void run(`Results for "${trimmed}"`, trimmed, () => api.search(trimmed, mode, model, RESULT_LIMIT));
  };

  const submit = (event: FormEvent) => {
    event.preventDefault();
    start(query);
  };

  const findSimilar = (passage: Passage) => {
    const heading = `Similar to ${passage.title} at ${clock(passage.start)}`;
    void run(heading, "", () => api.similar(passage.video_id, passage.start, model, RESULT_LIMIT));
  };

  return (
    <>
      <PageHeader title="Search" description="Find passages by meaning across Arabic, Egyptian and English." />
      <form onSubmit={submit} className="flex flex-col gap-3">
        <InputGroup className="h-12 rounded-xl bg-card">
          <InputGroupAddon>
            <Search />
          </InputGroupAddon>
          <InputGroupInput
            dir={textDir(query)}
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="How do I stop procrastinating?  /  ازاي اركز في المذاكرة"
            className="text-base"
            autoFocus
          />
          <InputGroupAddon align="inline-end">
            <InputGroupButton type="submit" variant="default" disabled={loading || query.trim() === ""}>
              {loading ? <Spinner data-icon="inline-start" /> : null}
              Search
            </InputGroupButton>
          </InputGroupAddon>
        </InputGroup>
        <div className="flex flex-wrap items-center gap-3">
          <OptionToggle label="Search mode" value={mode} options={SEARCH_MODES} onChange={setMode} />
          <OptionToggle label="Embedding model" value={model} options={EMBED_MODELS} onChange={setModel} />
        </div>
      </form>
      {error ? (
        <Alert variant="destructive">
          <AlertTitle>Search failed</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}
      {loading ? <ResultSkeleton /> : null}
      {!loading && results ? (
        <section className="flex flex-col gap-3">
          <h2 className="text-sm font-medium text-muted-foreground">
            {results.heading}
          </h2>
          {results.passages.length === 0 ? (
            <EmptyState icon={SearchX} title="No passages found" description="Try different words, or switch the mode to vector." />
          ) : null}
          {results.passages.map((passage, index) => (
            <PassageCard
              key={`${passage.video_id}-${passage.start}`}
              passage={passage}
              rank={index + 1}
              query={results.query}
              onSimilar={findSimilar}
            />
          ))}
        </section>
      ) : null}
      {!loading && !results && !error ? (
        <EmptyState icon={Search} title="Search by meaning" description="Ask in English, Arabic or Egyptian. Matching passages open at the exact second.">
          <div className="flex flex-wrap justify-center gap-2">
            {EXAMPLES.map((example) => (
              <Button key={example} variant="outline" size="sm" dir={textDir(example)} onClick={() => start(example)}>
                {example}
              </Button>
            ))}
          </div>
        </EmptyState>
      ) : null}
    </>
  );
}

function ResultSkeleton() {
  return (
    <div className="flex flex-col gap-3">
      {Array.from({ length: 3 }, (_, index) => (
        <div key={index} className="flex gap-4 rounded-xl border p-3">
          <Skeleton className="aspect-video w-44 rounded-lg" />
          <div className="flex flex-1 flex-col gap-2">
            <Skeleton className="h-4 w-2/3" />
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-1/2" />
          </div>
        </div>
      ))}
    </div>
  );
}
