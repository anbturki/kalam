import type { ReactNode } from "react";

import { textDir } from "@/lib/bidi";

type PageHeaderProps = { title: string; description?: string; actions?: ReactNode };

export function PageHeader({ title, description, actions }: PageHeaderProps) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-4">
      <div className="flex min-w-0 flex-col gap-1">
        <h1 className="text-2xl font-semibold" dir={textDir(title)}>
          {title}
        </h1>
        {description ? <p className="max-w-prose text-sm text-muted-foreground" dir={textDir(description)}>{description}</p> : null}
      </div>
      {actions}
    </header>
  );
}
