// Shown for every screen until its real content is built. It never shows numbers.
export default function Placeholder({ screen }) {
  return (
    <section>
      <h1>{screen.label}</h1>
      <p className="subtitle">{screen.summary}</p>
      <div className="card">
        {screen.ready ? (
          <>
            <span className="tag ready">Backend ready</span>
            <p>
              This screen is built in the next frontend step. It will use{" "}
              <code>{screen.endpoint}</code>.
            </p>
          </>
        ) : (
          <>
            <span className="tag later">Not available yet</span>
            <p>{screen.note}</p>
            <p className="muted">No data is shown here until the backend provides it.</p>
          </>
        )}
      </div>
    </section>
  );
}