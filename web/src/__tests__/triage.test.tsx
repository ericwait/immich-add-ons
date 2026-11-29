import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { CompareView } from "../components/CompareView";
import { useKeyboardShortcuts } from "../hooks/useKeyboardShortcuts";
import type { AssetItem } from "../api/client";

function ShortcutHarness({
  onRate,
  onNext,
}: {
  onRate: (rating: number | null) => void;
  onNext: () => void;
}) {
  useKeyboardShortcuts({
    enabled: true,
    onRate,
    onNext,
    onPrev: vi.fn(),
    onTogglePick: vi.fn(),
    onToggleArchive: vi.fn(),
    onTrash: vi.fn(),
    onFocusTagInput: vi.fn(),
    onTogglePinCompare: vi.fn(),
    onToggleViewMode: vi.fn(),
    onResetCompareZoom: vi.fn(),
    onToggleHelp: vi.fn(),
  });
  return <input aria-label="tag-box" />;
}

describe("keyboard shortcuts", () => {
  it("triggers star rating and navigation keys outside inputs", () => {
    const onRate = vi.fn();
    const onNext = vi.fn();
    render(<ShortcutHarness onRate={onRate} onNext={onNext} />);

    fireEvent.keyDown(window, { key: "4" });
    expect(onRate).toHaveBeenCalledWith(4);

    fireEvent.keyDown(window, { key: "0" });
    expect(onRate).toHaveBeenCalledWith(null);

    fireEvent.keyDown(window, { key: "ArrowRight" });
    expect(onNext).toHaveBeenCalledTimes(1);
  });

  it("ignores shortcuts while typing in an input", () => {
    const onRate = vi.fn();
    render(<ShortcutHarness onRate={onRate} onNext={vi.fn()} />);

    const input = screen.getByLabelText("tag-box");
    fireEvent.keyDown(input, { key: "5" });
    expect(onRate).not.toHaveBeenCalled();
  });
});

describe("CompareView", () => {
  const sampleAssets: AssetItem[] = [
    {
      id: "a1",
      type: "IMAGE",
      original_file_name: "IMG_001.CR3",
      original_path: "/external/IMG_001.CR3",
      file_created_at: "2026-10-01T00:00:00Z",
      rating: 3,
    },
    {
      id: "a2",
      type: "IMAGE",
      original_file_name: "IMG_002.CR3",
      original_path: "/external/IMG_002.CR3",
      file_created_at: "2026-10-01T00:00:01Z",
      rating: 5,
    },
  ];

  it("renders slots and wires zoom/reset/rating controls", () => {
    const onZoomChange = vi.fn();
    const onReset = vi.fn();
    const onRate = vi.fn();
    render(
      <CompareView
        assets={sampleAssets}
        zoom={2}
        pan={{ x: 10, y: 5 }}
        onZoomChange={onZoomChange}
        onPanChange={vi.fn()}
        onResetTransform={onReset}
        onRateAsset={onRate}
        onRemoveAsset={vi.fn()}
      />,
    );

    expect(screen.getByTestId("compare-zoom-level")).toHaveTextContent("2.0x");
    fireEvent.click(screen.getByLabelText("Zoom in"));
    expect(onZoomChange).toHaveBeenCalledWith(2.5);

    fireEvent.click(screen.getByText("Reset (R)"));
    expect(onReset).toHaveBeenCalledTimes(1);

    fireEvent.click(screen.getByLabelText("Rate IMG_001.CR3 4 stars"));
    expect(onRate).toHaveBeenCalledWith("a1", 4);
  });
});
