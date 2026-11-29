import { useEffect } from "react";

export interface ShortcutHandlers {
  enabled: boolean;
  onRate: (rating: number | null) => void;
  onNext: () => void;
  onPrev: () => void;
  onTogglePick: () => void;
  onToggleArchive: () => void;
  onTrash: () => void;
  onFocusTagInput: () => void;
  onTogglePinCompare: () => void;
  onToggleViewMode: () => void;
  onResetCompareZoom: () => void;
  onToggleHelp: () => void;
}

function isEditableElement(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) {
    return false;
  }
  const tag = target.tagName.toUpperCase();
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") {
    return true;
  }
  return target.isContentEditable;
}

export function useKeyboardShortcuts(handlers: ShortcutHandlers): void {
  useEffect(() => {
    if (!handlers.enabled) {
      return;
    }

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.ctrlKey || event.metaKey || event.altKey) {
        return;
      }
      if (isEditableElement(event.target)) {
        return;
      }

      const key = event.key;
      if (key >= "1" && key <= "5") {
        event.preventDefault();
        handlers.onRate(Number(key));
        return;
      }
      if (key === "0") {
        event.preventDefault();
        handlers.onRate(null);
        return;
      }

      switch (key.toLowerCase()) {
        case "arrowright":
        case "l":
          event.preventDefault();
          handlers.onNext();
          break;
        case "arrowleft":
        case "h":
          event.preventDefault();
          handlers.onPrev();
          break;
        case "p":
          event.preventDefault();
          handlers.onTogglePick();
          break;
        case "a":
          event.preventDefault();
          handlers.onToggleArchive();
          break;
        case "x":
          event.preventDefault();
          handlers.onTrash();
          break;
        case "t":
          event.preventDefault();
          handlers.onFocusTagInput();
          break;
        case "c":
          event.preventDefault();
          handlers.onTogglePinCompare();
          break;
        case "v":
          event.preventDefault();
          handlers.onToggleViewMode();
          break;
        case "r":
          event.preventDefault();
          handlers.onResetCompareZoom();
          break;
        case "?":
          event.preventDefault();
          handlers.onToggleHelp();
          break;
      }
    };

    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [handlers]);
}
