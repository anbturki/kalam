import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { EPISODE_STATUSES, STATUS_LABEL, type EpisodeStatus } from "@/lib/plan";

type StatusSelectProps = { value: EpisodeStatus; onChange: (status: EpisodeStatus) => void };

export function StatusSelect({ value, onChange }: StatusSelectProps) {
  const pick = (next: string | null) => {
    const match = EPISODE_STATUSES.find((status) => status === next);
    if (match) onChange(match);
  };
  return (
    <Select value={value} onValueChange={pick}>
      <SelectTrigger size="sm" className="w-32" aria-label="Status">
        <SelectValue>{(status: string) => STATUS_LABEL[EPISODE_STATUSES.find((s) => s === status) ?? "idea"]}</SelectValue>
      </SelectTrigger>
      <SelectContent>
        <SelectGroup>
          {EPISODE_STATUSES.map((status) => (
            <SelectItem key={status} value={status}>
              {STATUS_LABEL[status]}
            </SelectItem>
          ))}
        </SelectGroup>
      </SelectContent>
    </Select>
  );
}
