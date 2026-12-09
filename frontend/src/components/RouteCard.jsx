import { memo } from "react";
import { formatDuration, formatMiles } from "../utils/format.js";
import { LEVELS, levelColor, routeColor } from "../utils/risk.js";

function RiskBar({ stats }) {
  const total = stats.covered_miles || 1;
  return (
    <div className="risk-bar" role="img" aria-label="Share of route miles by risk level">
      {stats.miles_by_level.map((miles, level) =>
        miles > 0 ? (
          <span key={level} style={{ width: `${(miles / total) * 100}%`, background: LEVELS[level].color }} title={`${LEVELS[level].label}: ${formatMiles(miles)}`} />
        ) : null
      )}
    </div>
  );
}

function RouteCard({ route, selected, recommended, note, onSelect }) {
  const { stats } = route;
  return (
    <button type="button" className={`route-card${selected ? " selected" : ""}`} aria-pressed={selected} onClick={() => onSelect(route.id)}>
      <div className="rc-head">
        <span className="swatch" style={{ background: routeColor(route) }} />
        <span className="rc-title">Route {route.number}</span>
        {recommended && <span className="badge">Recommended</span>}
      </div>
      <div className="rc-main">
        <strong>{formatMiles(route.distance_mi)}</strong>
        <span>{formatDuration(route.duration_s)}</span>
      </div>
      {stats && stats.avg_risk == null ? (
        <p className="rc-note">Weather data was unavailable along this route, so it couldn't be rated.</p>
      ) : stats ? (
        <>
          <dl className="rc-metrics">
            <div><dt>Severe</dt><dd>{formatMiles(stats.severe_miles)}</dd></div>
            <div><dt>High</dt><dd>{formatMiles(stats.high_miles)}</dd></div>
            {stats.no_travel_miles > 0 && <div><dt>No Travel</dt><dd>{formatMiles(stats.no_travel_miles)}</dd></div>}
            <div>
              <dt>Average risk</dt>
              <dd><span className="dot" style={{ background: levelColor(Math.min(4, Math.round(stats.avg_risk))) }} />{stats.avg_risk_label}</dd>
            </div>
            <div>
              <dt>Worst</dt>
              <dd><span className="dot" style={{ background: levelColor(stats.worst_level) }} />{stats.worst_label}</dd>
            </div>
          </dl>
          <RiskBar stats={stats} />
          {stats.unavailable_checkpoints > 0 && (
            <p className="rc-note">Weather unavailable at {stats.unavailable_checkpoints} checkpoint(s); they're excluded from these figures.</p>
          )}
        </>
      ) : (
        <p className="muted small">Analyzing weather…</p>
      )}
      {note && <p className="rc-note">{note}</p>}
    </button>
  );
}

export default memo(RouteCard);
