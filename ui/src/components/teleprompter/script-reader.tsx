"use client";

import "@fontsource/atkinson-hyperlegible/400.css";
import "@fontsource/atkinson-hyperlegible/700.css";
import "sabbura-teleprompter/teleprompter.css";
import "sabbura-teleprompter/app.css";

import type { Manifest } from "sabbura-teleprompter";
import { kalamSource, Prompter } from "sabbura-teleprompter/page";
import { useEffect, useMemo, useState } from "react";

import { FullBleed } from "@/components/layout/app-shell";
import { API_BASE } from "@/lib/constants";

export function ScriptReader({ slug }: { slug: string }) {
  const source = useMemo(() => kalamSource(API_BASE, slug), [slug]);
  const [manifest, setManifest] = useState<Manifest>();
  const [error, setError] = useState<string>();

  useEffect(() => {
    source.load().then(setManifest, (cause: unknown) => setError(cause instanceof Error ? cause.message : String(cause)));
  }, [source]);

  return (
    <FullBleed>
      <div className="flex min-h-0 min-w-0 flex-1 flex-col bg-[#0b0f14]">
        {error ? <p className="status">{error}</p> : null}
        {!error && !manifest ? <p className="status">Loading the script…</p> : null}
        {manifest ? <Prompter initial={manifest} source={source} script={slug} backHref="/teleprompter" /> : null}
      </div>
    </FullBleed>
  );
}
