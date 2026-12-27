"use client";

import { Film } from "lucide-react";
import Image from "next/image";
import { useState } from "react";

import { thumbnailUrl } from "@/lib/video";
import { cn } from "@/lib/utils";

const WIDTH = 320;
const HEIGHT = 180;

type VideoThumbProps = { videoId: string; title: string; className?: string };

export function VideoThumb({ videoId, title, className }: VideoThumbProps) {
  const [failed, setFailed] = useState(false);
  const source = thumbnailUrl(videoId);

  return (
    <div className={cn("relative aspect-video shrink-0 overflow-hidden rounded-lg bg-muted", className)}>
      {source && !failed ? (
        <Image src={source} alt={title} width={WIDTH} height={HEIGHT} unoptimized className="size-full object-cover" onError={() => setFailed(true)} />
      ) : (
        <div className="flex size-full items-center justify-center text-muted-foreground">
          <Film className="size-5" />
        </div>
      )}
    </div>
  );
}
