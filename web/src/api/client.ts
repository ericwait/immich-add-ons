import type {
  AssetActionRequest,
  AssetItem,
  AssetXmpResponse,
  HealthResponse,
  LoginRequest,
  QueueQueryRequest,
  QueueQueryResponse,
  QueueSourcesResponse,
  SyncLogResponse,
  TagsUpdateRequest,
  TriageMutationResponse,
  UserProfile,
} from "./generated";

export type {
  AlbumSummary,
  AssetActionRequest,
  AssetItem,
  AssetXmpResponse,
  HealthResponse,
  QueueQueryRequest,
  QueueQueryResponse,
  QueueSourcesResponse,
  SyncLogEntry,
  TagItem,
  TriageMutationResponse,
  UserProfile,
  XmpSyncResult,
} from "./generated";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    ...init,
  });

  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    try {
      const data = (await res.json()) as { detail?: unknown };
      if (typeof data.detail === "string") {
        message = data.detail;
      }
    } catch {
      // ignore non-JSON error body
    }
    throw new ApiError(res.status, message);
  }

  if (res.status === 204) {
    return undefined as T;
  }
  return (await res.json()) as T;
}

export function mediaUrl(assetId: string, kind: "thumbnail" | "preview" | "original" | "video"): string {
  return `/api/assets/${encodeURIComponent(assetId)}/media/${kind}`;
}

export const api = {
  health: () => apiFetch<HealthResponse>("/api/health"),
  login: (body: LoginRequest) =>
    apiFetch<UserProfile>("/api/auth/login", { method: "POST", body: JSON.stringify(body) }),
  logout: () => apiFetch<void>("/api/auth/logout", { method: "POST" }),
  me: () => apiFetch<UserProfile>("/api/auth/me"),
  queueSources: () => apiFetch<QueueSourcesResponse>("/api/queues/sources"),
  queryQueue: (body: QueueQueryRequest) =>
    apiFetch<QueueQueryResponse>("/api/queues/query", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  setRating: (assetId: string, rating: number | null) =>
    apiFetch<TriageMutationResponse>(`/api/assets/${encodeURIComponent(assetId)}/rating`, {
      method: "PATCH",
      body: JSON.stringify({ rating }),
    }),
  updateTags: (assetId: string, body: TagsUpdateRequest) =>
    apiFetch<TriageMutationResponse>(`/api/assets/${encodeURIComponent(assetId)}/tags`, {
      method: "PUT",
      body: JSON.stringify(body),
    }),
  applyAction: (assetId: string, action: AssetActionRequest["action"]) =>
    apiFetch<TriageMutationResponse>(`/api/assets/${encodeURIComponent(assetId)}/action`, {
      method: "POST",
      body: JSON.stringify({ action }),
    }),
  inspectXmp: (assetId: string) =>
    apiFetch<AssetXmpResponse>(`/api/assets/${encodeURIComponent(assetId)}/xmp`),
  syncLog: (limit = 100) => apiFetch<SyncLogResponse>(`/api/sync/log?limit=${limit}`),
};

export function upsertAssetInList(items: AssetItem[], updated: AssetItem): AssetItem[] {
  return items.map((item) => (item.id === updated.id ? updated : item));
}
