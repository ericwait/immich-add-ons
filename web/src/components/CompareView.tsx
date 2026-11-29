import { PointerEvent, WheelEvent, useRef, useState } from "react";
import { RotateCcw, Star, X, ZoomIn, ZoomOut } from "lucide-react";
import { mediaUrl, type AssetItem } from "../api/client";

interface CompareViewProps {
  assets: AssetItem[];
  zoom: number;
  pan: { x: number; y: number };
  onZoomChange: (nextZoom: number) => void;
  onPanChange: (nextPan: { x: number; y: number }) => void;
  onResetTransform: () => void;
  onRateAsset: (assetId: string, rating: number | null) => void;
  onRemoveAsset: (assetId: string) => void;
}

export function CompareView({
  assets,
  zoom,
  pan,
  onZoomChange,
  onPanChange,
  onResetTransform,
  onRateAsset,
  onRemoveAsset,
}: CompareViewProps) {
  const dragOrigin = useRef<{ x: number; y: number; panX: number; panY: number } | null>(null);
  const [dragging, setDragging] = useState(false);

  if (assets.length === 0) {
    return (
      <div className="empty-state">
        <p style={{ margin: 0 }}>Pin 2 to 4 assets with C (or use the filmstrip pin button) to compare.</p>
      </div>
    );
  }

  const clampZoom = (val: number) => Math.min(8, Math.max(1, Number(val.toFixed(2))));

  const handleWheel = (e: WheelEvent<HTMLDivElement>) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.2 : 0.83;
    const next = clampZoom(zoom * factor);
    onZoomChange(next);
    if (next === 1) {
      onPanChange({ x: 0, y: 0 });
    }
  };

  const handlePointerDown = (e: PointerEvent<HTMLDivElement>) => {
    if (zoom <= 1) {
      return;
    }
    e.currentTarget.setPointerCapture(e.pointerId);
    dragOrigin.current = { x: e.clientX, y: e.clientY, panX: pan.x, panY: pan.y };
    setDragging(true);
  };

  const handlePointerMove = (e: PointerEvent<HTMLDivElement>) => {
    if (!dragging || !dragOrigin.current) {
      return;
    }
    onPanChange({
      x: dragOrigin.current.panX + (e.clientX - dragOrigin.current.x),
      y: dragOrigin.current.panY + (e.clientY - dragOrigin.current.y),
    });
  };

  const handlePointerUp = () => {
    dragOrigin.current = null;
    setDragging(false);
  };

  const colsClass =
    assets.length <= 2 ? "cols-2" : assets.length === 3 ? "cols-3" : "cols-4";

  return (
    <div className="compare-container">
      <div className="compare-toolbar">
        <span>
          Synced Compare ({assets.length} slots) · Scroll to zoom, drag to pan across all views
        </span>
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          <button
            type="button"
            className="btn"
            aria-label="Zoom out"
            onClick={() => onZoomChange(clampZoom(zoom / 1.25))}
          >
            <ZoomOut size={14} />
          </button>
          <span data-testid="compare-zoom-level">{zoom.toFixed(1)}x</span>
          <button
            type="button"
            className="btn"
            aria-label="Zoom in"
            onClick={() => onZoomChange(clampZoom(zoom * 1.25))}
          >
            <ZoomIn size={14} />
          </button>
          <button type="button" className="btn" onClick={onResetTransform}>
            <RotateCcw size={14} />
            Reset (R)
          </button>
        </div>
      </div>

      <div className={`compare-grid ${colsClass}`}>
        {assets.slice(0, 4).map((asset) => (
          <div key={asset.id} className="compare-slot">
            <div
              className="compare-viewport"
              onWheel={handleWheel}
              onPointerDown={handlePointerDown}
              onPointerMove={handlePointerMove}
              onPointerUp={handlePointerUp}
            >
              <img
                src={mediaUrl(asset.id, "preview")}
                alt={asset.original_file_name}
                style={{
                  transform: `translate(${pan.x}px, ${pan.y}px) scale(${zoom})`,
                }}
              />
            </div>
            <div className="compare-slot-bar">
              <span
                style={{
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                  maxWidth: 180,
                }}
              >
                {asset.original_file_name}
              </span>
              <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
                {[1, 2, 3, 4, 5].map((starVal) => {
                  const filled = (asset.rating ?? 0) >= starVal;
                  return (
                    <button
                      key={starVal}
                      type="button"
                      className={`star-btn ${filled ? "filled" : ""}`}
                      style={{ padding: "3px 5px" }}
                      aria-label={`Rate ${asset.original_file_name} ${starVal} stars`}
                      onClick={() =>
                        onRateAsset(asset.id, asset.rating === starVal ? null : starVal)
                      }
                    >
                      <Star size={12} fill={filled ? "currentColor" : "none"} />
                    </button>
                  );
                })}
                <button
                  type="button"
                  className="btn"
                  style={{ padding: "3px 6px" }}
                  aria-label={`Remove ${asset.original_file_name} from compare`}
                  onClick={() => onRemoveAsset(asset.id)}
                >
                  <X size={12} />
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
