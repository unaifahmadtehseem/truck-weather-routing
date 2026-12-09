import ErrorBanner from "./components/ErrorBanner.jsx";
import LoadingStatus from "./components/LoadingStatus.jsx";
import MapPanel from "./components/MapPanel.jsx";
import RecommendationSummary from "./components/RecommendationSummary.jsx";
import RouteList from "./components/RouteList.jsx";
import SearchForm from "./components/SearchForm.jsx";
import useRoutePlanner from "./hooks/useRoutePlanner.js";

export default function App() {
  const planner = useRoutePlanner();
  const { status, stage, error, trip, assessment, routes, selectedId } = planner;
  const loading = status === "loading";
  const recommendation = assessment?.recommendation;
  const recommended = routes.find((r) => r.id === recommendation?.recommended_id);

  return (
    <div className="app">
      <header className="topbar">
        <h1>Weather-Aware Truck Routing</h1>
      </header>
      <div className="layout">
        <aside className="sidebar">
          <SearchForm onSubmit={planner.submit} busy={loading} />
          {loading && <LoadingStatus stage={stage} />}
          {error && <ErrorBanner message={error} />}
          {status === "idle" && (
            <p className="empty muted">Enter a trip to compare up to three routes by weather risk at the time your truck reaches each checkpoint.</p>
          )}
          {recommendation && recommended && (
            <RecommendationSummary recommendation={recommendation} routeNumber={recommended.number} weather={assessment.weather} />
          )}
          {routes.length > 0 && (
            <RouteList
              routes={routes}
              selectedId={selectedId}
              recommendation={recommendation}
              onSelect={planner.selectRoute}
              requested={trip.requested_routes}
            />
          )}
        </aside>
        <main className="map-area">
          <MapPanel trip={trip} routes={routes} selectedId={selectedId} onSelect={planner.selectRoute} assessment={assessment} />
        </main>
      </div>
    </div>
  );
}
