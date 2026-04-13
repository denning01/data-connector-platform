import { useState, useCallback } from "react";
import type { RowData, EditedRow } from "@/types";

export function useDataGrid(initialRows: RowData[] = []) {
  const [rows, setRows] = useState<RowData[]>(initialRows);
  const [editedRows, setEditedRows] = useState<Map<number, EditedRow>>(new Map());

  const loadRows = useCallback((newRows: RowData[]) => {
    setRows(newRows);
    setEditedRows(new Map());
  }, []);

  const updateCell = useCallback(
    (rowIndex: number, columnId: string, value: unknown) => {
      setRows((prev) => {
        const updated = [...prev];
        updated[rowIndex] = { ...updated[rowIndex], [columnId]: value };
        return updated;
      });
      setEditedRows((prev) => {
        const map = new Map(prev);
        const existing = map.get(rowIndex);
        const original = existing?.original ?? rows[rowIndex];
        map.set(rowIndex, {
          rowIndex,
          original,
          edited: { ...rows[rowIndex], [columnId]: value },
        });
        return map;
      });
    },
    [rows]
  );

  const revertRow = useCallback((rowIndex: number) => {
    const edited = editedRows.get(rowIndex);
    if (!edited) return;
    setRows((prev) => {
      const updated = [...prev];
      updated[rowIndex] = edited.original;
      return updated;
    });
    setEditedRows((prev) => {
      const map = new Map(prev);
      map.delete(rowIndex);
      return map;
    });
  }, [editedRows]);

  const revertAll = useCallback(() => {
    setEditedRows((prev) => {
      const map = new Map(prev);
      map.forEach((editedRow, idx) => {
        setRows((r) => {
          const updated = [...r];
          updated[idx] = editedRow.original;
          return updated;
        });
      });
      return new Map();
    });
  }, []);

  const getChangedRows = useCallback((): RowData[] => {
    return Array.from(editedRows.values()).map((e) => e.edited);
  }, [editedRows]);

  return {
    rows,
    editedRows,
    hasChanges: editedRows.size > 0,
    changedCount: editedRows.size,
    loadRows,
    updateCell,
    revertRow,
    revertAll,
    getChangedRows,
    getAllRows: () => rows,
  };
}
