"use client";

import { Pencil } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useAsync } from "@/hooks/use-async";
import { api, type EditSource, type SuggestRequest } from "@/lib/api";

const CORPUS_LABEL: Record<string, string> = { ok: "in your videos", near: "similar form", new: "not seen" };

type WordEditorProps = { request: SuggestRequest; onPick: (word: string, source: EditSource) => void };

export function WordEditor({ request, onPick }: WordEditorProps) {
  const [manual, setManual] = useState("");
  const key = `suggest:${request.word}:${request.context}`;
  const options = useAsync(key, () => api.suggestWords(request));
  const apply = () => {
    const word = manual.trim();
    if (word !== "" && word !== request.word) onPick(word, "manual");
  };

  return (
    <div className="flex flex-col gap-3" dir="rtl">
      <div className="flex flex-col gap-1">
        <span className="text-xs text-muted-foreground" dir="ltr">
          Other ways to say it
        </span>
        {options.loading ? <Skeleton className="h-24 w-full" /> : null}
        {options.error ? <p className="text-xs text-destructive" dir="ltr">{options.error}</p> : null}
        {(options.data ?? []).map((option) => (
          <button
            key={option.word}
            type="button"
            className="flex items-center justify-between gap-2 rounded-md px-2 py-1 text-start hover:bg-accent"
            onClick={() => onPick(option.word, "suggestion")}
          >
            <span className="text-base">{option.word}</span>
            <span className="flex items-center gap-2" dir="ltr">
              <span className="text-xs text-muted-foreground">{option.note}</span>
              <Badge variant={option.corpus === "ok" ? "secondary" : "outline"}>{CORPUS_LABEL[option.corpus] ?? option.corpus}</Badge>
            </span>
          </button>
        ))}
      </div>
      <form
        className="flex items-center gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          apply();
        }}
      >
        <Input dir="rtl" placeholder="Type your own" value={manual} onChange={(event) => setManual(event.target.value)} />
        <Button type="submit" size="sm" disabled={manual.trim() === ""}>
          <Pencil data-icon="inline-start" />
          Use
        </Button>
      </form>
    </div>
  );
}
