import { useState } from "react";
import ForecastSlider from "./ForecastSlider.jsx";
import MapView from "./Map.jsx";
import RiskLegend from "./RiskLegend.jsx";

// Owns the forecast hour so dragging the slider re-renders only the map panel, not the sidebar.
export default function MapPanel({ trip, routes, selectedId, onSelect, assessment }) {
  const [hour, setHour] = useState(0);
  return (
    <div className="map-panel">
      <MapView trip={trip} routes={routes} selectedId={selectedId} onSelect={onSelect} hour={hour} intervalMi={trip?.interval_mi ?? 25} />
      <div className="map-footer">
        <ForecastSlider baseTime={assessment?.weather.base_time} hour={hour} onChange={setHour} disabled={!assessment} />
        <RiskLegend />
      </div>
    </div>
  );
}
