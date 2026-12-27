"use client";

import { Upload } from "lucide-react";
import { useState } from "react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Field, FieldLabel } from "@/components/ui/field";
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { planApi, type ImportResult } from "@/lib/plan";

type ImportSheetProps = { open: boolean; onOpenChange: (open: boolean) => void; onImported: (result: ImportResult) => void };

export function ImportSheet({ open, onOpenChange, onImported }: ImportSheetProps) {
  const [markdown, setMarkdown] = useState("");
  const [replace, setReplace] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const result = await planApi.importDocument(markdown, replace);
      setMarkdown("");
      onImported(result);
      onOpenChange(false);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "could not import");
    } finally {
      setBusy(false);
    }
  };

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent className="sm:max-w-xl">
        <SheetHeader>
          <SheetTitle>Import a plan</SheetTitle>
          <SheetDescription>
            Paste a plan document as markdown: a title, a Playlist table, a course table, one episode table per playlist and a rules table.
          </SheetDescription>
        </SheetHeader>
        <div className="flex flex-1 flex-col gap-3 overflow-y-auto px-4">
          <Field>
            <FieldLabel htmlFor="plan-markdown">Plan document</FieldLabel>
            <Textarea id="plan-markdown" rows={16} dir="auto" className="font-mono text-xs" value={markdown} onChange={(event) => setMarkdown(event.target.value)} />
          </Field>
          <label className="flex items-center gap-2 text-sm">
            <Checkbox checked={replace} onCheckedChange={(checked) => setReplace(checked === true)} />
            Replace a series with the same title
          </label>
          {error ? (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          ) : null}
        </div>
        <SheetFooter>
          <Button disabled={busy || markdown.trim() === ""} onClick={() => void submit()}>
            {busy ? <Spinner data-icon="inline-start" /> : <Upload data-icon="inline-start" />}
            Import
          </Button>
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}
