"use client";

import useSWR from "swr";

import { api } from "@/lib/api";
import {
  CONCURRENCY_OPTIONS,
  DEFAULT_LANGUAGE,
  DEFAULT_MODEL,
  type Concurrency,
  type EmbedModel,
  type Language,
} from "@/lib/constants";

type Defaults = { model: EmbedModel; language: Language; concurrency: Concurrency; maxUploadMb: number | undefined };

export function useDefaults(): Defaults {
  const { data } = useSWR("options", api.options, { revalidateOnFocus: false });
  const atOnce = CONCURRENCY_OPTIONS.find((option) => option === String(data?.default_videos_at_once));
  return {
    model: data?.default_model ?? DEFAULT_MODEL,
    language: data?.default_language ?? DEFAULT_LANGUAGE,
    concurrency: atOnce ?? CONCURRENCY_OPTIONS[0],
    maxUploadMb: data?.max_upload_mb,
  };
}
