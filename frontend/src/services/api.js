import { localInputToIso } from "../utils/format.js";

const BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const TIMEOUT_MS = 90_000; // free hosting can take a while to wake up

export class ApiClientError extends Error {}

async function post(path, body, signal) {
  const controller = new AbortController();
  let timedOut = false;
  const timer = setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, TIMEOUT_MS);
  signal?.addEventListener("abort", () => controller.abort());

  let response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (err) {
    if (signal?.aborted) throw err; // cancelled by a newer search
    if (timedOut) throw new ApiClientError("The server took too long to respond. Please try again.");
    throw new ApiClientError("Can't reach the server. Check your connection and try again.");
  } finally {
    clearTimeout(timer);
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    /* non-JSON error page */
  }
  if (!response.ok) {
    throw new ApiClientError(data?.error?.message || `The server returned an error (${response.status}).`);
  }
  return data;
}

export function fetchRoutes(form, signal) {
  return post(
    "/api/routes/",
    {
      origin: form.origin,
      destination: form.destination,
      departure: localInputToIso(form.departure),
      load_lb: Number(form.loadLb),
      interval_mi: Number(form.intervalMi),
    },
    signal
  );
}

// Sends back only what the server needs (ids, totals and checkpoint positions/ETAs), not the drawn geometry.
export function assessRoutes(trip, form, signal) {
  return post(
    "/api/assess/",
    {
      departure: trip.departure,
      load_lb: Number(form.loadLb),
      routes: trip.routes.map((r) => ({
        id: r.id,
        number: r.number,
        distance_mi: r.distance_mi,
        duration_s: r.duration_s,
        checkpoints: r.checkpoints.map(({ index, distance_mi, lat, lon, eta }) => ({ index, distance_mi, lat, lon, eta })),
      })),
    },
    signal
  );
}
