"use client";

import { use } from "react";

import { SeriesPage } from "@/components/plan/series-page";

export function SeriesRoute({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  return <SeriesPage seriesId={id} />;
}
