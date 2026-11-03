import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";

export function useDashboard(studentId) {
  const [state, setState] = useState({ data: null, loading: true, error: "" });

  const refetch = useCallback(async () => {
    if (!studentId) return;
    try {
      const data = await api.dashboard(studentId);
      setState({ data, loading: false, error: "" });
    } catch (e) {
      setState((s) => ({
        ...s,
        loading: false,
        error: e.message || "Gagal memuat data",
      }));
    }
  }, [studentId]);

  useEffect(() => {
    refetch();
  }, [refetch]);

  return { ...state, refetch };
}
