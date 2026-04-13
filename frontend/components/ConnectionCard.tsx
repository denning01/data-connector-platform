import React, { useState } from "react";
import type { DatabaseConnection } from "@/types";

const DB_COLORS: Record<string, string> = {
  postgresql: "badge-blue",
  mysql:      "badge-yellow",
  mongodb:    "badge-green",
  clickhouse: "badge-gray",
};

interface Props {
  connection: DatabaseConnection;
  onDelete: (id: number) => void;
  onTest: (id: number) => Promise<{ success: boolean }>;
}

export default function ConnectionCard({ connection, onDelete, onTest }: Props) {
  const [testing, setTesting] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const handleTest = async () => {
    setTesting(true);
    try { await onTest(connection.id); } finally { setTesting(false); }
  };

  const handleDelete = async () => {
    if (!confirm(`Delete "${connection.name}"?`)) return;
    setDeleting(true);
    try { await onDelete(connection.id); } finally { setDeleting(false); }
  };

  return (
    <div className="card p-5 flex flex-col gap-3 hover:border-[#3a3a48] transition-colors">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="font-display font-semibold text-sm" style={{ color: "var(--text-primary)" }}>
            {connection.name}
          </p>
          <p className="font-mono text-xs mt-0.5" style={{ color: "var(--text-muted)" }}>
            {connection.host}:{connection.port}/{connection.database}
          </p>
        </div>
        <span className={`badge ${DB_COLORS[connection.db_type] || "badge-gray"}`}>
          {connection.db_type}
        </span>
      </div>

      <div className="flex items-center gap-2 text-xs" style={{ color: "var(--text-muted)" }}>
        <span>User: {connection.username}</span>
        <span>·</span>
        <span>{new Date(connection.created_at).toLocaleDateString()}</span>
      </div>

      <div className="flex gap-2 pt-1">
        <button
          className="btn btn-ghost text-xs py-1.5 px-3"
          onClick={handleTest}
          disabled={testing}
        >
          {testing ? <span className="spinner" style={{ width: 12, height: 12 }} /> : "Test"}
        </button>
        <button
          className="btn btn-danger text-xs py-1.5 px-3"
          onClick={handleDelete}
          disabled={deleting}
        >
          Delete
        </button>
      </div>
    </div>
  );
}
