// Risk levels match backend/api/services/risk.py (0 = Low ... 4 = No Travel).
export const LEVELS = [
  { label: "Low", color: "#2f9e44", text: "#ffffff" },
  { label: "Moderate", color: "#f2c200", text: "#2a2200" },
  { label: "High", color: "#f08c00", text: "#2a1700" },
  { label: "Severe", color: "#d62828", text: "#ffffff" },
  { label: "No Travel", color: "#6b0f1a", text: "#ffffff" },
];

export const UNKNOWN_COLOR = "#9aa3ad";

export const levelColor = (level) => (level == null ? UNKNOWN_COLOR : LEVELS[level].color);
export const levelLabel = (level) => (level == null ? "Unavailable" : LEVELS[level].label);

export const ROUTE_COLORS = ["#1d5fbf", "#6d4cc2", "#4b5563"];
export const routeColor = (route) => ROUTE_COLORS[(route.number - 1) % ROUTE_COLORS.length];
