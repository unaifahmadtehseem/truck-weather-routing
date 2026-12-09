import { memo, useState } from "react";
import { defaultDeparture } from "../utils/format.js";

const INTERVALS = [10, 25, 50];
const MAX_LOAD_LB = 80000;

function validate(form) {
  const errors = {};
  if (!form.origin.trim()) errors.origin = "Enter an origin.";
  if (!form.destination.trim()) errors.destination = "Enter a destination.";
  else if (form.origin.trim().toLowerCase() === form.destination.trim().toLowerCase())
    errors.destination = "Destination must differ from the origin.";
  if (!form.departure || Number.isNaN(new Date(form.departure).getTime())) errors.departure = "Enter a valid departure time.";
  const load = Number(form.loadLb);
  if (!form.loadLb || !Number.isFinite(load) || load < 1 || load > MAX_LOAD_LB)
    errors.loadLb = `Enter a load between 1 and ${MAX_LOAD_LB.toLocaleString()} lb.`;
  return errors;
}

function Field({ label, error, children, htmlFor }) {
  return (
    <div className="field">
      <label htmlFor={htmlFor}>{label}</label>
      {children}
      {error && <p className="field-error">{error}</p>}
    </div>
  );
}

function SearchForm({ onSubmit, busy }) {
  const [form, setForm] = useState({
    origin: "",
    destination: "",
    departure: defaultDeparture(),
    loadLb: "40000",
    intervalMi: 25,
  });
  const [errors, setErrors] = useState({});

  const set = (key) => (e) => setForm((f) => ({ ...f, [key]: e.target.value }));

  const handleSubmit = (e) => {
    e.preventDefault();
    const found = validate(form);
    setErrors(found);
    if (Object.keys(found).length === 0) onSubmit(form);
  };

  return (
    <form className="search-form" onSubmit={handleSubmit} noValidate>
      <Field label="Origin" error={errors.origin} htmlFor="origin">
        <input id="origin" value={form.origin} onChange={set("origin")} placeholder="City, address or place" autoComplete="off" />
      </Field>
      <Field label="Destination" error={errors.destination} htmlFor="destination">
        <input id="destination" value={form.destination} onChange={set("destination")} placeholder="City, address or place" autoComplete="off" />
      </Field>
      <div className="field-row">
        <Field label="Departure" error={errors.departure} htmlFor="departure">
          <input id="departure" type="datetime-local" value={form.departure} onChange={set("departure")} />
        </Field>
        <Field label="Load (lb)" error={errors.loadLb} htmlFor="load">
          <input id="load" type="number" inputMode="numeric" min="1" max={MAX_LOAD_LB} step="500" value={form.loadLb} onChange={set("loadLb")} />
        </Field>
      </div>
      <div className="field">
        <span className="label" id="interval-label">Checkpoint every</span>
        <div className="segmented" role="radiogroup" aria-labelledby="interval-label">
          {INTERVALS.map((miles) => (
            <button
              key={miles}
              type="button"
              role="radio"
              aria-checked={form.intervalMi === miles}
              className={form.intervalMi === miles ? "active" : ""}
              onClick={() => setForm((f) => ({ ...f, intervalMi: miles }))}
            >
              {miles} mi
            </button>
          ))}
        </div>
      </div>
      <button className="primary" type="submit" disabled={busy}>
        {busy ? "Working…" : "Find routes"}
      </button>
    </form>
  );
}

export default memo(SearchForm);
