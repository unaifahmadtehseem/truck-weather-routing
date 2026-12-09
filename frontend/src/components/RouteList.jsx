import { memo } from "react";
import RouteCard from "./RouteCard.jsx";

function RouteList({ routes, selectedId, recommendation, onSelect, requested }) {
  const notes = new Map((recommendation?.ranking ?? []).map((r) => [r.id, r.note]));
  return (
    <section aria-label="Route options">
      <ul className="route-list">
        {routes.map((route) => (
          <li key={route.id}>
            <RouteCard
              route={route}
              selected={route.id === selectedId}
              recommended={route.id === recommendation?.recommended_id}
              note={notes.get(route.id)}
              onSelect={onSelect}
            />
          </li>
        ))}
      </ul>
      {routes.length < requested && (
        <p className="muted small">The routing service returned {routes.length} of {requested} possible routes for this trip.</p>
      )}
    </section>
  );
}

export default memo(RouteList);
