import { useCallback, useEffect, useState } from "react";
import { api } from "../lib/api";

export function useStudentProgress(studentId) {
  const [state, setState] = useState({ progress: null, loading: true, error: "" });

  const refetch = useCallback(async () => {
    try {
      const progress = await api.progress(studentId);
      setState({ progress, loading: false, error: "" });
    } catch (e) {
      setState((s) => ({ ...s, loading: false, error: e.message || "Gagal memuat data" }));
    }
  }, [studentId]);

  useEffect(() => {
    refetch();
  }, [refetch]);

  return { ...state, refetch };
}
