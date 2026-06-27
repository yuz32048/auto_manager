const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

export const ACTIVE_EDITING_NOTE_KEY = "activeEditingNoteId";

export async function apiRequest<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...init?.headers
    },
    ...init
  });

  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `请求失败：${response.status}`);
  }

  return response.json() as Promise<T>;
}

export type HealthResponse = {
  status: string;
};

export function getHealth() {
  return apiRequest<HealthResponse>("/api/health");
}

export type Tag = {
  id: number;
  name: string;
  color: string;
  created_at: string;
  note_count: number;
};

export type Note = {
  id: number;
  title: string;
  content: string;
  summary: string | null;
  is_favorite: boolean;
  created_at: string;
  updated_at: string;
  last_viewed_at: string | null;
  analysis_status: string;
  analysis_result: string | null;
  tags: Tag[];
};

export type NotePayload = {
  title: string;
  content: string;
  summary?: string | null;
  is_favorite?: boolean;
  tag_ids?: number[];
};

export type PaginatedNotes = {
  items: Note[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
};

export function listNotes(params?: { tagId?: number; favorite?: boolean }) {
  const search = new URLSearchParams();
  if (params?.tagId) search.set("tag_id", String(params.tagId));
  if (params?.favorite !== undefined) search.set("favorite", String(params.favorite));
  const query = search.toString();
  return apiRequest<Note[]>(`/api/notes${query ? `?${query}` : ""}`);
}

export function searchNotes(query: string) {
  return apiRequest<Note[]>(`/api/notes/search?q=${encodeURIComponent(query)}`);
}

export function getNote(id: number) {
  return apiRequest<Note>(`/api/notes/${id}`);
}

export function createNote(payload: NotePayload) {
  return apiRequest<Note>("/api/notes", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function updateNote(id: number, payload: NotePayload) {
  return apiRequest<Note>(`/api/notes/${id}`, {
    method: "PUT",
    body: JSON.stringify(payload)
  });
}

export function deleteNote(id: number) {
  return fetch(`${API_BASE_URL}/api/notes/${id}`, { method: "DELETE" }).then((response) => {
    if (!response.ok) throw new Error(`请求失败：${response.status}`);
  });
}

export function toggleFavorite(id: number) {
  return apiRequest<Note>(`/api/notes/${id}/favorite`, { method: "POST" });
}

export function listTags() {
  return apiRequest<Tag[]>("/api/tags");
}

export function createTag(payload: { name: string; color: string }) {
  return apiRequest<Tag>("/api/tags", {
    method: "POST",
    body: JSON.stringify(payload)
  });
}

export function deleteTag(id: number) {
  return fetch(`${API_BASE_URL}/api/tags/${id}`, { method: "DELETE" }).then((response) => {
    if (!response.ok) throw new Error(`请求失败：${response.status}`);
  });
}

export function listTagNotes(tagId: number, page: number, pageSize: number) {
  return apiRequest<PaginatedNotes>(`/api/tags/${tagId}/notes?page=${page}&pageSize=${pageSize}`);
}

export type UploadedFile = {
  id: number;
  note_id: number | null;
  original_name: string;
  stored_name: string;
  file_path: string;
  file_type: string;
  file_size: number;
  parsed_text: string | null;
  analysis_status: string;
  analysis_result: string | null;
  is_favorite: boolean;
  created_at: string;
};

export type FavoriteItem =
  | {
      type: "note";
      id: number;
      title: string;
      description: string;
      time: string;
      tags: Pick<Tag, "id" | "name" | "color">[];
    }
  | {
      type: "file";
      id: number;
      title: string;
      description: string;
      time: string;
      file_type: string;
      file_size: number;
    };

export type SummaryTargetType = "all" | "note" | "file";

export type SummaryTargetItem = {
  type: "note" | "file";
  id: number;
  title: string;
  description: string;
  time: string;
  analysis_status: string;
};

export type SummaryTargetsResponse = {
  items: SummaryTargetItem[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
};

export type ExportTargetItem = {
  type: "note" | "file";
  id: number;
  title: string;
  description: string;
  time: string;
  export_formats?: ExportFormat[];
};

export type ExportFormat = "md" | "pdf" | "txt" | "docx" | "xlsx" | "csv" | "pptx" | "png" | "jpg";

export type ExportTargetsResponse = {
  items: ExportTargetItem[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
};

export type FilePreviewContent =
  | { kind: "pdf" | "image"; preview_url: string }
  | { kind: "onlyoffice"; config_url: string; fallback_preview_url?: string; message?: string }
  | { kind: "text" | "markdown"; text_content: string }
  | { kind: "html"; html_content: string }
  | { kind: "table"; sheets: Array<{ name: string; rows: string[][] }>; truncated?: boolean }
  | { kind: "unsupported"; message: string };

export type NoteSearchResult = {
  type: "note";
  id: number;
  title: string;
  snippet: string;
  tags: Pick<Tag, "id" | "name" | "color">[];
};

export type FileSearchResult = {
  type: "file";
  id: number;
  title: string;
  snippet: string;
  file_type: string;
  file_size: number;
  created_at: string;
};

export type CombinedSearchResponse = {
  query: string;
  notes: NoteSearchResult[];
  files: FileSearchResult[];
};

export type Paper = {
  id: number;
  file_id: number;
  title: string | null;
  authors: string | null;
  abstract: string | null;
  parsed_text: string | null;
  analysis_markdown: string | null;
  created_at: string;
  updated_at: string;
};

export type Activity = {
  id: number;
  note_id: number | null;
  action: string;
  created_at: string;
};

export function listFiles(params?: { favorite?: boolean }) {
  const search = new URLSearchParams();
  if (params?.favorite !== undefined) search.set("favorite", String(params.favorite));
  const query = search.toString();
  return apiRequest<UploadedFile[]>(`/api/files${query ? `?${query}` : ""}`);
}

export function getFile(id: number) {
  return apiRequest<UploadedFile>(`/api/files/${id}`);
}

export function deleteFile(id: number) {
  return fetch(`${API_BASE_URL}/api/files/${id}`, { method: "DELETE" }).then((response) => {
    if (!response.ok) throw new Error(`请求失败：${response.status}`);
  });
}

export function toggleFileFavorite(id: number) {
  return apiRequest<UploadedFile>(`/api/files/${id}/favorite`, { method: "POST" });
}

export function filePreviewUrl(id: number) {
  return `${API_BASE_URL}/api/files/${id}/preview`;
}

export function fileDownloadUrl(id: number) {
  return `${API_BASE_URL}/api/files/${id}/download`;
}

export function getFilePreviewContent(id: number) {
  return apiRequest<FilePreviewContent>(`/api/files/${id}/preview-content`);
}

export type OnlyOfficeConfigResponse = {
  server_url: string;
  api_url: string;
  config: Record<string, unknown>;
};

export function getOnlyOfficeConfig(id: number) {
  return apiRequest<OnlyOfficeConfigResponse>(`/api/files/${id}/onlyoffice-config`);
}

export function uploadFile(file: File, noteId?: number) {
  const form = new FormData();
  form.append("upload", file);
  if (noteId) form.append("note_id", String(noteId));
  return fetch(`${API_BASE_URL}/api/files/upload`, {
    method: "POST",
    body: form
  }).then((response) => {
    if (!response.ok) throw new Error(`请求失败：${response.status}`);
    return response.json() as Promise<UploadedFile>;
  });
}

export function searchAll(query: string) {
  return apiRequest<CombinedSearchResponse>(`/api/search?q=${encodeURIComponent(query)}`);
}

export function recentActivities() {
  return apiRequest<Activity[]>("/api/activities/recent");
}

export function listFavorites(params?: { q?: string; type?: SummaryTargetType }) {
  const search = new URLSearchParams();
  if (params?.q) search.set("q", params.q);
  search.set("type", params?.type ?? "all");
  return apiRequest<{ items: FavoriteItem[]; total: number }>(`/api/favorites?${search.toString()}`);
}

export function listPapers() {
  return apiRequest<Paper[]>("/api/papers");
}

export function analyzePaper(fileId: number) {
  return apiRequest<Paper>(`/api/papers/analyze/${fileId}`, { method: "POST" });
}

export function comparePapers(paperIds: number[]) {
  return apiRequest<{ id: number; title: string; result_markdown: string | null }>("/api/papers/compare", {
    method: "POST",
    body: JSON.stringify({ title: "论文对比分析", paper_ids: paperIds })
  });
}

export function aiText(path: "summarize" | "generate-title" | "generate-tags" | "polish", content: string) {
  return apiRequest<{ result: string }>(`/api/ai/${path}`, {
    method: "POST",
    body: JSON.stringify({ content })
  });
}

export function listSummaryTargets(params: { q?: string; type?: SummaryTargetType; page?: number; pageSize?: number }) {
  const search = new URLSearchParams();
  if (params.q) search.set("q", params.q);
  search.set("type", params.type ?? "all");
  search.set("page", String(params.page ?? 1));
  search.set("pageSize", String(params.pageSize ?? 10));
  return apiRequest<SummaryTargetsResponse>(`/api/summary/targets?${search.toString()}`);
}

export function generateContentSummary(targets: Array<{ type: "note" | "file"; id: number }>) {
  return apiRequest<{ result: string }>("/api/summary/generate", {
    method: "POST",
    body: JSON.stringify({ targets })
  });
}

export function exportSummaryResult(payload: { result: string; title?: string; save_to_library: boolean }) {
  return fetch(`${API_BASE_URL}/api/summary/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  }).then(async (response) => {
    if (!response.ok) throw new Error(await response.text());
    if (payload.save_to_library) return response.json() as Promise<{ saved: true; file_id: number; filename: string }>;
    return response.blob() as Promise<Blob>;
  });
}

export function listExportTargets(params: { q?: string; type?: SummaryTargetType; page?: number; pageSize?: number }) {
  const search = new URLSearchParams();
  if (params.q) search.set("q", params.q);
  search.set("type", params.type ?? "all");
  search.set("page", String(params.page ?? 1));
  search.set("pageSize", String(params.pageSize ?? 10));
  return apiRequest<ExportTargetsResponse>(`/api/export/targets?${search.toString()}`);
}

export function getExportOptions(targets: Array<{ type: "note" | "file"; id: number }>) {
  const value = targets.map((item) => `${item.type}:${item.id}`).join(",");
  return apiRequest<{ formats: ExportFormat[]; unsupported: string[]; recommendMode: "format" | "zip" }>(
    `/api/export/options?targets=${encodeURIComponent(value)}`
  );
}

export function exportSelected(payload: {
  targets: Array<{ type: "note" | "file"; id: number }>;
  mode: "format" | "zip";
  format: ExportFormat;
  output_name?: string;
}) {
  return fetch(`${API_BASE_URL}/api/export`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  }).then(async (response) => {
    if (!response.ok) {
      throw new Error(await response.text());
    }
    return response.blob();
  });
}
