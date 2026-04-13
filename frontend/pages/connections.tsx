import React, { useState } from "react";
import Layout from "@/components/Layout";
import { withAuth } from "@/components/withAuth";
import ConnectionCard from "@/components/ConnectionCard";
import ConnectionForm from "@/components/ConnectionForm";
import { useConnections } from "@/hooks/useConnections";

function ConnectionsPage() {
  const { connections, loading, error, createConnection, deleteConnection, testConnection } =
    useConnections();
  const [showForm, setShowForm] = useState(false);

  const handleCreate = async (payload: any) => {
    await createConnection(payload);
    setShowForm(false);
  };

  return (
    <Layout title="Connections">
      <div className="max-w-4xl space-y-6">
        {/* Header row */}
        <div className="flex items-center justify-between">
          <p style={{ color: "var(--text-muted)", fontSize: "0.875rem" }}>
            {connections.length} connection{connections.length !== 1 ? "s" : ""} configured
          </p>
          <button
            className="btn btn-primary"
            onClick={() => setShowForm((v) => !v)}
          >
            {showForm ? "Cancel" : "+ New Connection"}
          </button>
        </div>

        {/* Create form */}
        {showForm && (
          <div className="card p-6">
            <h3
              className="font-display font-semibold text-base mb-5"
              style={{ color: "var(--text-primary)" }}
            >
              New Database Connection
            </h3>
            <ConnectionForm onSubmit={handleCreate} onCancel={() => setShowForm(false)} />
          </div>
        )}

        {/* Error */}
        {error && (
          <div
            className="rounded-lg px-4 py-3 text-sm"
            style={{
              background: "rgba(248,113,113,0.08)",
              border: "1px solid rgba(248,113,113,0.2)",
              color: "var(--danger)",
            }}
          >
            {error}
          </div>
        )}

        {/* Loading */}
        {loading && (
          <div className="flex items-center gap-3" style={{ color: "var(--text-muted)" }}>
            <span className="spinner" />
            <span className="text-sm">Loading connections…</span>
          </div>
        )}

        {/* Empty state */}
        {!loading && !error && connections.length === 0 && !showForm && (
          <div
            className="card p-12 text-center"
            style={{ color: "var(--text-muted)" }}
          >
            <div
              className="inline-flex items-center justify-center w-12 h-12 rounded-xl mb-4"
              style={{ background: "var(--surface-overlay)" }}
            >
              <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
                <ellipse cx="12" cy="6" rx="9" ry="3.5" stroke="currentColor" strokeWidth="1.5" />
                <path d="M3 6v6c0 1.93 4.03 3.5 9 3.5s9-1.57 9-3.5V6" stroke="currentColor" strokeWidth="1.5" />
                <path d="M3 12v6c0 1.93 4.03 3.5 9 3.5s9-1.57 9-3.5v-6" stroke="currentColor" strokeWidth="1.5" />
              </svg>
            </div>
            <p className="font-medium mb-1" style={{ color: "var(--text-secondary)" }}>
              No connections yet
            </p>
            <p className="text-sm">
              Click &ldquo;New Connection&rdquo; to configure your first database.
            </p>
          </div>
        )}

        {/* Grid */}
        {!loading && connections.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {connections.map((conn) => (
              <ConnectionCard
                key={conn.id}
                connection={conn}
                onDelete={deleteConnection}
                onTest={testConnection}
              />
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}

export default withAuth(ConnectionsPage);
