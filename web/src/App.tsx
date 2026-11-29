import { useCallback, useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Columns2, FileClock, HelpCircle, Image as ImageIcon, Layers, LogOut } from "lucide-react";
import {
  api,
  upsertAssetInList,
  type AssetItem,
  type QueueQueryRequest,
  type XmpSyncResult,
} from "./api/client";
import { CompareView } from "./components/CompareView";
import { Filmstrip } from "./components/Filmstrip";
import { LoginPage } from "./components/LoginPage";
import { LoupeView } from "./components/LoupeView";
import { QueueBuilderBar } from "./components/QueueBuilderBar";
import { ShortcutHelpModal } from "./components/ShortcutHelpModal";
import { SyncLogDrawer } from "./components/SyncLogDrawer";
import { useKeyboardShortcuts } from "./hooks/useKeyboardShortcuts";

export function App() {
  const queryClient = useQueryClient();
  const [queueQuery, setQueueQuery] = useState<QueueQueryRequest>({
    mode: "unrated",
    media_type: "ALL",
    order: "desc",
    page: 1,
    size: 100,
  });
  const [items, setItems] = useState<AssetItem[]>([]);
  const [totalCount, setTotalCount] = useState(0);
  const [activeIndex, setActiveIndex] = useState(0);
  const [viewMode, setViewMode] = useState<"loupe" | "compare">("loupe");
  const [pinnedIds, setPinnedIds] = useState<string[]>([]);
  const [autoAdvance, setAutoAdvance] = useState(true);
  const [mutating, setMutating] = useState(false);
  const [lastXmpMap, setLastXmpMap] = useState<Record<string, XmpSyncResult>>({});
  const [toast, setToast] = useState<{ text: string; isError?: boolean } | null>(null);
  const [syncDrawerOpen, setSyncDrawerOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  const [compareZoom, setCompareZoom] = useState(1);
  const [comparePan, setComparePan] = useState({ x: 0, y: 0 });
  const tagInputRef = useRef<HTMLInputElement | null>(null);

  const showToast = useCallback((text: string, isError = false) => {
    setToast({ text, isError });
  }, []);

  useEffect(() => {
    if (!toast) {
      return;
    }
    const id = window.setTimeout(() => setToast(null), 4000);
    return () => window.clearTimeout(id);
  }, [toast]);

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: api.health,
  });

  const meQuery = useQuery({
    queryKey: ["me"],
    queryFn: api.me,
    retry: false,
  });

  const isAuthenticated = Boolean(meQuery.data);

  const sourcesQuery = useQuery({
    queryKey: ["sources"],
    queryFn: api.queueSources,
    enabled: isAuthenticated,
  });

  const queueResultQuery = useQuery({
    queryKey: ["queue", queueQuery],
    queryFn: () => api.queryQueue(queueQuery),
    enabled: isAuthenticated,
  });

  const syncLogQuery = useQuery({
    queryKey: ["syncLog"],
    queryFn: () => api.syncLog(100),
    enabled: isAuthenticated && syncDrawerOpen,
  });

  useEffect(() => {
    if (!queueResultQuery.data) {
      return;
    }
    setItems(queueResultQuery.data.items);
    setTotalCount(queueResultQuery.data.total);
    setActiveIndex(0);
  }, [queueResultQuery.data]);

  const activeAsset = items[activeIndex];

  const stepNext = useCallback(() => {
    setActiveIndex((idx) => (items.length ? Math.min(items.length - 1, idx + 1) : 0));
  }, [items.length]);

  const stepPrev = useCallback(() => {
    setActiveIndex((idx) => Math.max(0, idx - 1));
  }, []);

  const handleRateAsset = useCallback(
    async (assetId: string, rating: number | null, advanceOnLoupe: boolean) => {
      setMutating(true);
      try {
        const res = await api.setRating(assetId, rating);
        setItems((prev) => upsertAssetInList(prev, res.asset));
        setLastXmpMap((prev) => ({ ...prev, [assetId]: res.xmp }));
        showToast(
          rating ? `Rated ${rating}★ · XMP ${res.xmp.status}` : `Rating cleared · XMP ${res.xmp.status}`,
        );
        if (advanceOnLoupe && autoAdvance && viewMode === "loupe") {
          stepNext();
        }
      } catch (err) {
        showToast(err instanceof Error ? err.message : "Failed to update rating", true);
      } finally {
        setMutating(false);
      }
    },
    [autoAdvance, showToast, stepNext, viewMode],
  );

  const handleAddTag = useCallback(
    async (assetId: string, tagName: string) => {
      setMutating(true);
      try {
        const res = await api.updateTags(assetId, { add_tags: [tagName] });
        setItems((prev) => upsertAssetInList(prev, res.asset));
        setLastXmpMap((prev) => ({ ...prev, [assetId]: res.xmp }));
        await queryClient.invalidateQueries({ queryKey: ["sources"] });
        showToast(`Added tag "${tagName}" · XMP ${res.xmp.status}`);
      } catch (err) {
        showToast(err instanceof Error ? err.message : "Failed to add tag", true);
      } finally {
        setMutating(false);
      }
    },
    [queryClient, showToast],
  );

  const handleRemoveTag = useCallback(
    async (assetId: string, tagId: string) => {
      setMutating(true);
      try {
        const res = await api.updateTags(assetId, { remove_tag_ids: [tagId] });
        setItems((prev) => upsertAssetInList(prev, res.asset));
        setLastXmpMap((prev) => ({ ...prev, [assetId]: res.xmp }));
        showToast(`Removed tag · XMP ${res.xmp.status}`);
      } catch (err) {
        showToast(err instanceof Error ? err.message : "Failed to remove tag", true);
      } finally {
        setMutating(false);
      }
    },
    [showToast],
  );

  const handleAction = useCallback(
    async (assetId: string, action: "pick" | "unpick" | "archive" | "unarchive" | "trash") => {
      setMutating(true);
      try {
        const res = await api.applyAction(assetId, action);
        if (action === "trash") {
          setItems((prev) => {
            const next = prev.filter((a) => a.id !== assetId);
            setActiveIndex((idx) => Math.max(0, Math.min(idx, next.length - 1)));
            return next;
          });
          setPinnedIds((prev) => prev.filter((id) => id !== assetId));
          showToast("Moved asset to Immich trash");
        } else {
          setItems((prev) => upsertAssetInList(prev, res.asset));
          setLastXmpMap((prev) => ({ ...prev, [assetId]: res.xmp }));
          showToast(`Action "${action}" synced · XMP ${res.xmp.status}`);
        }
      } catch (err) {
        showToast(err instanceof Error ? err.message : `Failed action ${action}`, true);
      } finally {
        setMutating(false);
      }
    },
    [showToast],
  );

  const togglePinCompare = useCallback((assetId: string) => {
    setPinnedIds((prev) => {
      if (prev.includes(assetId)) {
        return prev.filter((id) => id !== assetId);
      }
      if (prev.length >= 4) {
        return [...prev.slice(1), assetId];
      }
      return [...prev, assetId];
    });
  }, []);

  const toggleViewMode = useCallback(() => {
    setViewMode((current) => {
      if (current === "loupe") {
        if (pinnedIds.length < 2 && activeAsset) {
          const neighbor = items[activeIndex + 1] ?? items[activeIndex - 1];
          const autoPins = [activeAsset.id, ...(neighbor ? [neighbor.id] : [])];
          setPinnedIds((prev) => Array.from(new Set([...prev, ...autoPins])).slice(0, 4));
        }
        return "compare";
      }
      return "loupe";
    });
  }, [activeAsset, activeIndex, items, pinnedIds.length]);

  useKeyboardShortcuts({
    enabled: isAuthenticated && !helpOpen && !syncDrawerOpen,
    onRate: (rating) => {
      if (activeAsset) {
        void handleRateAsset(activeAsset.id, rating, true);
      }
    },
    onNext: stepNext,
    onPrev: stepPrev,
    onTogglePick: () => {
      if (activeAsset) {
        void handleAction(activeAsset.id, activeAsset.is_favorite ? "unpick" : "pick");
      }
    },
    onToggleArchive: () => {
      if (activeAsset) {
        void handleAction(
          activeAsset.id,
          activeAsset.visibility === "archive" ? "unarchive" : "archive",
        );
      }
    },
    onTrash: () => {
      if (activeAsset) {
        void handleAction(activeAsset.id, "trash");
      }
    },
    onFocusTagInput: () => tagInputRef.current?.focus(),
    onTogglePinCompare: () => {
      if (activeAsset) {
        togglePinCompare(activeAsset.id);
      }
    },
    onToggleViewMode: toggleViewMode,
    onResetCompareZoom: () => {
      setCompareZoom(1);
      setComparePan({ x: 0, y: 0 });
    },
    onToggleHelp: () => setHelpOpen((o) => !o),
  });

  if (meQuery.isLoading) {
    return (
      <div className="empty-state" style={{ minHeight: "100vh" }}>
        <span>Connecting to immich-add-ons...</span>
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <LoginPage
        health={healthQuery.data}
        onLogin={async (email, password) => {
          await api.login({ email, password });
          await queryClient.invalidateQueries({ queryKey: ["me"] });
        }}
      />
    );
  }

  const compareAssets = items.filter((item) => pinnedIds.includes(item.id));

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-group">
          <div className="brand">
            <Layers size={18} color="#3b82f6" />
            <span>immich-add-ons</span>
          </div>
          <span className="badge-pill active">Triage &amp; XMP Sync</span>
          <span className="badge-pill" title="Scheduled for v0.2.0">
            Video Faces · v0.2
          </span>
        </div>

        <div className="topbar-group">
          <button
            type="button"
            className={`btn ${viewMode === "loupe" ? "active-toggle" : ""}`}
            onClick={() => setViewMode("loupe")}
          >
            <ImageIcon size={14} />
            Loupe
          </button>
          <button
            type="button"
            className={`btn ${viewMode === "compare" ? "active-toggle" : ""}`}
            onClick={toggleViewMode}
          >
            <Columns2 size={14} />
            Compare ({pinnedIds.length})
          </button>
          <button type="button" className="btn" onClick={() => setSyncDrawerOpen(true)}>
            <FileClock size={14} />
            Sync Log
          </button>
          <button
            type="button"
            className="btn"
            aria-label="Keyboard shortcuts"
            onClick={() => setHelpOpen(true)}
          >
            <HelpCircle size={14} />
          </button>
          <span style={{ fontSize: 12, color: "var(--text-secondary)" }}>
            {meQuery.data?.email}
          </span>
          <button
            type="button"
            className="btn"
            onClick={async () => {
              await api.logout();
              queryClient.clear();
              await queryClient.invalidateQueries({ queryKey: ["me"] });
            }}
          >
            <LogOut size={14} />
            Logout
          </button>
        </div>
      </header>

      <QueueBuilderBar
        query={queueQuery}
        sources={sourcesQuery.data}
        total={totalCount}
        currentIndex={activeIndex}
        visibleCount={items.length}
        loading={queueResultQuery.isFetching}
        onChange={setQueueQuery}
        onRefresh={() => void queueResultQuery.refetch()}
      />

      <main className="workspace">
        {queueResultQuery.isError ? (
          <div className="empty-state">
            <p style={{ color: "#fca5a5" }}>
              {queueResultQuery.error instanceof Error
                ? queueResultQuery.error.message
                : "Failed to load queue"}
            </p>
          </div>
        ) : items.length === 0 ? (
          <div className="empty-state">
            <p style={{ margin: 0 }}>
              {queueResultQuery.isLoading ? "Loading assets..." : "No assets match this queue."}
            </p>
          </div>
        ) : viewMode === "compare" ? (
          <CompareView
            assets={compareAssets}
            zoom={compareZoom}
            pan={comparePan}
            onZoomChange={setCompareZoom}
            onPanChange={setComparePan}
            onResetTransform={() => {
              setCompareZoom(1);
              setComparePan({ x: 0, y: 0 });
            }}
            onRateAsset={(id, rating) => void handleRateAsset(id, rating, false)}
            onRemoveAsset={(id) => setPinnedIds((prev) => prev.filter((p) => p !== id))}
          />
        ) : activeAsset ? (
          <LoupeView
            asset={activeAsset}
            nextAsset={items[activeIndex + 1]}
            prevAsset={items[activeIndex - 1]}
            allTags={sourcesQuery.data?.tags ?? []}
            autoAdvance={autoAdvance}
            isPinnedCompare={pinnedIds.includes(activeAsset.id)}
            lastXmpResult={lastXmpMap[activeAsset.id]}
            tagInputRef={tagInputRef}
            mutating={mutating}
            onToggleAutoAdvance={setAutoAdvance}
            onPrev={stepPrev}
            onNext={stepNext}
            onRate={(r) => void handleRateAsset(activeAsset.id, r, true)}
            onAddTag={(name) => void handleAddTag(activeAsset.id, name)}
            onRemoveTag={(tagId) => void handleRemoveTag(activeAsset.id, tagId)}
            onAction={(act) => void handleAction(activeAsset.id, act)}
            onTogglePinCompare={() => togglePinCompare(activeAsset.id)}
          />
        ) : null}
      </main>

      {items.length > 0 && (
        <Filmstrip
          items={items}
          activeIndex={activeIndex}
          pinnedIds={pinnedIds}
          onSelect={setActiveIndex}
          onTogglePin={togglePinCompare}
        />
      )}

      {toast && (
        <div className={`toast-banner ${toast.isError ? "error" : ""}`} role="status">
          {toast.text}
        </div>
      )}

      <SyncLogDrawer
        open={syncDrawerOpen}
        entries={syncLogQuery.data?.entries ?? []}
        onClose={() => setSyncDrawerOpen(false)}
        onRefresh={() => void syncLogQuery.refetch()}
      />

      <ShortcutHelpModal open={helpOpen} onClose={() => setHelpOpen(false)} />
    </div>
  );
}
