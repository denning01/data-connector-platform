// ─── Auth ────────────────────────────────────────────────────────────────────

export interface User {
  id: number;
  username: string;
  email: string;
  role: "admin" | "user";
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface AuthState {
  user: User | null;
  tokens: AuthTokens | null;
  isAuthenticated: boolean;
}

// ─── Connections ─────────────────────────────────────────────────────────────

export type DbType = "postgresql" | "mysql" | "mongodb" | "clickhouse";

export interface DatabaseConnection {
  id: number;
  name: string;
  db_type: DbType;
  host: string;
  port: number;
  database: string;
  username: string;
  extra_config: Record<string, unknown>;
  owner: string;
  created_at: string;
  updated_at: string;
}

export interface CreateConnectionPayload {
  name: string;
  db_type: DbType;
  host: string;
  port: number;
  database: string;
  username: string;
  password: string;
  extra_config?: Record<string, unknown>;
}

// ─── Extraction ───────────────────────────────────────────────────────────────

export interface ExtractionJob {
  id: number;
  connection_name: string;
  db_type: string;
  status: "pending" | "running" | "completed" | "failed";
  batch_size: number;
  rows_extracted: number;
  error_message: string;
  started_at: string;
  completed_at: string | null;
}

export interface ExtractResult {
  job_id: number;
  rows: Record<string, unknown>[];
  rows_extracted: number;
  status: string;
  error: string | null;
}

// ─── Data Grid ───────────────────────────────────────────────────────────────

export type RowData = Record<string, unknown>;

export interface EditedRow {
  original: RowData;
  edited: RowData;
  rowIndex: number;
}

export interface GridState {
  rows: RowData[];
  editedRows: Map<number, EditedRow>;
  hasChanges: boolean;
}

// ─── Export Files ─────────────────────────────────────────────────────────────

export interface ExportFile {
  id: number;
  file_url: string;
  file_format: "json" | "csv";
  source_connection_name: string;
  source_db_type: string;
  row_count: number;
  created_at: string;
  shared_with_usernames: string[];
}

// ─── API Response envelope ────────────────────────────────────────────────────

export interface ApiResponse<T> {
  success: boolean;
  data: T;
}

export interface ApiError {
  success: false;
  error: {
    code: string;
    message: string;
    details: Record<string, unknown>;
  };
}

// ─── Submit ───────────────────────────────────────────────────────────────────

export interface SubmitPayload {
  connection_id?: number;
  rows: RowData[];
  format?: "json" | "csv";
}

export interface SubmitResult {
  records_saved: number;
  export_file_id: number;
  file_path: string;
}
