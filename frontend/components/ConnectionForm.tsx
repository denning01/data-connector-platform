import React, { useState } from "react";
import type { CreateConnectionPayload, DbType } from "@/types";

interface Props {
  onSubmit: (payload: CreateConnectionPayload) => Promise<void>;
  onCancel: () => void;
}

const DB_TYPES: { value: DbType; label: string }[] = [
  { value: "postgresql", label: "PostgreSQL" },
  { value: "mysql",      label: "MySQL" },
  { value: "mongodb",    label: "MongoDB" },
  { value: "clickhouse", label: "ClickHouse" },
];

const DEFAULT_PORTS: Record<DbType, number> = {
  postgresql: 5432,
  mysql:      3306,
  mongodb:    27017,
  clickhouse: 8123,
};

export default function ConnectionForm({ onSubmit, onCancel }: Props) {
  const [form, setForm] = useState<CreateConnectionPayload>({
    name: "",
    db_type: "postgresql",
    host: "",
    port: 5432,
    database: "",
    username: "",
    password: "",
  });
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const set = (k: keyof CreateConnectionPayload, v: unknown) => {
    setForm((f) => ({ ...f, [k]: v }));
    setErrors((e) => { const n = { ...e }; delete n[k]; return n; });
  };

  const validate = () => {
    const errs: Record<string, string> = {};
    if (!form.name.trim())     errs.name     = "Name is required";
    if (!form.host.trim())     errs.host     = "Host is required";
    if (!form.database.trim()) errs.database = "Database is required";
    if (!form.username.trim()) errs.username = "Username is required";
    if (!form.password.trim()) errs.password = "Password is required";
    return errs;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const errs = validate();
    if (Object.keys(errs).length) { setErrors(errs); return; }
    setLoading(true);
    try { await onSubmit(form); } finally { setLoading(false); }
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        {/* Name */}
        <div className="col-span-2">
          <label className="label">Connection Name</label>
          <input className="input" value={form.name} onChange={(e) => set("name", e.target.value)} placeholder="my-postgres-prod" />
          {errors.name && <p className="text-xs mt-1" style={{ color: "var(--danger)" }}>{errors.name}</p>}
        </div>

        {/* DB Type */}
        <div>
          <label className="label">Database Type</label>
          <select
            className="input"
            value={form.db_type}
            onChange={(e) => {
              const t = e.target.value as DbType;
              set("db_type", t);
              set("port", DEFAULT_PORTS[t]);
            }}
          >
            {DB_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
          </select>
        </div>

        {/* Port */}
        <div>
          <label className="label">Port</label>
          <input className="input" type="number" value={form.port} onChange={(e) => set("port", parseInt(e.target.value))} />
        </div>

        {/* Host */}
        <div className="col-span-2">
          <label className="label">Host</label>
          <input className="input" value={form.host} onChange={(e) => set("host", e.target.value)} placeholder="db.example.com" />
          {errors.host && <p className="text-xs mt-1" style={{ color: "var(--danger)" }}>{errors.host}</p>}
        </div>

        {/* Database */}
        <div>
          <label className="label">Database</label>
          <input className="input" value={form.database} onChange={(e) => set("database", e.target.value)} placeholder="mydb" />
          {errors.database && <p className="text-xs mt-1" style={{ color: "var(--danger)" }}>{errors.database}</p>}
        </div>

        {/* Username */}
        <div>
          <label className="label">Username</label>
          <input className="input" value={form.username} onChange={(e) => set("username", e.target.value)} placeholder="admin" />
          {errors.username && <p className="text-xs mt-1" style={{ color: "var(--danger)" }}>{errors.username}</p>}
        </div>

        {/* Password */}
        <div className="col-span-2">
          <label className="label">Password</label>
          <input className="input" type="password" value={form.password} onChange={(e) => set("password", e.target.value)} />
          {errors.password && <p className="text-xs mt-1" style={{ color: "var(--danger)" }}>{errors.password}</p>}
        </div>
      </div>

      <div className="flex gap-3 pt-2">
        <button type="submit" className="btn btn-primary" disabled={loading}>
          {loading ? <span className="spinner" style={{ width: 14, height: 14 }} /> : "Save Connection"}
        </button>
        <button type="button" className="btn btn-ghost" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}
