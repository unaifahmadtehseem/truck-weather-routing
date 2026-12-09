export default function RecommendationSummary({ recommendation, routeNumber, weather }) {
  return (
    <section className="recommendation" aria-label="Recommendation">
      <h2>Route {routeNumber} recommended</h2>
      <p>{recommendation.explanation}</p>
      {recommendation.warnings.map((w) => (
        <p key={w} className="recommendation-warning">{w}</p>
      ))}
      <p className="muted small">Weather: {weather.source}, hourly forecast sampled at each checkpoint's ETA.</p>
    </section>
  );
}
