import L from "leaflet";
import { memo, useEffect } from "react";
import { useMap } from "react-leaflet";
import { levelColor } from "../utils/risk.js";
import { checkpointPopupHtml } from "./CheckpointPopup.js";

function addMarkers(group, map, route, { radius, endpointRadius, weight }) {
  const last = route.checkpoints.length - 1;
  route.checkpoints.forEach((cp) => {
    const endpoint = cp.index === 0 || cp.index === last;
    const marker = L.circleMarker([cp.lat, cp.lon], {
      radius: endpoint ? endpointRadius : radius,
      color: "#ffffff",
      weight,
      fillColor: levelColor(cp.risk?.level),
      fillOpacity: 1,
    });
    marker.on("click", (e) => {
      L.DomEvent.stopPropagation(e);
      L.popup({ maxWidth: 280, autoPanPadding: [30, 30] })
        .setLatLng(marker.getLatLng())
        .setContent(checkpointPopupHtml(cp, route))
        .openOn(map);
    });
    marker.addTo(group);
  });
}

// Checkpoints for every route, coloured by risk at the truck's ETA. The selected route's dots are
// larger and drawn last so they sit on top. Popups are built lazily on click.
// This component must stay after RouteLayer in the tree so its markers are drawn above the route lines.
function CheckpointLayer({ routes, selectedId }) {
  const map = useMap();

  useEffect(() => {
    const group = L.layerGroup().addTo(map);
    routes
      .filter((r) => r.id !== selectedId)
      .forEach((r) => addMarkers(group, map, r, { radius: 3.5, endpointRadius: 3.5, weight: 1 }));
    routes
      .filter((r) => r.id === selectedId)
      .forEach((r) => addMarkers(group, map, r, { radius: 6, endpointRadius: 8, weight: 2 }));
    return () => group.remove();
  }, [map, routes, selectedId]);

  return null;
}

export default memo(CheckpointLayer);
