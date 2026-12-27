import Link from "next/link";

import { VideoThumb } from "@/components/shared/video-thumb";
import type { Video } from "@/lib/api";
import { textDir } from "@/lib/bidi";

const VISIBLE = 6;

export function LatestVideos({ videos }: { videos: Video[] }) {
  return (
    <section className="flex flex-col gap-2">
      <div className="flex items-center justify-between">
        <h2 className="text-xs font-medium text-muted-foreground">Latest indexed</h2>
        <Link href="/library" className="text-xs text-muted-foreground hover:text-foreground">
          Library
        </Link>
      </div>
      <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
        {videos.slice(0, VISIBLE).map((video) => (
          <li key={video.video_id}>
            <Link href={`/videos/${video.video_id}`} className="group flex flex-col gap-1.5">
              <VideoThumb videoId={video.video_id} title={video.title} className="w-full rounded-md" />
              <span className="line-clamp-2 text-xs leading-snug group-hover:text-primary" dir={textDir(video.title)}>
                {video.title}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
