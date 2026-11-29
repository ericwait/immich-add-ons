import { useEffect, useRef } from "react";
import { mediaUrl, type AssetItem } from "../api/client";

interface FilmstripProps {
  items: AssetItem[];
  activeIndex: number;
  pinnedIds: string[];
  onSelect: (index: number) => void;
  onTogglePin: (assetId: string) => void;
}

export function Filmstrip({
  items,
  activeIndex,
  pinnedIds,
  onSelect,
  onTogglePin,
}: FilmstripProps) {
  const activeRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    activeRef.current?.scrollIntoView({ block: "nearest", inline: "center", behavior: "smooth" });
  }, [activeIndex]);

  return (
    <div className="filmstrip" role="listbox" aria-label="Queue filmstrip">
      {items.map((item, idx) => {
        const isActive = idx === activeIndex;
        const isPinned = pinnedIds.includes(item.id);
        return (
          <div
            key={item.id}
            ref={isActive ? activeRef : undefined}
            className={`thumb-card ${isActive ? "active" : ""} ${isPinned ? "pinned" : ""}`}
            onClick={() => onSelect(idx)}
            role="option"
            aria-selected={isActive}
          >
            <img src={mediaUrl(item.id, "thumbnail")} alt={item.original_file_name} loading="lazy" />
            {item.rating ? <span className="thumb-badge">★ {item.rating}</span> : null}
            <button
              type="button"
              className={`thumb-pin ${isPinned ? "active" : ""}`}
              aria-label={`Pin ${item.original_file_name} to compare`}
              onClick={(e) => {
                e.stopPropagation();
                onTogglePin(item.id);
              }}
            >
              {isPinned ? "CMP" : "+"}
            </button>
          </div>
        );
      })}
    </div>
  );
}
