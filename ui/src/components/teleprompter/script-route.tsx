"use client";

import { use } from "react";

import { ScriptReader } from "@/components/teleprompter/script-reader";

export function ScriptRoute({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = use(params);
  return <ScriptReader slug={decodeURIComponent(slug)} />;
}
