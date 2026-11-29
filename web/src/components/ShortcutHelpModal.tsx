import { X } from "lucide-react";

interface ShortcutHelpModalProps {
  open: boolean;
  onClose: () => void;
}

const SHORTCUTS: Array<[string, string]> = [
  ["1 – 5", "Set star rating (auto-advances if enabled)"],
  ["0", "Clear star rating"],
  ["← / → or H / L", "Previous / Next asset"],
  ["P", "Toggle Pick / Favorite"],
  ["A", "Toggle Archive"],
  ["X", "Move asset to Immich Trash"],
  ["T", "Focus quick tag input"],
  ["C", "Pin / unpin active asset for Compare"],
  ["V", "Toggle Loupe / Compare view"],
  ["R", "Reset zoom & pan in Compare view"],
  ["?", "Show / hide this shortcut reference"],
];

export function ShortcutHelpModal({ open, onClose }: ShortcutHelpModalProps) {
  if (!open) {
    return null;
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            marginBottom: 14,
          }}
        >
          <h2 style={{ margin: 0, fontSize: 16 }}>Keyboard Shortcuts</h2>
          <button type="button" className="btn" aria-label="Close shortcuts" onClick={onClose}>
            <X size={14} />
          </button>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "130px 1fr", gap: "8px 12px", fontSize: 13 }}>
          {SHORTCUTS.map(([keys, desc]) => (
            <div key={keys} style={{ display: "contents" }}>
              <code>{keys}</code>
              <span style={{ color: "var(--text-secondary)" }}>{desc}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
