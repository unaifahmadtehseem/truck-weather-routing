import L from "leaflet";
import { memo, useEffect, useRef } from "react";
import { useMap } from "react-leaflet";
import { routeColor } from "../utils/risk.js";

// Draws every route once; selecting a route only restyles the existing lines.
function RouteLayer({ routes, selectedId, onSelect }) {
  const map = useMap();
  const linesRef = useRef(new Map());
  const onSelectRef = useRef(onSelect);
  onSelectRef.current = onSelect;

  useEffect(() => {
    const group = L.layerGroup().addTo(map);
    const lines = new Map();
    routes.forEach((route) => {
      const line = L.polyline(route.geometry, { color: routeColor(route), weight: 4, opacity: 0.6, lineJoin: "round" });
      line.bindTooltip(`Route ${route.number}`, { sticky: true });
      line.on("click", (e) => {
        L.DomEvent.stopPropagation(e);
        onSelectRef.current(route.id);
      });
      line.addTo(group);
      lines.set(route.id, line);
    });
    linesRef.current = lines;
    return () => {
      group.remove();
      linesRef.current = new Map();
    };
  }, [map, routes]);

  useEffect(() => {
    linesRef.current.forEach((line, id) => {
      const selected = id === selectedId;
      line.setStyle({ weight: selected ? 7 : 4, opacity: selected ? 1 : 0.55 });
      if (selected) line.bringToFront();
    });
  }, [selectedId, routes]);

  return null;
}

export default memo(RouteLayer);
