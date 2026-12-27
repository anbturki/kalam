import { Suspense } from "react";

import { Skeleton } from "@/components/ui/skeleton";
import { VideoRoute } from "@/components/video/video-route";

export default function VideoPage({ params }: PageProps<"/videos/[id]">) {
  return (
    <Suspense fallback={<Skeleton className="h-96 w-full" />}>
      <VideoRoute params={params} />
    </Suspense>
  );
}
