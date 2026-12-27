import { Suspense } from "react";

import { JobDetailRoute } from "@/components/jobs/job-detail-route";
import { Skeleton } from "@/components/ui/skeleton";

export default function JobDetailPage({ params }: PageProps<"/jobs/[id]">) {
  return (
    <Suspense fallback={<Skeleton className="h-96 w-full" />}>
      <JobDetailRoute params={params} />
    </Suspense>
  );
}
