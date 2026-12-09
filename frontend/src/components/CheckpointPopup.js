import { escapeHtml, formatDateTime, formatMiles } from "../utils/format.js";
import { LEVELS } from "../utils/risk.js";

// Plain HTML string for a Leaflet popup. Built lazily (on click) so hundreds of markers stay cheap.
export function checkpointPopupHtml(cp, route) {
  const isFirst = cp.index === 0;
  const isLast = cp.index === route.checkpoints.length - 1;
  const title = isFirst ? "Origin" : isLast ? "Destination" : `Checkpoint ${cp.index}`;

  const rows = [`<tr><th>Distance</th><td>${escapeHtml(formatMiles(cp.distance_mi))} from origin</td></tr>`, `<tr><th>ETA</th><td>${escapeHtml(formatDateTime(cp.eta))}</td></tr>`];

  let risk = `<p class="cp-unavailable">Weather unavailable for this checkpoint.</p>`;
  if (cp.risk && cp.weather) {
    const level = LEVELS[cp.risk.level];
    rows.push(
      `<tr><th>Wind</th><td>${cp.weather.wind_mph} mph</td></tr>`,
      `<tr><th>Rain</th><td>${cp.weather.rain_in_hr} in/hr</td></tr>`,
      `<tr><th>Snow</th><td>${cp.weather.snow_in_hr} in/hr</td></tr>`
    );
    risk = `<p><span class="cp-pill" style="background:${level.color};color:${level.text}">${escapeHtml(level.label)}</span></p><p class="cp-reason">${escapeHtml(cp.risk.reason)}</p>`;
  } else if (!route.stats) {
    risk = `<p class="cp-unavailable">Weather is still loading.</p>`;
  }

  return `<div class="cp-popup"><h3>${escapeHtml(title)} <span class="cp-route">Route ${route.number}</span></h3><table>${rows.join("")}</table>${risk}</div>`;
}
