import { X } from "lucide-react";
import type { SyncLogEntry } from "../api/client";

interface SyncLogDrawerProps {
  open: boolean;
  entries: SyncLogEntry[];
  onClose: () => void;
  onRefresh: () => void;
}

export function SyncLogDrawer({ open, entries, onClose, onRefresh }: SyncLogDrawerProps) {
  if (!open) {
    return null;
  }

  return (
    <div className="drawer-backdrop" onClick={onClose}>
      <div className="drawer-panel" onClick={(e) => e.stopPropagation()}>
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          <h2 style={{ margin: 0, fontSize: 16 }}>Immich + XMP Sync Audit Log</h2>
          <div style={{ display: "flex", gap: 8 }}>
            <button type="button" className="btn" onClick={onRefresh}>
              Refresh
            </button>
            <button type="button" className="btn" aria-label="Close sync log" onClick={onClose}>
              <X size={14} />
            </button>
          </div>
        </div>

        {entries.length === 0 ? (
          <p style={{ color: "var(--text-secondary)", fontSize: 13 }}>
            No triage mutations recorded yet.
          </p>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
            {entries.map((entry) => (
              <div
                key={entry.id}
                style={{
                  border: "1px solid var(--border)",
                  borderRadius: 8,
                  padding: 10,
                  background: "var(--bg-elevated)",
                  fontSize: 12,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                  <strong>{entry.operation}</strong>
                  <span
                    className={`badge-pill ${
                      entry.xmp_status === "written"
                        ? "ok"
                        : entry.xmp_status === "failed"
                          ? "error"
                          : ""
                    }`}
                  >
                    XMP: {entry.xmp_status}
                  </span>
                </div>
                <div style={{ color: "var(--text-muted)", marginTop: 4 }}>
                  {entry.created_at} · {entry.user_email} · asset {entry.asset_id}
                </div>
                {entry.detail && <div style={{ marginTop: 4 }}>{entry.detail}</div>}
                {entry.xmp_paths.map((p) => (
                  <div key={p} style={{ marginTop: 2, color: "var(--text-secondary)" }}>
                    <code>{p}</code>
                  </div>
                ))}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
