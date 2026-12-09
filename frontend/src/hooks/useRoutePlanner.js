import { useCallback, useMemo, useRef, useState } from "react";
import { assessRoutes, fetchRoutes } from "../services/api.js";

const INITIAL = { status: "idle", stage: null, error: null, trip: null, assessment: null };

// Combine the /routes result (geometry, checkpoints, ETAs) with the /assess result (weather, risk).
function mergeRoutes(trip, assessment) {
  if (!trip) return [];
  const analysisById = new Map((assessment?.routes ?? []).map((r) => [r.id, r]));
  return trip.routes.map((route) => {
    const analysis = analysisById.get(route.id);
    return {
      ...route,
      stats: analysis?.stats ?? null,
      checkpoints: analysis ? route.checkpoints.map((cp, i) => ({ ...cp, ...analysis.checkpoints[i] })) : route.checkpoints,
    };
  });
}

export default function useRoutePlanner() {
  const [state, setState] = useState(INITIAL);
  const [selectedId, setSelectedId] = useState(null);
  const abortRef = useRef(null);

  const submit = useCallback(async (form) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setState({ ...INITIAL, status: "loading", stage: "routes" });
    setSelectedId(null);

    try {
      const trip = await fetchRoutes(form, controller.signal);
      setState({ ...INITIAL, status: "loading", stage: "weather", trip });
      setSelectedId(trip.routes[0].id);

      const assessment = await assessRoutes(trip, form, controller.signal);
      setState({ status: "ready", stage: null, error: null, trip, assessment });
      setSelectedId(assessment.recommendation.recommended_id);
    } catch (err) {
      if (controller.signal.aborted) return;
      setState({ ...INITIAL, status: "error", error: err.message || "Something went wrong. Please try again." });
    }
  }, []);

  const routes = useMemo(() => mergeRoutes(state.trip, state.assessment), [state.trip, state.assessment]);

  return {
    status: state.status,
    stage: state.stage,
    error: state.error,
    trip: state.trip,
    assessment: state.assessment,
    routes,
    selectedId,
    selectRoute: setSelectedId,
    submit,
  };
}
