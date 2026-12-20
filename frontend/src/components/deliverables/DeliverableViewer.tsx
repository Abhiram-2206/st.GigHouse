import { useEffect, useState } from "react";
import {
  Code2,
  Download,
  ExternalLink,
  Eye,
  FileText,
  Film,
  Globe,
  Image as ImageIcon,
  X,
} from "lucide-react";
import { getStoredToken } from "@/api/client";
import { Badge, Button } from "@/components/ui/primitives";

const API_ORIGIN = (
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api"
).replace(/\/api\/?$/, "");

export interface DeliverableFileItem {
  file_id?: number | null;
  file_name: string;
  size_mb: number;
  mime_type?: string | null;
  download_url?: string | null;
}

function classifyUrl(url: string): { label: string; kind: "repo" | "video" | "web" | "drive" } {
  const lower = url.toLowerCase();
  if (lower.includes("github.com") || lower.includes("gitlab.com"))
    return { label: lower.includes("gitlab.com") ? "GitLab Repository" : "GitHub Repository", kind: "repo" };
  if (lower.includes("instagram.com")) return { label: "Instagram Reel / Post", kind: "video" };
  if (lower.includes("youtube.com") || lower.includes("youtu.be"))
    return { label: "YouTube Video", kind: "video" };
  if (lower.includes("drive.google.com")) return { label: "Google Drive Link", kind: "drive" };
  return { label: "External Website", kind: "web" };
}

function extOf(name: string): string {
  const idx = name.lastIndexOf(".");
  return idx >= 0 ? name.slice(idx).toLowerCase() : "";
}

function AuthenticatedFileCard({ file }: { file: DeliverableFileItem }) {
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lightbox, setLightbox] = useState(false);

  const ext = extOf(file.file_name);
  const isImage = [".png", ".jpg", ".jpeg", ".webp"].includes(ext);
  const isPdf = ext === ".pdf";
  const isVideo = [".mp4", ".webm"].includes(ext);

  const fetchBlob = async (): Promise<string | null> => {
    if (blobUrl) return blobUrl;
    if (!file.download_url) return null;
    setLoading(true);
    setError(null);
    try {
      const token = getStoredToken();
      const res = await fetch(`${API_ORIGIN}${file.download_url}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!res.ok) throw new Error(`File access failed (${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      setBlobUrl(url);
      return url;
    } catch (e) {
      setError((e as Error).message);
      return null;
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    return () => {
      if (blobUrl) URL.revokeObjectURL(blobUrl);
    };
  }, [blobUrl]);

  const handleDownload = async () => {
    const url = await fetchBlob();
    if (!url) return;
    const a = document.createElement("a");
    a.href = url;
    a.download = file.file_name;
    a.click();
  };

  const Icon = isImage ? ImageIcon : isVideo ? Film : FileText;

  return (
    <div className="rounded-xl border border-border bg-surface p-3 space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <Icon className="h-4 w-4 text-red-600 shrink-0" />
          <span className="text-xs font-semibold text-foreground truncate">{file.file_name}</span>
          <Badge variant="outline">{file.size_mb.toFixed(2)} MB</Badge>
        </div>
        {file.download_url && (
          <div className="flex gap-1.5">
            {(isImage || isPdf || isVideo) && (
              <Button size="sm" variant="outline" onClick={async () => { const u = await fetchBlob(); if (u && isImage) setLightbox(true); }} disabled={loading}>
                <Eye className="h-3.5 w-3.5" /> {loading ? "Loading..." : "Preview"}
              </Button>
            )}
            <Button size="sm" variant="outline" onClick={handleDownload} disabled={loading}>
              <Download className="h-3.5 w-3.5" /> Download
            </Button>
          </div>
        )}
      </div>

      {error && <p className="text-[11px] text-red-600">{error}</p>}

      {blobUrl && isImage && (
        <img
          src={blobUrl}
          alt={file.file_name}
          onClick={() => setLightbox(true)}
          className="max-h-48 rounded-lg border border-border cursor-pointer object-contain bg-card"
        />
      )}
      {blobUrl && isPdf && (
        <iframe
          src={blobUrl}
          title={file.file_name}
          className="w-full h-72 rounded-lg border border-border bg-card"
        />
      )}
      {blobUrl && isVideo && (
        <video controls src={blobUrl} className="w-full max-h-64 rounded-lg border border-border bg-black" />
      )}
      {!isImage && !isPdf && !isVideo && (
        <p className="text-[11px] text-muted-foreground">
          Document/archive file — use Download to open locally.
        </p>
      )}

      {lightbox && blobUrl && (
        <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center p-4" onClick={() => setLightbox(false)}>
          <div className="relative max-w-4xl max-h-[90vh]" onClick={(e) => e.stopPropagation()}>
            <button
              aria-label="Close preview"
              onClick={() => setLightbox(false)}
              className="absolute -top-3 -right-3 h-8 w-8 rounded-full bg-red-600 text-white flex items-center justify-center"
            >
              <X className="h-4 w-4" />
            </button>
            <img src={blobUrl} alt={file.file_name} className="max-h-[85vh] rounded-xl object-contain" />
          </div>
        </div>
      )}
    </div>
  );
}

export function DeliverableViewer({
  files = [],
  externalUrls = [],
}: {
  files?: DeliverableFileItem[];
  externalUrls?: string[];
}) {
  if (files.length === 0 && externalUrls.length === 0) {
    return <p className="text-xs text-muted-foreground">No files or external links attached.</p>;
  }

  return (
    <div className="space-y-2">
      {files.map((f, idx) => (
        <AuthenticatedFileCard key={`${f.file_name}-${idx}`} file={f} />
      ))}
      {externalUrls.map((url, idx) => {
        const safe = url.startsWith("http://") || url.startsWith("https://");
        if (!safe) return null;
        const meta = classifyUrl(url);
        const LinkIcon = meta.kind === "repo" ? Code2 : meta.kind === "video" ? Film : Globe;
        return (
          <div
            key={`${url}-${idx}`}
            className="rounded-xl border border-border bg-surface p-3 flex flex-wrap items-center justify-between gap-2"
          >
            <div className="flex items-center gap-2 min-w-0">
              <LinkIcon className="h-4 w-4 text-red-600 shrink-0" />
              <div className="min-w-0">
                <p className="text-xs font-semibold text-foreground">{meta.label}</p>
                <p className="text-[11px] text-muted-foreground truncate max-w-md">{url}</p>
              </div>
            </div>
            <a href={url} target="_blank" rel="noopener noreferrer">
              <Button size="sm" variant="outline">
                <ExternalLink className="h-3.5 w-3.5" /> Open Link
              </Button>
            </a>
          </div>
        );
      })}
    </div>
  );
}
