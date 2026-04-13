import React, { useMemo, useState, useCallback } from "react";
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  getFilteredRowModel,
  flexRender,
  createColumnHelper,
  SortingState,
  ColumnFiltersState,
} from "@tanstack/react-table";
import type { RowData } from "@/types";
import clsx from "clsx";

interface Props {
  rows: RowData[];
  editedRowIndices: Set<number>;
  onCellUpdate: (rowIndex: number, columnId: string, value: unknown) => void;
  onRevertRow: (rowIndex: number) => void;
}

function EditableCell({
  value,
  rowIndex,
  columnId,
  isEdited,
  onUpdate,
}: {
  value: unknown;
  rowIndex: number;
  columnId: string;
  isEdited: boolean;
  onUpdate: (rowIndex: number, columnId: string, value: unknown) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(String(value ?? ""));

  const commit = useCallback(() => {
    setEditing(false);
    if (draft !== String(value ?? "")) {
      onUpdate(rowIndex, columnId, draft);
    }
  }, [draft, value, rowIndex, columnId, onUpdate]);

  if (editing) {
    return (
      <input
        autoFocus
        value={draft}
        className="input py-0.5 px-2 text-xs font-mono"
        style={{ minWidth: 80 }}
        onChange={(e) => setDraft(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => {
          if (e.key === "Enter") commit();
          if (e.key === "Escape") { setDraft(String(value ?? "")); setEditing(false); }
        }}
      />
    );
  }

  return (
    <span
      className={clsx("cursor-pointer block truncate max-w-xs", isEdited && "text-[var(--accent)]")}
      title={String(value ?? "")}
      onClick={() => { setDraft(String(value ?? "")); setEditing(true); }}
    >
      {String(value ?? "")}
    </span>
  );
}

export default function DataGrid({ rows, editedRowIndices, onCellUpdate, onRevertRow }: Props) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const [columnFilters, setColumnFilters] = useState<ColumnFiltersState>([]);
  const [globalFilter, setGlobalFilter] = useState("");

  const columns = useMemo(() => {
    if (!rows.length) return [];
    const helper = createColumnHelper<RowData>();
    const keys = Object.keys(rows[0]);
    return [
      ...keys.map((key) =>
        helper.accessor((row) => row[key], {
          id: key,
          header: key,
          cell: (info) => (
            <EditableCell
              value={info.getValue()}
              rowIndex={info.row.index}
              columnId={key}
              isEdited={editedRowIndices.has(info.row.index)}
              onUpdate={onCellUpdate}
            />
          ),
          size: 160,
        })
      ),
      helper.display({
        id: "_actions",
        header: "",
        cell: (info) =>
          editedRowIndices.has(info.row.index) ? (
            <button
              className="btn btn-ghost text-xs py-0.5 px-2"
              onClick={() => onRevertRow(info.row.index)}
            >
              Revert
            </button>
          ) : null,
        size: 80,
      }),
    ];
  }, [rows, editedRowIndices, onCellUpdate, onRevertRow]);

  const table = useReactTable({
    data: rows,
    columns,
    state: { sorting, columnFilters, globalFilter },
    onSortingChange: setSorting,
    onColumnFiltersChange: setColumnFilters,
    onGlobalFilterChange: setGlobalFilter,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
  });

  if (!rows.length) {
    return (
      <div
        className="flex items-center justify-center py-20 text-sm"
        style={{ color: "var(--text-muted)" }}
      >
        No data loaded. Run an extraction to populate the grid.
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      {/* Toolbar */}
      <div className="flex items-center gap-3">
        <input
          className="input text-xs py-1.5"
          style={{ maxWidth: 260 }}
          placeholder="Search all columns…"
          value={globalFilter}
          onChange={(e) => setGlobalFilter(e.target.value)}
        />
        <span className="text-xs" style={{ color: "var(--text-muted)" }}>
          {table.getFilteredRowModel().rows.length} rows
          {editedRowIndices.size > 0 && (
            <span style={{ color: "var(--accent)" }}> · {editedRowIndices.size} edited</span>
          )}
        </span>
      </div>

      {/* Table */}
      <div className="overflow-auto rounded-xl border" style={{ borderColor: "var(--surface-border)", maxHeight: "60vh" }}>
        <table className="data-table">
          <thead>
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id}>
                {hg.headers.map((header) => (
                  <th
                    key={header.id}
                    style={{ width: header.getSize(), cursor: header.column.getCanSort() ? "pointer" : "default" }}
                    onClick={header.column.getToggleSortingHandler()}
                  >
                    {flexRender(header.column.columnDef.header, header.getContext())}
                    {{ asc: " ↑", desc: " ↓" }[header.column.getIsSorted() as string] ?? ""}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr key={row.id} className={editedRowIndices.has(row.index) ? "edited-row" : ""}>
                {row.getVisibleCells().map((cell) => (
                  <td
                    key={cell.id}
                    className={editedRowIndices.has(row.index) ? "edited" : ""}
                  >
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
