import { kalamApi, type KalamScript } from "sabbura-teleprompter/kalam";

import { API_BASE } from "@/lib/constants";

export type ScriptSummary = KalamScript;

export const teleprompterApi = kalamApi(API_BASE);

export const SCRIPTS_KEY = "teleprompter:scripts";

export function scriptHref(slug: string): string {
  return `/teleprompter/${encodeURIComponent(slug)}`;
}
