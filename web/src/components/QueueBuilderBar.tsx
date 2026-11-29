import { RefreshCw } from "lucide-react";
import type { QueueQueryRequest, QueueSourcesResponse } from "../api/generated";

type QueueMode = NonNullable<QueueQueryRequest["mode"]>;
type MediaTypeFilter = NonNullable<QueueQueryRequest["media_type"]>;

interface QueueBuilderBarProps {
  query: QueueQueryRequest;
  sources?: QueueSourcesResponse;
  total: number;
  currentIndex: number;
  visibleCount: number;
  loading: boolean;
  onChange: (next: QueueQueryRequest) => void;
  onRefresh: () => void;
}

const MODES: Array<{ id: QueueMode; label: string }> = [
  { id: "unrated", label: "Unrated" },
  { id: "album", label: "Album" },
  { id: "folder", label: "Folder" },
  { id: "date_range", label: "Date Range" },
  { id: "search", label: "Search" },
];

export function QueueBuilderBar({
  query,
  sources,
  total,
  currentIndex,
  visibleCount,
  loading,
  onChange,
  onRefresh,
}: QueueBuilderBarProps) {
  const mode = query.mode ?? "unrated";

  return (
    <div className="queue-bar">
      <div className="mode-tabs" role="tablist" aria-label="Queue mode">
        {MODES.map((m) => (
          <button
            key={m.id}
            type="button"
            className={`mode-tab ${mode === m.id ? "active" : ""}`}
            onClick={() =>
              onChange({
                ...query,
                mode: m.id,
                page: 1,
                album_id:
                  m.id === "album" ? query.album_id ?? sources?.albums[0]?.id ?? null : query.album_id,
                folder_path:
                  m.id === "folder"
                    ? query.folder_path ?? sources?.folders[0] ?? null
                    : query.folder_path,
              })
            }
          >
            {m.label}
          </button>
        ))}
      </div>

      {mode === "album" && (
        <select
          className="select"
          aria-label="Select album"
          value={query.album_id ?? ""}
          onChange={(e) => onChange({ ...query, album_id: e.target.value || null, page: 1 })}
        >
          <option value="">Choose album...</option>
          {sources?.albums.map((a) => (
            <option key={a.id} value={a.id}>
              {a.album_name} ({a.asset_count})
            </option>
          ))}
        </select>
      )}

      {mode === "folder" && (
        <select
          className="select"
          aria-label="Select folder"
          value={query.folder_path ?? ""}
          onChange={(e) => onChange({ ...query, folder_path: e.target.value || null, page: 1 })}
        >
          <option value="">Choose folder...</option>
          {sources?.folders.map((f) => (
            <option key={f} value={f}>
              {f}
            </option>
          ))}
        </select>
      )}

      {mode === "date_range" && (
        <>
          <input
            className="input"
            type="date"
            aria-label="Taken after"
            value={query.taken_after ? query.taken_after.slice(0, 10) : ""}
            onChange={(e) =>
              onChange({
                ...query,
                taken_after: e.target.value ? `${e.target.value}T00:00:00.000Z` : null,
                page: 1,
              })
            }
          />
          <span style={{ color: "var(--text-muted)", fontSize: 12 }}>to</span>
          <input
            className="input"
            type="date"
            aria-label="Taken before"
            value={query.taken_before ? query.taken_before.slice(0, 10) : ""}
            onChange={(e) =>
              onChange({
                ...query,
                taken_before: e.target.value ? `${e.target.value}T23:59:59.999Z` : null,
                page: 1,
              })
            }
          />
        </>
      )}

      {mode === "search" && (
        <input
          className="input"
          type="search"
          aria-label="Smart search query"
          placeholder="Search scenes, subjects, or leave blank..."
          style={{ minWidth: 230 }}
          value={query.search_query ?? ""}
          onChange={(e) => onChange({ ...query, search_query: e.target.value || null, page: 1 })}
        />
      )}

      <select
        className="select"
        aria-label="Media type"
        value={query.media_type ?? "ALL"}
        onChange={(e) =>
          onChange({ ...query, media_type: e.target.value as MediaTypeFilter, page: 1 })
        }
      >
        <option value="ALL">All Media</option>
        <option value="IMAGE">Photos Only</option>
        <option value="VIDEO">Videos Only</option>
      </select>

      <select
        className="select"
        aria-label="Sort order"
        value={query.order ?? "desc"}
        onChange={(e) =>
          onChange({ ...query, order: e.target.value as "desc" | "asc", page: 1 })
        }
      >
        <option value="desc">Newest First</option>
        <option value="asc">Oldest First</option>
      </select>

      <button
        type="button"
        className="btn"
        onClick={onRefresh}
        disabled={loading}
        aria-label="Reload queue"
      >
        <RefreshCw size={14} />
        {loading ? "Loading..." : "Reload"}
      </button>

      <div style={{ marginLeft: "auto", fontSize: 12, color: "var(--text-secondary)" }}>
        {visibleCount > 0 ? `${currentIndex + 1} / ${visibleCount} (total ${total})` : "0 assets"}
      </div>
    </div>
  );
}
