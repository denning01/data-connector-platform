import React, { useState } from "react";
import { useRouter } from "next/router";
import Layout from "@/components/Layout";
import { withAuth } from "@/components/withAuth";
import { useConnections } from "@/hooks/useConnections";
import { extractionService } from "@/services";
import type { ExtractResult } from "@/types";
import toast from "react-hot-toast";

function ExtractPage() {
  const router = useRouter();
  const { connections, loading: connLoading } = useConnections();
  const [selectedId, setSelectedId] = useState<number | "">("");
  const [batchSize, setBatchSize] = useState(100);
  const [extracting, setExtracting] = useState(false);
  const [result, setResult] = useState<ExtractResult | null>(null);

  const handleExtract = async () => {
    if (!selectedId) { toast.error("Select a connection first"); return; }
    setExtracting(true);
    setResult(null);
    try {
      const data = await extractionService.extract(Number(selectedId), batchSize);
      setResult(data);
      if (data.status === "completed") {
        toast.success(`Extracted ${data.rows_extracted} rows`);
      } else {
        toast.error(`Extraction failed: ${data.error}`);
      }
    } catch (err: any) {
      toast.error(err?.response?.data?.error?.message || "Extraction failed");
    } finally {
      setExtracting(false);
    }
  };

  const handleGoToGrid = () => {
    if (!result?.rows.length) return;
    // Store in sessionStorage for the data grid page
    sessionStorage.setItem("dcp_rows", JSON.stringify(result.rows));
    sessionStorage.setItem("dcp_connection_id", String(selectedId));
    router.push("/data");
  };

  return (
    <Layout title="Extract Data">
      <div className="max-w-2xl space-y-6">
        <p style={{ color: "var(--text-muted)", fontSize: "0.875rem" }}>
          Select a configured connection and run a batch extraction.
        </p>

        {/* Config card */}
        <div className="card p-6 space-y-5">
          <div>
            <label className="label">Connection</label>
            {connLoading ? (
              <div className="flex items-center gap-2 text-sm" style={{ color: "var(--text-muted)" }}>
                <span className="spinner" style={{ width: 14, height: 14 }} /> Loading…
              </div>
            ) : (
              <select
                className="input"
                value={selectedId}
                onChange={(e) => setSelectedId(e.target.value === "" ? "" : Number(e.target.value))}
              >
                <option value="">— select connection —</option>
                {connections.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.db_type})
                  </option>
                ))}
              </select>
            )}
          </div>

          <div>
            <label className="label">Batch Size</label>
            <div className="flex items-center gap-3">
              <input
                className="input"
                type="number"
                min={1}
                max={10000}
                value={batchSize}
                onChange={(e) => setBatchSize(Math.max(1, parseInt(e.target.value) || 1))}
                style={{ maxWidth: 140 }}
              />
              <span className="text-xs" style={{ color: "var(--text-muted)" }}>
                rows per batch (max 10,000)
              </span>
            </div>
          </div>

          <button
            className="btn btn-primary"
            onClick={handleExtract}
            disabled={!selectedId || extracting}
          >
            {extracting ? (
              <>
                <span className="spinner" style={{ width: 14, height: 14 }} />
                Extracting…
              </>
            ) : (
              "Run Extraction"
            )}
          </button>
        </div>

        {/* Result */}
        {result && (
          <div
            className="card p-5 space-y-4"
            style={
              result.status === "completed"
                ? { borderColor: "rgba(110,231,183,0.3)" }
                : { borderColor: "rgba(248,113,113,0.3)" }
            }
          >
            <div className="flex items-center justify-between">
              <h3
                className="font-display font-semibold text-sm"
                style={{ color: "var(--text-primary)" }}
              >
                Job #{result.job_id} — {result.status}
              </h3>
              <span className={`badge ${result.status === "completed" ? "badge-green" : "badge-red"}`}>
                {result.status}
              </span>
            </div>

            {result.status === "completed" ? (
              <>
                <div className="grid grid-cols-2 gap-3">
                  <div className="card-overlay p-3">
                    <p className="text-xs mb-1" style={{ color: "var(--text-muted)" }}>Rows extracted</p>
                    <p className="font-mono font-semibold text-lg" style={{ color: "var(--accent)" }}>
                      {result.rows_extracted}
                    </p>
                  </div>
                  <div className="card-overlay p-3">
                    <p className="text-xs mb-1" style={{ color: "var(--text-muted)" }}>Columns</p>
                    <p className="font-mono font-semibold text-lg" style={{ color: "var(--text-primary)" }}>
                      {result.rows[0] ? Object.keys(result.rows[0]).length : 0}
                    </p>
                  </div>
                </div>
                <button className="btn btn-primary" onClick={handleGoToGrid}>
                  Open in Data Grid →
                </button>
              </>
            ) : (
              <p className="text-sm" style={{ color: "var(--danger)" }}>
                {result.error}
              </p>
            )}
          </div>
        )}
      </div>
    </Layout>
  );
}

export default withAuth(ExtractPage);
