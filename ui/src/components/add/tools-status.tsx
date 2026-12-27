"use client";

import { Check, X } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Skeleton } from "@/components/ui/skeleton";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useAsync } from "@/hooks/use-async";
import { api } from "@/lib/api";

export function ToolsStatus() {
  const tools = useAsync("doctor", api.doctor);

  if (tools.error) return <p className="text-sm text-destructive">{tools.error}</p>;
  if (!tools.data) return <Skeleton className="h-6 w-56" />;

  return (
    <ul className="flex flex-wrap gap-2">
      {tools.data.map((tool) => (
        <li key={tool.name}>
          <Tooltip>
            <TooltipTrigger render={<Badge variant={tool.ok ? "secondary" : "destructive"} />}>
              {tool.ok ? <Check data-icon="inline-start" /> : <X data-icon="inline-start" />}
              {tool.name}
            </TooltipTrigger>
            <TooltipContent>{tool.detail}</TooltipContent>
          </Tooltip>
        </li>
      ))}
    </ul>
  );
}
