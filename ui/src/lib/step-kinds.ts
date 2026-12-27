import { ArrowLeftRight, BookMarked, ScanText, Search, Sparkles, SpellCheck, type LucideIcon } from "lucide-react";

import { STEP_KIND } from "@/lib/constants";
import type { StepKind } from "@/lib/workflow-definition";

export const KIND_ICON: Record<StepKind, LucideIcon> = {
  [STEP_KIND.LLM]: Sparkles,
  [STEP_KIND.FIND]: Search,
  [STEP_KIND.COVER]: ScanText,
  [STEP_KIND.DIRECTION]: ArrowLeftRight,
  [STEP_KIND.GLOSSARY]: BookMarked,
  [STEP_KIND.NORMALIZE]: SpellCheck,
};
