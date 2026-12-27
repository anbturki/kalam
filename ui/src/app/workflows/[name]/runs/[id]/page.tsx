import { Suspense } from "react";

import { Skeleton } from "@/components/ui/skeleton";
import { RunDetailRoute } from "@/components/workflows/run-detail-route";

export default function RunPage({ params }: PageProps<"/workflows/[name]/runs/[id]">) {
  return (
    <Suspense fallback={<Skeleton className="h-96 w-full" />}>
      <RunDetailRoute params={params} />
    </Suspense>
  );
}
