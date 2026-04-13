import apiClient from "./apiClient";
import type {
  DatabaseConnection,
  CreateConnectionPayload,
  ExtractResult,
  ExportFile,
  SubmitPayload,
  SubmitResult,
  ExtractionJob,
} from "@/types";

// ── Connections ───────────────────────────────────────────────────────────────

export const connectionService = {
  async list(): Promise<DatabaseConnection[]> {
    const { data } = await apiClient.get<{ data: DatabaseConnection[] }>("/api/connections/");
    return data.data;
  },

  async create(payload: CreateConnectionPayload): Promise<DatabaseConnection> {
    const { data } = await apiClient.post<{ data: DatabaseConnection }>("/api/connections/", payload);
    return data.data;
  },

  async update(id: number, payload: Partial<CreateConnectionPayload>): Promise<DatabaseConnection> {
    const { data } = await apiClient.put<{ data: DatabaseConnection }>(`/api/connections/${id}/`, payload);
    return data.data;
  },

  async delete(id: number): Promise<void> {
    await apiClient.delete(`/api/connections/${id}/`);
  },

  async test(id: number): Promise<{ success: boolean; error?: string }> {
    const { data } = await apiClient.post<{ success: boolean; data: { error?: string } }>(
      `/api/connections/${id}/test/`
    );
    return { success: data.success, error: data.data?.error };
  },
};

// ── Extraction ────────────────────────────────────────────────────────────────

export const extractionService = {
  async extract(connectionId: number, batchSize = 100): Promise<ExtractResult> {
    const { data } = await apiClient.post<{ data: ExtractResult }>("/api/extract/", {
      connection_id: connectionId,
      batch_size: batchSize,
    });
    return data.data;
  },

  async listJobs(): Promise<ExtractionJob[]> {
    const { data } = await apiClient.get<{ data: ExtractionJob[] }>("/api/jobs/");
    return data.data;
  },
};

// ── Data submission ───────────────────────────────────────────────────────────

export const dataService = {
  async submit(payload: SubmitPayload): Promise<SubmitResult> {
    const { data } = await apiClient.post<{ data: SubmitResult }>("/api/submit-data/", payload);
    return data.data;
  },
};

// ── Export files ──────────────────────────────────────────────────────────────

export const fileService = {
  async list(): Promise<ExportFile[]> {
    const { data } = await apiClient.get<{ data: ExportFile[] }>("/api/files/");
    return data.data;
  },

  async get(id: number): Promise<ExportFile> {
    const { data } = await apiClient.get<{ data: ExportFile }>(`/api/files/${id}/`);
    return data.data;
  },

  async share(id: number, usernames: string[]): Promise<void> {
    await apiClient.post(`/api/files/${id}/share/`, { usernames });
  },

  async delete(id: number): Promise<void> {
    await apiClient.delete(`/api/files/${id}/`);
  },
};
