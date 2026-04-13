import React, { useEffect, useState } from "react";
import Layout from "@/components/Layout";
import { withAuth } from "@/components/withAuth";
import DataGrid from "@/components/DataGrid";
import { useDataGrid } from "@/hooks/useDataGrid";
import { dataService } from "@/services";
import type { RowData } from "@/types";
import toast from "react-hot-toast";

function DataPage() {
  const [connectionId, setConnectionId] = useState<number | undefined>();
  const [submitting, setSubmitting] = useState(false);
  const [format, setFormat] = useState<"json" | "csv">("json");
  const [submitResult, setSubmitResult] = useState<any>(null);

  const {
    rows,
    editedRows,
    hasChanges,
    changedCount,
    loadRows,
    updateCell,
    revertRow,
    revertAll,
    getAllRows,
    getChangedRows,
  } = useDataGrid();

  // Load rows from sessionStorage (set by extract page)
  useEffect(() => {
    try {
      const stored = sessionStorage.getItem("dcp_rows");
      const connId = sessionStorage.getItem("dcp_connection_id");
      if (stored) {
        const parsed: RowData[] = JSON.parse(stored);
        loadRows(parsed);
        sessionStorage.removeItem("dcp_rows");
      }
      if (connId) {
        setConnectionId(Number(connId));
        sessionStorage.removeItem("dcp_connection_id");
      }
    } catch {
      // ignore
    }
  }, [loadRows]);

  const editedIndices = new Set(editedRows.keys());

  const handleSubmitAll = async () => {
    const rowsToSubmit = getAllRows();
    if (!rowsToSubmit.length) { toast.error("No data to submit"); return; }
    setSubmitting(true);
    try {
      const result = await dataService.submit({
        connection_id: connectionId,
        rows: rowsToSubmit,
        format,
      });
      setSubmitResult(result);
      toast.success(`Saved ${result.records_saved} records`);
    } catch (err: any) {
      toast.error(err?.response?.data?.error?.message || "Submission failed");
    } finally {
      setSubmitting(false);
    }
  };

  const handleSubmitEdited = async () => {
    const changed = getChangedRows();
    if (!changed.length) { toast.error("No edited rows to submit"); return; }
    setSubmitting(true);
    try {
      const result = await dataService.submit({
        connection_id: connectionId,
        rows: changed,
        format,
      });
      setSubmitResult(result);
      toast.success(`Saved ${result.records_saved} edited records`);
    } catch (err: any) {
      toast.error(err?.response?.data?.error?.message || "Submission failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout title="Data Grid">
      <div className="space-y-5">
        {/* Toolbar */}
        <div className="flex flex-wrap items-center gap-3">
          {/* Change tracker */}
          {hasChanges && (
            <div
              className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-medium"
              style={{
                background: "var(--accent-muted)",
                color: "var(--accent)",
                border: "1px solid rgba(110,231,183,0.2)",
              }}
            >
              <span
                className="inline-block w-2 h-2 rounded-full"
                style={{ background: "var(--accent)" }}
              />
              {changedCount} row{changedCount !== 1 ? "s" : ""} edited
            </div>
          )}

          <div className="flex items-center gap-2 ml-auto">
            {/* Format selector */}
            <select
              className="input text-xs py-1.5"
              style={{ maxWidth: 100 }}
              value={format}
              onChange={(e) => setFormat(e.target.value as "json" | "csv")}
            >
              <option value="json">JSON</option>
              <option value="csv">CSV</option>
            </select>

            {hasChanges && (
              <>
                <button className="btn btn-ghost text-xs py-1.5 px-3" onClick={revertAll}>
                  Revert All
                </button>
                <button
                  className="btn btn-ghost text-xs py-1.5 px-3"
                  onClick={handleSubmitEdited}
                  disabled={submitting}
                >
                  Submit Edited ({changedCount})
                </button>
              </>
            )}

            <button
              className="btn btn-primary text-xs py-1.5 px-3"
              onClick={handleSubmitAll}
              disabled={submitting || !rows.length}
            >
              {submitting ? (
                <span className="spinner" style={{ width: 12, height: 12 }} />
              ) : (
                `Submit All (${rows.length})`
              )}
            </button>
          </div>
        </div>

        {/* Submit result banner */}
        {submitResult && (
          <div
            className="rounded-lg px-4 py-3 flex items-center justify-between text-sm"
            style={{
              background: "rgba(110,231,183,0.08)",
              border: "1px solid rgba(110,231,183,0.2)",
              color: "var(--accent)",
            }}
          >
            <span>
              ✓ {submitResult.records_saved} records saved · Export file #{submitResult.export_file_id}
            </span>
            <button
              onClick={() => setSubmitResult(null)}
              className="text-xs opacity-60 hover:opacity-100"
            >
              ✕
            </button>
          </div>
        )}

        {/* Inline editing tip */}
        {rows.length > 0 && (
          <p className="text-xs" style={{ color: "var(--text-muted)" }}>
            💡 Click any cell to edit inline. Press Enter to confirm, Escape to cancel.
          </p>
        )}

        {/* Grid */}
        <DataGrid
          rows={rows}
          editedRowIndices={editedIndices}
          onCellUpdate={updateCell}
          onRevertRow={revertRow}
        />
      </div>
    </Layout>
  );
}

export default withAuth(DataPage);
