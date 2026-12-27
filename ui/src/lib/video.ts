const OWN_PREFIX = "own-";
const THUMBNAIL_HOST = "https://i.ytimg.com/vi";
const THUMBNAIL_FILE = "mqdefault.jpg";
const SECONDS_PER_HOUR = 3600;

export function isOwnVideo(videoId: string): boolean {
  return videoId.startsWith(OWN_PREFIX);
}

export function thumbnailUrl(videoId: string): string | null {
  return isOwnVideo(videoId) ? null : `${THUMBNAIL_HOST}/${videoId}/${THUMBNAIL_FILE}`;
}

export function hoursOf(seconds: number): number {
  return seconds / SECONDS_PER_HOUR;
}
