import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";

export function useDashboard(studentId) {
  const [state, setState] = useState({
    data: null,
    loading: Boolean(studentId),
    error: "",
  });

  const refetch = useCallback(async () => {
    if (!studentId) {
      setState({ data: null, loading: false, error: "" });
      return;
    }

    setState((current) => ({
      ...current,
      loading: true,
      error: "",
    }));

    try {
      const data = await api.dashboard(studentId);
      setState({ data, loading: false, error: "" });
    } catch (e) {
      setState({
        data: null,
        loading: false,
        error: e.message || "Gagal memuat data",
      });
    }
  }, [studentId]);

  useEffect(() => {
    refetch();
  }, [refetch]);

  return { ...state, refetch };
}
