import { Bot, User, CheckCircle2, XCircle } from "lucide-react";
import { formatRelative } from "@/lib/format";
import type { AuditEvent } from "@/lib/api/types";
import { cn } from "@/lib/utils";

export function ActivityFeed({ events, limit }: { events: AuditEvent[]; limit?: number }) {
  const list = limit ? events.slice(0, limit) : events;
  if (list.length === 0) {
    return <p className="text-sm text-muted-foreground">No activity yet.</p>;
  }
  return (
    <ul className="divide-y divide-border">
      {list.map((ev) => {
        const Icon = ev.actor === "system" ? Bot : User;
        const Status = ev.status === "ok" ? CheckCircle2 : XCircle;
        return (
          <li key={ev.id} className="flex items-start gap-3 py-3">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-muted text-muted-foreground">
              <Icon className="h-3.5 w-3.5" />
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-sm text-foreground">{ev.message}</p>
              <p className="mt-0.5 text-xs text-muted-foreground">
                {ev.actorName} · {formatRelative(ev.at)}
              </p>
            </div>
            <Status
              className={cn(
                "h-4 w-4 shrink-0 mt-0.5",
                ev.status === "ok" ? "text-success" : "text-destructive",
              )}
            />
          </li>
        );
      })}
    </ul>
  );
}
