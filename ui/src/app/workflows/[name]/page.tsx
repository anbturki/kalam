import { Suspense } from "react";

import { Skeleton } from "@/components/ui/skeleton";
import { WorkflowDetailRoute } from "@/components/workflows/workflow-detail-route";

export default function WorkflowPage({ params }: PageProps<"/workflows/[name]">) {
  return (
    <Suspense fallback={<Skeleton className="h-96 w-full" />}>
      <WorkflowDetailRoute params={params} />
    </Suspense>
  );
}
