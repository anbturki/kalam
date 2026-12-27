"use client";

import { Check, Copy } from "lucide-react";
import { useState } from "react";

import { WordEditor } from "@/components/translate/word-editor";
import { Button } from "@/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { api, type EditSource } from "@/lib/api";
import { isEditable, phraseAround, piece, replaceCore, splitText } from "@/lib/words";
import { cn } from "@/lib/utils";

type EditableResultProps = { jobId: string; english: string; text: string };

export function EditableResult({ jobId, english, text }: EditableResultProps) {
  const [parts, setParts] = useState(() => splitText(text));
  const [changed, setChanged] = useState<Record<number, string>>({});
  const [open, setOpen] = useState<number | null>(null);
  const [logged, setLogged] = useState(0);
  const [logError, setLogError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  const apply = async (index: number, word: string, source: EditSource) => {
    const before = parts.join("");
    const original = piece(parts[index] ?? "").core;
    const context = phraseAround(parts, index);
    const next = parts.map((part, position) => (position === index ? replaceCore(part, word) : part));
    setParts(next);
    setChanged((current) => ({ ...current, [index]: current[index] ?? original }));
    setOpen(null);
    setLogError(null);
    try {
      await api.logEdit({
        job_id: jobId,
        english,
        context,
        from_word: original,
        to_word: word,
        source,
        before_text: before,
        after_text: next.join(""),
      });
      setLogged((count) => count + 1);
    } catch (cause) {
      setLogError(cause instanceof Error ? cause.message : String(cause));
    }
  };

  const copy = async () => {
    await navigator.clipboard.writeText(parts.join(""));
    setCopied(true);
  };

  return (
    <div className="flex flex-col gap-2">
      <p dir="rtl" className="whitespace-pre-wrap text-lg leading-loose">
        {parts.map((part, index) =>
          isEditable(part) ? (
            <Popover key={index} open={open === index} onOpenChange={(next) => setOpen(next ? index : null)}>
              <PopoverTrigger
                render={<span />}
                className={cn("cursor-pointer rounded px-0.5 hover:bg-accent", changed[index] !== undefined && "bg-primary/15")}
              >
                {part}
              </PopoverTrigger>
              <PopoverContent className="w-80" align="center">
                <WordEditor
                  request={{ english, arabic: parts.join(""), word: piece(part).core, context: phraseAround(parts, index) }}
                  onPick={(word, source) => void apply(index, word, source)}
                />
              </PopoverContent>
            </Popover>
          ) : (
            part
          ),
        )}
      </p>
      <div className="flex items-center gap-3">
        <Button variant="outline" size="sm" onClick={() => void copy()}>
          {copied ? <Check data-icon="inline-start" /> : <Copy data-icon="inline-start" />}
          {copied ? "Copied" : "Copy"}
        </Button>
        <span className="text-xs text-muted-foreground">
          Click a word for other options or to type your own.
          {logged > 0 ? ` ${logged} change${logged === 1 ? "" : "s"} logged.` : ""}
        </span>
        {logError ? <span className="text-xs text-destructive">Not logged: {logError}</span> : null}
      </div>
    </div>
  );
}
