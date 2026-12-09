import { memo } from "react";
import { LEVELS } from "../utils/risk.js";

function RiskLegend() {
  return (
    <div className="legend">
      <ul className="legend-items" aria-label="Risk levels">
        {LEVELS.map((level) => (
          <li key={level.label}>
            <span className="legend-swatch" style={{ background: level.color }} />
            {level.label}
          </li>
        ))}
      </ul>
      <p className="legend-note">Checkpoint dots show risk at the truck's ETA (larger on the selected route). Corridor shading shows the forecast at the selected hour.</p>
    </div>
  );
}

export default memo(RiskLegend);
