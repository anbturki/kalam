"use client";

import { Trash2 } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";

type RemoveButtonProps = { videoId: string; onRemoved: () => void };

export function RemoveButton({ videoId, onRemoved }: RemoveButtonProps) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);

  const remove = async () => {
    setBusy(true);
    try {
      await api.removeVideo(videoId);
      onRemoved();
    } finally {
      setBusy(false);
      setConfirming(false);
    }
  };

  if (!confirming) {
    return (
      <Button variant="ghost" size="icon-sm" aria-label="Remove video" className="text-muted-foreground hover:text-destructive" onClick={() => setConfirming(true)}>
        <Trash2 />
      </Button>
    );
  }

  return (
    <div className="flex gap-1">
      <Button variant="destructive" size="xs" disabled={busy} onClick={() => void remove()}>
        Remove
      </Button>
      <Button variant="ghost" size="xs" disabled={busy} onClick={() => setConfirming(false)}>
        Cancel
      </Button>
    </div>
  );
}
