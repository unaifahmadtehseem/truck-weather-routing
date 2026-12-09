const dateTime = new Intl.DateTimeFormat(undefined, {
  weekday: "short",
  month: "short",
  day: "numeric",
  hour: "numeric",
  minute: "2-digit",
});

export const formatDateTime = (isoOrDate) => dateTime.format(new Date(isoOrDate));

export function formatDuration(seconds) {
  const totalMinutes = Math.round(seconds / 60);
  const h = Math.floor(totalMinutes / 60);
  const m = totalMinutes % 60;
  return h ? `${h}h ${String(m).padStart(2, "0")}m` : `${m}m`;
}

export const formatMiles = (miles) => `${Number(miles).toLocaleString(undefined, { maximumFractionDigits: 1, minimumFractionDigits: 0 })} mi`;

const pad = (n) => String(n).padStart(2, "0");

// Value for <input type="datetime-local">: the next full hour in the browser's timezone.
export function defaultDeparture() {
  const d = new Date(Date.now() + 60 * 60 * 1000);
  d.setMinutes(0, 0, 0);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

// datetime-local value (browser local time) -> UTC ISO string for the API.
export const localInputToIso = (value) => new Date(value).toISOString();

export const escapeHtml = (value) =>
  String(value).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
