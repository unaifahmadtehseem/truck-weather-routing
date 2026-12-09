const STEPS = [
  { id: "routes", label: "Finding routes and calculating checkpoints" },
  { id: "weather", label: "Loading weather and analyzing route risk" },
];

export default function LoadingStatus({ stage }) {
  const current = STEPS.findIndex((s) => s.id === stage);
  return (
    <ol className="loading-status" aria-live="polite">
      {STEPS.map((step, i) => {
        const state = i < current ? "done" : i === current ? "active" : "pending";
        return (
          <li key={step.id} className={state}>
            <span className="step-mark" aria-hidden="true">{state === "done" ? "✓" : i + 1}</span>
            <span>
              {step.label}
              {state === "active" ? "…" : ""}
            </span>
          </li>
        );
      })}
    </ol>
  );
}
