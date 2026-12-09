import { memo } from "react";
import { formatDateTime } from "../utils/format.js";

const HOURS = 48;
const TICKS = [0, 12, 24, 36, 48];

function ForecastSlider({ baseTime, hour, onChange, disabled }) {
  const label = baseTime ? formatDateTime(new Date(baseTime).getTime() + hour * 3600 * 1000) : "—";
  return (
    <div className="forecast">
      <div className="forecast-head">
        <label htmlFor="forecast-hour">Forecast hour</label>
        <span className="forecast-time">{disabled ? "Available once weather has loaded" : `${label} (+${hour} h from departure)`}</span>
      </div>
      <input
        id="forecast-hour"
        type="range"
        min="0"
        max={HOURS}
        step="1"
        value={hour}
        disabled={disabled}
        onChange={(e) => onChange(Number(e.target.value))}
      />
      <div className="forecast-ticks" aria-hidden="true">
        {TICKS.map((t) => (
          <span key={t}>{t === 0 ? "Departure" : `+${t} h`}</span>
        ))}
      </div>
    </div>
  );
}

export default memo(ForecastSlider);
