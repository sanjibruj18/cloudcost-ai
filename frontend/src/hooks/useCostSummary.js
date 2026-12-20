import { useEffect, useState } from "react";
import { getCostSummary } from "../api/client.js";

// Loads GET /cost/summary and reports one of four phases:
//   loading | ready | empty | error
// "empty" means HTTP 404 when no dataset_id was requested, i.e. nothing has been uploaded yet.
// Pass `filters` as a plain object (service, region, environment, start_date, end_date).
// Calling `reload()` fetches again; a change in `filters` also fetches again.
export function useCostSummary(filters = {}) {
  const key = JSON.stringify(filters);
  const [reloadCount, setReloadCount] = useState(0);
  const [result, setResult] = useState({ key: null, reloadCount: -1, phase: "loading" });

  useEffect(() => {
    let active = true;
    const requested = JSON.parse(key);
    getCostSummary(requested)
      .then((data) => {
        if (active) setResult({ key, reloadCount, phase: "ready", data });
      })
      .catch((error) => {
        if (!active) return;
        const empty = error.status === 404 && !requested.dataset_id;
        setResult({ key, reloadCount, phase: empty ? "empty" : "error", error });
      });
    return () => {
      active = false;
    };
  }, [key, reloadCount]);

  // A result that belongs to older filters (or an older reload) counts as still loading.
  const current = result.key === key && result.reloadCount === reloadCount ? result : { phase: "loading" };
  return { ...current, reload: () => setReloadCount((count) => count + 1) };
}