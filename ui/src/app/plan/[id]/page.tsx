import { Suspense } from "react";

import { SeriesRoute } from "@/components/plan/series-route";
import { Skeleton } from "@/components/ui/skeleton";

export default function SeriesRoutePage({ params }: PageProps<"/plan/[id]">) {
  return (
    <Suspense fallback={<Skeleton className="h-96 w-full" />}>
      <SeriesRoute params={params} />
    </Suspense>
  );
}
