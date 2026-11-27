import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";

export function useDashboard() {
  const [state, setState] = useState({
    data: null,
    loading: true,
    error: "",
  });

  const refetch = useCallback(async () => {
    try {
      const data = await api.home();
      setState({ data, loading: false, error: "" });
    } catch (e) {
      setState({
        data: null,
        loading: false,
        error: e.message || "Gagal memuat data",
      });
    }
  }, []);

  useEffect(() => {
    refetch();
  }, [refetch]);

  return { ...state, refetch };
}
