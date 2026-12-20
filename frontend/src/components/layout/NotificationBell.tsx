import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Briefcase, CheckCheck, ClipboardList, FileCheck, Mail, ShieldCheck } from "lucide-react";
import { apiRequest } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import { formatDate } from "@/lib/utils";
import { Button } from "@/components/ui/primitives";

interface NotificationItem {
  id: number;
  title: string;
  message: string;
  related_entity_type: string | null;
  related_entity_id: number | null;
  is_read: boolean;
  created_at: string;
}

function targetRouteFor(item: NotificationItem, role: string): string {
  const t = item.related_entity_type;
  if (role === "admin") {
    if (t === "gig" || t === "application" || t === "deliverable" || t === "employer" || t === "thread")
      return "/admin/mediator";
    return "/notifications";
  }
  if (role === "employer") {
    if (t === "application") return "/employer/gigs";
    if (t === "deliverable" || t === "payment") return "/employer/work-payments";
    if (t === "thread") return "/employer/messages";
    if (t === "gig") return "/employer/gigs";
    return "/notifications";
  }
  // student
  if (t === "payment") return "/student/earnings";
  if (t === "application" || t === "deliverable") return "/student/applications";
  return "/notifications";
}

function iconFor(type: string | null) {
  if (type === "gig") return Briefcase;
  if (type === "application") return ClipboardList;
  if (type === "deliverable") return FileCheck;
  if (type === "thread") return Mail;
  if (type === "employer") return ShieldCheck;
  return Bell;
}

export function NotificationBell() {
  const { session } = useAuth();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const [open, setOpen] = useState(false);
  const panelRef = useRef<HTMLDivElement>(null);

  const { data, isLoading, isError } = useQuery({
    queryKey: ["notifications"],
    queryFn: () =>
      apiRequest<{ unread_count: number; items: NotificationItem[] }>("/notifications"),
    enabled: Boolean(session),
    staleTime: 15000,
    refetchInterval: 30000,
    refetchIntervalInBackground: false,
  });

  const markRead = useMutation({
    mutationFn: (id: number) => apiRequest(`/notifications/${id}/read`, { method: "PATCH" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["nav-badges"] });
    },
  });

  const markAllRead = useMutation({
    mutationFn: () => apiRequest("/notifications/read-all", { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["nav-badges"] });
    },
  });

  useEffect(() => {
    const onOutside = (e: MouseEvent) => {
      if (panelRef.current && !panelRef.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onOutside);
    return () => document.removeEventListener("mousedown", onOutside);
  }, []);

  if (!session) return null;
  const unread = data?.unread_count ?? 0;
  const items = (data?.items || []).slice(0, 6);

  return (
    <div className="relative" ref={panelRef}>
      <button
        type="button"
        aria-label={`Notifications${unread > 0 ? ` (${unread} unread)` : ""}`}
        onClick={() => setOpen((v) => !v)}
        className="relative h-9 w-9 rounded-lg flex items-center justify-center hover:bg-muted text-foreground transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-red-500"
      >
        <Bell className="h-4 w-4" />
        {unread > 0 && (
          <>
            <span className="absolute -top-0.5 -right-0.5 min-w-[18px] h-[18px] px-1 rounded-full bg-red-600 text-white text-[10px] font-bold flex items-center justify-center tabular-nums leading-none">
              {unread > 99 ? "99+" : unread}
            </span>
          </>
        )}
      </button>

      {open && (
        <div className="fixed sm:absolute right-2 sm:right-0 top-16 sm:top-11 z-50 w-[calc(100vw-1rem)] sm:w-96 rounded-2xl border border-border bg-card shadow-xl overflow-hidden">
          <div className="px-4 py-3 border-b border-border flex items-center justify-between gap-2">
            <span className="text-sm font-bold text-foreground">
              Notifications {unread > 0 && <span className="text-red-600">({unread})</span>}
            </span>
            {unread > 0 && (
              <button
                onClick={() => markAllRead.mutate()}
                className="text-[11px] font-semibold text-red-600 hover:underline inline-flex items-center gap-1"
              >
                <CheckCheck className="h-3.5 w-3.5" /> Mark all read
              </button>
            )}
          </div>

          <div className="max-h-80 overflow-y-auto divide-y divide-border/70">
            {isLoading && (
              <p className="p-4 text-xs text-muted-foreground text-center">Loading...</p>
            )}
            {isError && (
              <p className="p-4 text-xs text-red-600 text-center">Could not load notifications.</p>
            )}
            {!isLoading && !isError && items.length === 0 && (
              <p className="p-6 text-xs text-muted-foreground text-center">
                No notifications yet.
              </p>
            )}
            {items.map((n) => {
              const Icon = iconFor(n.related_entity_type);
              return (
                <button
                  key={n.id}
                  onClick={() => {
                    if (!n.is_read) markRead.mutate(n.id);
                    setOpen(false);
                    navigate(targetRouteFor(n, session.role));
                  }}
                  className={`w-full text-left px-4 py-3 flex items-start gap-3 hover:bg-surface transition-colors ${
                    n.is_read ? "opacity-75" : "bg-red-50/50 dark:bg-red-950/20"
                  }`}
                >
                  <span className="mt-0.5 h-7 w-7 rounded-lg bg-red-600/10 text-red-600 flex items-center justify-center shrink-0">
                    <Icon className="h-3.5 w-3.5" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-xs font-semibold text-foreground truncate">{n.title}</p>
                      {!n.is_read && <span className="h-2 w-2 rounded-full bg-red-600 shrink-0" />}
                    </div>
                    <p className="text-[11px] text-muted-foreground line-clamp-2 mt-0.5">
                      {n.message}
                    </p>
                    <p className="text-[10px] text-muted-foreground/70 mt-1">
                      {formatDate(n.created_at)}
                    </p>
                  </div>
                </button>
              );
            })}
          </div>

          <div className="p-2 border-t border-border bg-surface">
            <Button
              variant="ghost"
              size="sm"
              className="w-full"
              onClick={() => {
                setOpen(false);
                navigate("/notifications");
              }}
            >
              View all notifications
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
