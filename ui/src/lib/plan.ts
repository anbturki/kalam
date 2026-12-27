import { request, requestEmpty } from "@/lib/api";

export const EPISODE_STATUSES = ["idea", "outlined", "scripted", "recorded", "published"] as const;
export type EpisodeStatus = (typeof EPISODE_STATUSES)[number];

export const LEVELS = ["basics", "architect"] as const;
export type Level = (typeof LEVELS)[number];

export const PLAYLIST_KINDS = ["topic", "umbrella", "shorts"] as const;
export type PlaylistKind = (typeof PLAYLIST_KINDS)[number];

export const SOURCE_STATUSES = ["used", "repeat", "dropped"] as const;
export type SourceStatus = (typeof SOURCE_STATUSES)[number];

export const STATUS_LABEL: Record<EpisodeStatus, string> = {
  idea: "Idea",
  outlined: "Outlined",
  scripted: "Scripted",
  recorded: "Recorded",
  published: "Published",
};

export type Rule = { rule: string; why: string };

export type Series = { id: string; title: string; summary: string; pace: string; rules: Rule[] };

export type SeriesSummary = Series & { playlists: number; episodes: number; progress: Record<EpisodeStatus, number> };

export type Playlist = {
  id: string;
  series_id: string;
  name: string;
  kind: PlaylistKind;
  position: number;
  summary: string;
  url: string;
};

export type Episode = {
  id: string;
  playlist_id: string;
  title: string;
  position: number;
  level: Level;
  problem: string;
  short: string;
  status: EpisodeStatus;
  url: string;
  notes: string;
};

export type Source = {
  id: string;
  series_id: string;
  playlist_id: string | null;
  course: string;
  length: string;
  lessons: string;
  status: SourceStatus;
  note: string;
  url: string;
};

export type Resource = {
  id: string;
  episode_id: string;
  title: string;
  kind: string;
  url: string;
  note: string;
  data: Record<string, unknown>;
  position: number;
};

export type NewResource = Pick<Resource, "title" | "kind" | "url" | "note" | "data">;

export const RESOURCE_KINDS = ["link", "doc", "course", "transcript", "note"] as const;

export type PlaylistTree = { playlist: Playlist; episodes: Episode[]; sources: Source[] };

export type SeriesTree = {
  series: Series;
  playlists: PlaylistTree[];
  loose_sources: Source[];
  resources: Resource[];
  progress: Record<EpisodeStatus, number>;
};

export type ImportResult = { series_id: string; title: string; playlists: number; episodes: number; sources: number; rules: number };

const JSON_HEADERS = { "content-type": "application/json" };

function body(method: string, value: unknown): RequestInit {
  return { method, headers: JSON_HEADERS, body: JSON.stringify(value) };
}

export const planApi = {
  series: () => request<SeriesSummary[]>("/plan/series"),
  tree: (id: string) => request<SeriesTree>(`/plan/series/${id}`),
  createSeries: (title: string) => request<Series>("/plan/series", body("POST", { title })),
  updateSeries: (id: string, changes: Partial<Omit<Series, "id">>) => request<Series>(`/plan/series/${id}`, body("PATCH", changes)),
  deleteSeries: (id: string) => requestEmpty(`/plan/series/${id}`, { method: "DELETE" }),
  importDocument: (markdown: string, replace: boolean) => request<ImportResult>("/plan/import", body("POST", { markdown, replace })),
  addPlaylist: (seriesId: string, name: string) => request<Playlist>(`/plan/series/${seriesId}/playlists`, body("POST", { name })),
  updatePlaylist: (id: string, changes: Partial<Pick<Playlist, "name" | "kind" | "summary" | "url">>) =>
    request<Playlist>(`/plan/playlists/${id}`, body("PATCH", changes)),
  deletePlaylist: (id: string) => requestEmpty(`/plan/playlists/${id}`, { method: "DELETE" }),
  orderPlaylists: (seriesId: string, ids: string[]) => request<SeriesTree>(`/plan/series/${seriesId}/playlist-order`, body("PUT", { ids })),
  addEpisode: (playlistId: string, title: string) => request<Episode>(`/plan/playlists/${playlistId}/episodes`, body("POST", { title })),
  updateEpisode: (id: string, changes: Partial<Pick<Episode, "title" | "level" | "problem" | "short" | "status" | "url" | "notes">>) =>
    request<Episode>(`/plan/episodes/${id}`, body("PATCH", changes)),
  deleteEpisode: (id: string) => requestEmpty(`/plan/episodes/${id}`, { method: "DELETE" }),
  addResource: (episodeId: string, resource: NewResource) => request<Resource>(`/plan/episodes/${episodeId}/resources`, body("POST", resource)),
  deleteResource: (id: string) => requestEmpty(`/plan/resources/${id}`, { method: "DELETE" }),
  orderEpisodes: (playlistId: string, ids: string[]) => request<Episode[]>(`/plan/playlists/${playlistId}/episode-order`, body("PUT", { ids })),
};
