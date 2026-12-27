import { Ban, Check, Clock, TriangleAlert } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Spinner } from "@/components/ui/spinner";
import { JOB_STATUS, type JobStatus } from "@/lib/constants";
import { STATUS_LABEL } from "@/lib/jobs";

export function StatusBadge({ status }: { status: JobStatus }) {
  const label = STATUS_LABEL[status];
  switch (status) {
    case JOB_STATUS.RUNNING:
      return (
        <Badge>
          <Spinner data-icon="inline-start" />
          {label}
        </Badge>
      );
    case JOB_STATUS.QUEUED:
      return (
        <Badge variant="outline">
          <Clock data-icon="inline-start" />
          {label}
        </Badge>
      );
    case JOB_STATUS.DONE:
      return (
        <Badge variant="secondary" className="text-success">
          <Check data-icon="inline-start" />
          {label}
        </Badge>
      );
    case JOB_STATUS.CANCELLED:
      return (
        <Badge variant="outline">
          <Ban data-icon="inline-start" />
          {label}
        </Badge>
      );
    default:
      return (
        <Badge variant="destructive">
          <TriangleAlert data-icon="inline-start" />
          {label}
        </Badge>
      );
  }
}
