import { FormEvent, RefObject, useEffect, useState } from "react";
import { Archive, ChevronLeft, ChevronRight, Heart, Star, Trash2, X } from "lucide-react";
import { mediaUrl, type AssetItem, type TagItem, type XmpSyncResult } from "../api/client";

interface LoupeViewProps {
  asset: AssetItem;
  nextAsset?: AssetItem;
  prevAsset?: AssetItem;
  allTags: TagItem[];
  autoAdvance: boolean;
  isPinnedCompare: boolean;
  lastXmpResult?: XmpSyncResult;
  tagInputRef: RefObject<HTMLInputElement | null>;
  mutating: boolean;
  onToggleAutoAdvance: (value: boolean) => void;
  onPrev: () => void;
  onNext: () => void;
  onRate: (rating: number | null) => void;
  onAddTag: (tagName: string) => void;
  onRemoveTag: (tagId: string) => void;
  onAction: (action: "pick" | "unpick" | "archive" | "unarchive" | "trash") => void;
  onTogglePinCompare: () => void;
}

export function LoupeView({
  asset,
  nextAsset,
  prevAsset,
  allTags,
  autoAdvance,
  isPinnedCompare,
  lastXmpResult,
  tagInputRef,
  mutating,
  onToggleAutoAdvance,
  onPrev,
  onNext,
  onRate,
  onAddTag,
  onRemoveTag,
  onAction,
  onTogglePinCompare,
}: LoupeViewProps) {
  const [tagDraft, setTagDraft] = useState("");

  // Preload adjacent preview images so rapid stepping is instantaneous.
  useEffect(() => {
    const preload = [nextAsset, prevAsset].filter(
      (item): item is AssetItem => Boolean(item && item.type === "IMAGE"),
    );
    for (const item of preload) {
      const img = new Image();
      img.src = mediaUrl(item.id, "preview");
    }
  }, [nextAsset, prevAsset]);

  const handleTagSubmit = (e: FormEvent) => {
    e.preventDefault();
    const cleaned = tagDraft.trim();
    if (!cleaned) {
      return;
    }
    onAddTag(cleaned);
    setTagDraft("");
  };

  const exif = asset.exif;
  const sidecarPaths: string[] = lastXmpResult?.sidecar_paths?.length
    ? lastXmpResult.sidecar_paths
    : (asset.sidecar_paths ?? []);

  return (
    <div className="loupe-layout">
      <div className="stage">
        <button
          type="button"
          className="stage-nav-btn prev"
          aria-label="Previous asset"
          onClick={onPrev}
        >
          <ChevronLeft size={20} />
        </button>

        {asset.type === "VIDEO" ? (
          <video
            key={asset.id}
            className="stage-media"
            controls
            preload="metadata"
            poster={mediaUrl(asset.id, "preview")}
            src={mediaUrl(asset.id, "video")}
          />
        ) : (
          <img
            key={asset.id}
            className="stage-media"
            src={mediaUrl(asset.id, "preview")}
            alt={asset.original_file_name}
          />
        )}

        <button
          type="button"
          className="stage-nav-btn next"
          aria-label="Next asset"
          onClick={onNext}
        >
          <ChevronRight size={20} />
        </button>
      </div>

      <aside className="inspector">
        <div>
          <div style={{ fontWeight: 600, fontSize: 14, wordBreak: "break-word" }}>
            {asset.original_file_name}
          </div>
          <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>
            {asset.type} · {asset.visibility}
          </div>
        </div>

        <div>
          <h3 className="section-title">Star Rating (1–5, 0 clears)</h3>
          <div className="star-row">
            {[1, 2, 3, 4, 5].map((value) => {
              const filled = (asset.rating ?? 0) >= value;
              return (
                <button
                  key={value}
                  type="button"
                  className={`star-btn ${filled ? "filled" : ""}`}
                  aria-label={`Rate ${value} stars`}
                  disabled={mutating}
                  onClick={() => onRate(asset.rating === value ? null : value)}
                >
                  <Star size={16} fill={filled ? "currentColor" : "none"} />
                </button>
              );
            })}
            <button
              type="button"
              className="btn"
              style={{ marginLeft: 4, padding: "5px 8px", fontSize: 12 }}
              disabled={mutating}
              onClick={() => onRate(null)}
            >
              Clear
            </button>
          </div>
          <label
            style={{
              display: "flex",
              alignItems: "center",
              gap: 8,
              marginTop: 10,
              fontSize: 12,
              color: "var(--text-secondary)",
            }}
          >
            <input
              type="checkbox"
              checked={autoAdvance}
              onChange={(e) => onToggleAutoAdvance(e.target.checked)}
            />
            Auto-advance after rating
          </label>
        </div>

        <div>
          <h3 className="section-title">Quick Actions</h3>
          <div className="action-row">
            <button
              type="button"
              className={`btn ${asset.is_favorite ? "active-toggle" : ""}`}
              disabled={mutating}
              onClick={() => onAction(asset.is_favorite ? "unpick" : "pick")}
            >
              <Heart size={14} fill={asset.is_favorite ? "currentColor" : "none"} />
              {asset.is_favorite ? "Picked (P)" : "Pick (P)"}
            </button>
            <button
              type="button"
              className={`btn ${asset.visibility === "archive" ? "active-toggle" : ""}`}
              disabled={mutating}
              onClick={() =>
                onAction(asset.visibility === "archive" ? "unarchive" : "archive")
              }
            >
              <Archive size={14} />
              {asset.visibility === "archive" ? "Unarchive (A)" : "Archive (A)"}
            </button>
            <button
              type="button"
              className={`btn ${isPinnedCompare ? "active-toggle" : ""}`}
              onClick={onTogglePinCompare}
            >
              {isPinnedCompare ? "Pinned (C)" : "Pin Compare (C)"}
            </button>
            <button
              type="button"
              className="btn danger"
              disabled={mutating}
              onClick={() => onAction("trash")}
            >
              <Trash2 size={14} />
              Trash (X)
            </button>
          </div>
        </div>

        <div>
          <h3 className="section-title">Tags (T to focus)</h3>
          <div className="tag-chips">
            {(asset.tags ?? []).length === 0 && (
              <span style={{ fontSize: 12, color: "var(--text-muted)" }}>No tags yet</span>
            )}
            {(asset.tags ?? []).map((tag) => (
              <span key={tag.id} className="tag-chip">
                <span>{tag.value || tag.name}</span>
                <button
                  type="button"
                  aria-label={`Remove tag ${tag.value || tag.name}`}
                  onClick={() => onRemoveTag(tag.id)}
                >
                  <X size={12} />
                </button>
              </span>
            ))}
          </div>

          <form onSubmit={handleTagSubmit} style={{ display: "flex", gap: 6 }}>
            <input
              ref={tagInputRef}
              className="input"
              list="immich-tags-datalist"
              placeholder="Add tag (e.g. portfolio/keep)"
              style={{ flex: 1, minWidth: 0 }}
              value={tagDraft}
              onChange={(e) => setTagDraft(e.target.value)}
            />
            <datalist id="immich-tags-datalist">
              {allTags.map((t) => (
                <option key={t.id} value={t.value || t.name} />
              ))}
            </datalist>
            <button type="submit" className="btn" disabled={mutating || !tagDraft.trim()}>
              Add
            </button>
          </form>
        </div>

        <div>
          <h3 className="section-title">XMP Sidecar Sync</h3>
          <div style={{ display: "flex", flexDirection: "column", gap: 6, fontSize: 12 }}>
            {lastXmpResult && (
              <span
                className={`badge-pill ${
                  lastXmpResult.status === "written"
                    ? "ok"
                    : lastXmpResult.status === "failed"
                      ? "error"
                      : ""
                }`}
              >
                {lastXmpResult.status}: {lastXmpResult.detail}
              </span>
            )}
            {sidecarPaths.length > 0 ? (
              sidecarPaths.map((p) => (
                <code
                  key={p}
                  style={{
                    fontSize: 11,
                    color: "var(--text-secondary)",
                    wordBreak: "break-all",
                  }}
                >
                  {p}
                </code>
              ))
            ) : (
              <span style={{ color: "var(--text-muted)" }}>
                No local path mapped (set <code>IMMICH_PATH_MAP</code> in <code>.env</code>)
              </span>
            )}
          </div>
        </div>

        <div>
          <h3 className="section-title">EXIF & Paths</h3>
          <div className="kv-list">
            <span className="kv-label">Camera</span>
            <span className="kv-val">
              {[exif?.make, exif?.model].filter(Boolean).join(" ") || "—"}
            </span>
            <span className="kv-label">Lens</span>
            <span className="kv-val">{exif?.lens_model || "—"}</span>
            <span className="kv-label">Exposure</span>
            <span className="kv-val">
              {[
                exif?.focal_length ? `${exif.focal_length}mm` : null,
                exif?.f_number ? `f/${exif.f_number}` : null,
                exif?.exposure_time ? `${exif.exposure_time}s` : null,
                exif?.iso ? `ISO ${exif.iso}` : null,
              ]
                .filter(Boolean)
                .join(" · ") || "—"}
            </span>
            <span className="kv-label">Captured</span>
            <span className="kv-val">{exif?.date_time_original || asset.file_created_at}</span>
            <span className="kv-label">Immich Path</span>
            <span className="kv-val">{asset.original_path}</span>
          </div>
        </div>
      </aside>
    </div>
  );
}
