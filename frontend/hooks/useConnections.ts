import { useState, useEffect, useCallback } from "react";
import { connectionService } from "@/services";
import type { DatabaseConnection, CreateConnectionPayload } from "@/types";
import toast from "react-hot-toast";

export function useConnections() {
  const [connections, setConnections] = useState<DatabaseConnection[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchConnections = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await connectionService.list();
      setConnections(data);
    } catch (err: any) {
      setError(err?.response?.data?.error?.message || "Failed to load connections");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchConnections(); }, [fetchConnections]);

  const createConnection = async (payload: CreateConnectionPayload) => {
    const conn = await connectionService.create(payload);
    setConnections((prev) => [conn, ...prev]);
    toast.success("Connection created");
    return conn;
  };

  const deleteConnection = async (id: number) => {
    await connectionService.delete(id);
    setConnections((prev) => prev.filter((c) => c.id !== id));
    toast.success("Connection deleted");
  };

  const testConnection = async (id: number) => {
    const result = await connectionService.test(id);
    if (result.success) {
      toast.success("Connection successful!");
    } else {
      toast.error(`Connection failed: ${result.error}`);
    }
    return result;
  };

  return { connections, loading, error, refresh: fetchConnections, createConnection, deleteConnection, testConnection };
}
