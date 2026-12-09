import L from "leaflet";
import { memo, useEffect } from "react";
import { MapContainer, Marker, Popup, TileLayer, useMap } from "react-leaflet";
import CheckpointLayer from "./CheckpointLayer.jsx";
import RouteLayer from "./RouteLayer.jsx";
import WeatherHeatmap from "./WeatherHeatmap.jsx";

const US_CENTER = [39.5, -98.35];

const endpointIcon = (letter) =>
  L.divIcon({ className: "endpoint-pin", html: `<span>${letter}</span>`, iconSize: [26, 26], iconAnchor: [13, 13] });
const ORIGIN_ICON = endpointIcon("A");
const DESTINATION_ICON = endpointIcon("B");

// Fit the view when a new trip arrives (not when weather results or selection change).
function FitToTrip({ tripRoutes }) {
  const map = useMap();
  useEffect(() => {
    if (!tripRoutes?.length) return;
    const bounds = L.latLngBounds(tripRoutes.flatMap((r) => r.geometry));
    map.fitBounds(bounds, { padding: [40, 40] });
  }, [map, tripRoutes]);
  return null;
}

function MapView({ trip, routes, selectedId, onSelect, hour, intervalMi }) {
  const selected = routes.find((r) => r.id === selectedId) ?? null;
  return (
    <MapContainer center={US_CENTER} zoom={4} preferCanvas className="map" worldCopyJump>
      <TileLayer
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'
        subdomains="abcd"
        maxZoom={19}
      />
      {trip && (
        <>
          <FitToTrip tripRoutes={trip.routes} />
          <WeatherHeatmap route={selected} hour={hour} intervalMi={intervalMi} />
          <RouteLayer routes={trip.routes} selectedId={selectedId} onSelect={onSelect} />
          <CheckpointLayer routes={routes} selectedId={selectedId} />
          <Marker position={[trip.origin.lat, trip.origin.lon]} icon={ORIGIN_ICON}>
            <Popup>Origin: {trip.origin.label}</Popup>
          </Marker>
          <Marker position={[trip.destination.lat, trip.destination.lon]} icon={DESTINATION_ICON}>
            <Popup>Destination: {trip.destination.label}</Popup>
          </Marker>
        </>
      )}
    </MapContainer>
  );
}

export default memo(MapView);
