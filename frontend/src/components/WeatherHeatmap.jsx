import L from "leaflet";
import { memo, useEffect, useRef } from "react";
import { useMap } from "react-leaflet";
import { levelColor } from "../utils/risk.js";

const PANE = "weather-heat";

function ensurePane(map) {
  if (map.getPane(PANE)) return;
  const pane = map.createPane(PANE);
  pane.style.zIndex = 350; // above tiles, below route lines and markers
  pane.style.pointerEvents = "none";
  pane.style.filter = "blur(7px)"; // soften the circles into a continuous corridor
  pane.style.opacity = "0.85";
}

// Weather corridor along the selected route: one translucent circle per checkpoint, coloured by the
// forecast risk at the chosen hour. The forecast for all 49 hours arrives with the assessment, so
// moving the slider only restyles existing circles (no network calls, no layer rebuilds).
function WeatherHeatmap({ route, hour, intervalMi }) {
  const map = useMap();
  const circlesRef = useRef([]);
  const hourRef = useRef(hour);
  hourRef.current = hour;

  useEffect(() => {
    if (!route || !route.checkpoints.some((cp) => cp.forecast)) return undefined;
    ensurePane(map);
    const radiusM = Math.min(28000, Math.max(6000, intervalMi * 1609.34 * 0.55));
    const group = L.layerGroup();
    circlesRef.current = route.checkpoints.map((cp) =>
      L.circle([cp.lat, cp.lon], {
        pane: PANE,
        radius: radiusM,
        stroke: false,
        fillOpacity: 0.55,
        fillColor: levelColor(cp.forecast?.risk[hourRef.current]),
        interactive: false,
      }).addTo(group)
    );
    group.addTo(map);
    return () => {
      group.remove();
      circlesRef.current = [];
    };
  }, [map, route, intervalMi]);

  useEffect(() => {
    if (!route) return;
    circlesRef.current.forEach((circle, i) => {
      circle.setStyle({ fillColor: levelColor(route.checkpoints[i].forecast?.risk[hour]) });
    });
  }, [hour, route]);

  return null;
}

export default memo(WeatherHeatmap);
