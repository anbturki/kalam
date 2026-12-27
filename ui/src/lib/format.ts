const SECONDS_PER_MINUTE = 60;
const SECONDS_PER_HOUR = 3600;

function pad(value: number): string {
  return String(value).padStart(2, "0");
}

export function clock(totalSeconds: number): string {
  const whole = Math.floor(totalSeconds);
  const hours = Math.floor(whole / SECONDS_PER_HOUR);
  const minutes = Math.floor((whole % SECONDS_PER_HOUR) / SECONDS_PER_MINUTE);
  const seconds = whole % SECONDS_PER_MINUTE;
  return hours > 0 ? `${hours}:${pad(minutes)}:${pad(seconds)}` : `${minutes}:${pad(seconds)}`;
}

export function formatNumber(value: number): string {
  return value.toLocaleString("en-US");
}

export function secondsBetween(from: string, to: string | null): number {
  const end = to ? new Date(to).getTime() : Date.now();
  return Math.max(0, (end - new Date(from).getTime()) / 1000);
}

export function duration(totalSeconds: number): string {
  if (totalSeconds < SECONDS_PER_MINUTE) return `${Math.round(totalSeconds)}s`;
  const minutes = Math.floor(totalSeconds / SECONDS_PER_MINUTE);
  if (minutes < SECONDS_PER_MINUTE) return `${minutes}m ${Math.round(totalSeconds % SECONDS_PER_MINUTE)}s`;
  return `${Math.floor(minutes / SECONDS_PER_MINUTE)}h ${minutes % SECONDS_PER_MINUTE}m`;
}

const TIME_UNITS = [
  { seconds: 86400, label: "d" },
  { seconds: 3600, label: "h" },
  { seconds: 60, label: "m" },
] as const;

export function timeAgo(iso: string): string {
  const elapsed = secondsBetween(iso, null);
  const unit = TIME_UNITS.find(({ seconds }) => elapsed >= seconds);
  return unit ? `${Math.floor(elapsed / unit.seconds)}${unit.label} ago` : "just now";
}
