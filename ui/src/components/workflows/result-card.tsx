"use client";

import { Check, Copy } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { textDir } from "@/lib/bidi";

const COPIED_MS = 1500;

export function ResultCard({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    await navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), COPIED_MS);
  };

  return (
    <section className="flex flex-col gap-3 rounded-xl border border-primary/30 bg-accent/40 p-5">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-medium">Result</h3>
        <Button variant="outline" size="sm" onClick={() => void copy()}>
          {copied ? <Check data-icon="inline-start" /> : <Copy data-icon="inline-start" />}
          {copied ? "Copied" : "Copy"}
        </Button>
      </div>
      <p className="whitespace-pre-wrap text-xl leading-loose" dir={textDir(text)} data-testid="workflow-result">
        {text}
      </p>
    </section>
  );
}
