import React, { useEffect, useState } from "react";
import Layout from "@/components/Layout";
import { withAuth } from "@/components/withAuth";
import { connectionService, extractionService, fileService } from "@/services";
import { useAuthStore } from "@/hooks/useAuthStore";

function StatCard({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div className="card p-5">
      <p className="text-xs font-medium uppercase tracking-widest mb-2" style={{ color: "var(--text-muted)" }}>
        {label}
      </p>
      <p className="font-display font-bold text-3xl mb-1" style={{ color: "var(--text-primary)" }}>
        {value}
      </p>
      {sub && <p className="text-xs" style={{ color: "var(--text-muted)" }}>{sub}</p>}
    </div>
  );
}

function DashboardPage() {
  const user = useAuthStore((s) => s.user);
  const [stats, setStats] = useState({ connections: 0, jobs: 0, files: 0, records: 0 });
  const [recentJobs, setRecentJobs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [conns, jobs, files] = await Promise.all([
          connectionService.list(),
          extractionService.listJobs(),
          fileService.list(),
        ]);
        setStats({
          connections: conns.length,
          jobs: jobs.length,
          files: files.length,
          records: files.reduce((acc, f) => acc + f.row_count, 0),
        });
        setRecentJobs(jobs.slice(0, 5));
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const STATUS_BADGE: Record<string, string> = {
    completed: "badge-green",
    failed:    "badge-red",
    running:   "badge-blue",
    pending:   "badge-gray",
  };

  return (
    <Layout title="Overview">
      <div className="max-w-5xl space-y-8">
        {/* Greeting */}
        <div>
          <h2
            className="font-display font-semibold text-2xl mb-1"
            style={{ color: "var(--text-primary)" }}
          >
            Welcome back, {user?.username} 👋
          </h2>
          <p style={{ color: "var(--text-muted)", fontSize: "0.875rem" }}>
            Here&apos;s your platform at a glance.
          </p>
        </div>

        {/* Stats */}
        {loading ? (
          <div className="flex items-center gap-3" style={{ color: "var(--text-muted)" }}>
            <span className="spinner" />
            <span className="text-sm">Loading stats…</span>
          </div>
        ) : (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard label="Connections" value={stats.connections} sub="configured sources" />
            <StatCard label="Extractions" value={stats.jobs} sub="total jobs run" />
            <StatCard label="Export Files" value={stats.files} sub="saved outputs" />
            <StatCard label="Records" value={stats.records.toLocaleString()} sub="rows submitted" />
          </div>
        )}

        {/* Recent jobs */}
        <div>
          <h3 className="font-display font-semibold text-base mb-4" style={{ color: "var(--text-primary)" }}>
            Recent Extraction Jobs
          </h3>
          {recentJobs.length === 0 ? (
            <div
              className="card p-8 text-center text-sm"
              style={{ color: "var(--text-muted)" }}
            >
              No extraction jobs yet. Head to{" "}
              <span style={{ color: "var(--accent)" }}>Extract</span> to get started.
            </div>
          ) : (
            <div className="card overflow-hidden">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Job ID</th>
                    <th>Connection</th>
                    <th>DB Type</th>
                    <th>Rows</th>
                    <th>Status</th>
                    <th>Started</th>
                  </tr>
                </thead>
                <tbody>
                  {recentJobs.map((job) => (
                    <tr key={job.id}>
                      <td className="font-mono">#{job.id}</td>
                      <td>{job.connection_name}</td>
                      <td>
                        <span className="badge badge-blue">{job.db_type}</span>
                      </td>
                      <td className="font-mono">{job.rows_extracted}</td>
                      <td>
                        <span className={`badge ${STATUS_BADGE[job.status] || "badge-gray"}`}>
                          {job.status}
                        </span>
                      </td>
                      <td className="text-xs">
                        {new Date(job.started_at).toLocaleString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}

export default withAuth(DashboardPage);
