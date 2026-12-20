// Shared loading, error and empty views for every screen that loads data.

export function LoadingState({ label = "Loading..." }) {
  return (
    <div className="state-row" role="status" aria-live="polite">
      <span className="spinner" aria-hidden="true" />
      <span className="muted">{label}</span>
    </div>
  );
}

function errorTitle(status) {
  if (status === 0) return "Cannot reach the backend";
  if (status === 404) return "Not found";
  if (status === 413) return "The file is too large";
  if (status === 422) return "The request was rejected";
  if (status === 503) return "The database is not available";
  return "Something went wrong";
}

// `error` is an ApiError from api/client.js (status 0 = the backend could not be reached).
export function ErrorState({ error, onRetry }) {
  const errors = (error && error.errors) || [];
  return (
    <div className="alert error" role="alert">
      <h2>{errorTitle(error && error.status)}</h2>
      <p>{(error && error.message) || "An unknown error occurred."}</p>
      {errors.length > 0 && (
        <ul>
          {errors.map((item, index) => (
            <li key={index}>{item}</li>
          ))}
        </ul>
      )}
      {onRetry && (
        <button type="button" className="btn btn-small" onClick={onRetry}>
          Try again
        </button>
      )}
    </div>
  );
}

// For a new account or database with no billing data yet.
export function EmptyState({ onAction, actionLabel = "Go to Upload" }) {
  return (
    <div className="card">
      <span className="tag ready">No data yet</span>
      <h2 style={{ margin: "4px 0 8px" }}>Upload your first billing file</h2>
      <p>There is no billing dataset yet. Upload a CSV file and this screen will show your costs.</p>
      {onAction && (
        <button type="button" className="btn" onClick={onAction}>
          {actionLabel}
        </button>
      )}
    </div>
  );
}