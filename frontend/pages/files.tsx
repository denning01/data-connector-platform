import React, { useEffect, useState } from "react";
import Layout from "@/components/Layout";
import { withAuth } from "@/components/withAuth";
import { fileService } from "@/services";
import type { ExportFile } from "@/types";
import toast from "react-hot-toast";

const DB_BADGE: Record<string, string> = {
  postgresql: "badge-blue",
  mysql:      "badge-yellow",
  mongodb:    "badge-green",
  clickhouse: "badge-gray",
};

function FileRow({ file, onDelete, onShare }: {
  file: ExportFile;
  onDelete: (id: number) => void;
  onShare: (id: number) => void;
}) {
  const [deleting, setDeleting] = useState(false);

  const handleDelete = async () => {
    if (!confirm("Delete this export file?")) return;
    setDeleting(true);
    try { await onDelete(file.id); } finally { setDeleting(false); }
  };

  return (
    <tr>
      <td className="font-mono">#{file.id}</td>
      <td>{file.source_connection_name || "—"}</td>
      <td>
        <span className={`badge ${DB_BADGE[file.source_db_type] || "badge-gray"}`}>
          {file.source_db_type || "—"}
        </span>
      </td>
      <td className="font-mono">{file.row_count}</td>
      <td>
        <span className="badge badge-gray">{file.file_format.toUpperCase()}</span>
      </td>
      <td className="text-xs">{new Date(file.created_at).toLocaleString()}</td>
      <td>
        {file.shared_with_usernames?.length > 0 ? (
          <span className="text-xs" style={{ color: "var(--text-muted)" }}>
            {file.shared_with_usernames.join(", ")}
          </span>
        ) : (
          <span className="text-xs" style={{ color: "var(--text-muted)" }}>—</span>
        )}
      </td>
      <td>
        <div className="flex gap-2">
          {file.file_url && (
            <a
              href={file.file_url}
              target="_blank"
              rel="noreferrer"
              className="btn btn-ghost text-xs py-1 px-2"
            >
              Download
            </a>
          )}
          <button
            className="btn btn-ghost text-xs py-1 px-2"
            onClick={() => onShare(file.id)}
          >
            Share
          </button>
          <button
            className="btn btn-danger text-xs py-1 px-2"
            onClick={handleDelete}
            disabled={deleting}
          >
            Delete
          </button>
        </div>
      </td>
    </tr>
  );
}

function ShareModal({ fileId, onClose }: { fileId: number; onClose: () => void }) {
  const [usernames, setUsernames] = useState("");
  const [loading, setLoading] = useState(false);

  const handleShare = async () => {
    const names = usernames.split(",").map((s) => s.trim()).filter(Boolean);
    if (!names.length) { toast.error("Enter at least one username"); return; }
    setLoading(true);
    try {
      await fileService.share(fileId, names);
      toast.success("File shared successfully");
      onClose();
    } catch (err: any) {
      toast.error(err?.response?.data?.error?.message || "Share failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="fixed inset-0 flex items-center justify-center z-50 px-4"
      style={{ background: "rgba(0,0,0,0.7)" }}
      onClick={(e) => e.target === e.currentTarget && onClose()}
    >
      <div className="card p-6 w-full max-w-sm space-y-4">
        <h3 className="font-display font-semibold" style={{ color: "var(--text-primary)" }}>
          Share File #{fileId}
        </h3>
        <div>
          <label className="label">Usernames (comma-separated)</label>
          <input
            className="input"
            value={usernames}
            onChange={(e) => setUsernames(e.target.value)}
            placeholder="alice, bob, carol"
            autoFocus
          />
        </div>
        <div className="flex gap-3">
          <button className="btn btn-primary" onClick={handleShare} disabled={loading}>
            {loading ? <span className="spinner" style={{ width: 14, height: 14 }} /> : "Share"}
          </button>
          <button className="btn btn-ghost" onClick={onClose}>Cancel</button>
        </div>
      </div>
    </div>
  );
}

function FilesPage() {
  const [files, setFiles] = useState<ExportFile[]>([]);
  const [loading, setLoading] = useState(true);
  const [shareFileId, setShareFileId] = useState<number | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const data = await fileService.list();
      setFiles(data);
    } catch {
      toast.error("Failed to load files");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const handleDelete = async (id: number) => {
    await fileService.delete(id);
    setFiles((f) => f.filter((x) => x.id !== id));
    toast.success("File deleted");
  };

  return (
    <Layout title="Export Files">
      <div className="space-y-5">
        <p style={{ color: "var(--text-muted)", fontSize: "0.875rem" }}>
          Files generated when you submit data. Admins see all files; users see their own and shared files.
        </p>

        {loading ? (
          <div className="flex items-center gap-3" style={{ color: "var(--text-muted)" }}>
            <span className="spinner" />
            <span className="text-sm">Loading files…</span>
          </div>
        ) : files.length === 0 ? (
          <div className="card p-12 text-center" style={{ color: "var(--text-muted)" }}>
            <p className="font-medium mb-1" style={{ color: "var(--text-secondary)" }}>
              No export files yet
            </p>
            <p className="text-sm">Submit data from the Data Grid to create export files.</p>
          </div>
        ) : (
          <div className="card overflow-auto">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Connection</th>
                  <th>DB Type</th>
                  <th>Rows</th>
                  <th>Format</th>
                  <th>Created</th>
                  <th>Shared With</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {files.map((f) => (
                  <FileRow
                    key={f.id}
                    file={f}
                    onDelete={handleDelete}
                    onShare={(id) => setShareFileId(id)}
                  />
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {shareFileId !== null && (
        <ShareModal
          fileId={shareFileId}
          onClose={() => { setShareFileId(null); load(); }}
        />
      )}
    </Layout>
  );
}

export default withAuth(FilesPage);
