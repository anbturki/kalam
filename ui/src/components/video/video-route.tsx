"use client";

import { use } from "react";

import { TranscriptView } from "@/components/video/transcript-view";

export function VideoRoute({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  return <TranscriptView videoId={decodeURIComponent(id)} />;
}
