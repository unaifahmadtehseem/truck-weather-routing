export default function ErrorBanner({ message }) {
  return (
    <div className="error-banner" role="alert">
      <strong>Couldn't complete the search.</strong>
      <span>{message}</span>
    </div>
  );
}
