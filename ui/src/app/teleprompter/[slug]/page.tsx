import { Suspense } from "react";

import { ScriptRoute } from "@/components/teleprompter/script-route";
import { Skeleton } from "@/components/ui/skeleton";

export default function ScriptRoutePage({ params }: PageProps<"/teleprompter/[slug]">) {
  return (
    <Suspense fallback={<Skeleton className="h-96 w-full" />}>
      <ScriptRoute params={params} />
    </Suspense>
  );
}
