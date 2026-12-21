const FEATURES = [
  {
    title: "Upload and validate",
    text: "Upload a billing CSV file. It is fully checked, and nothing is stored if it is invalid.",
    status: "available",
  },
  {
    title: "Cost overview",
    text: "Total cost, daily average, the biggest service and the daily cost trend at a glance.",
    status: "available",
  },
  {
    title: "Cost explorer",
    text: "Filter costs by date range, service, region and environment, with a sortable table and export.",
    status: "soon",
  },
  {
    title: "Cost forecasting",
    text: "Forecast daily cost and compare forecasting models, with honest error measures.",
    status: "soon",
  },
  {
    title: "Anomaly detection",
    text: "Flag unusual cost days and show how well the detection works (precision and recall).",
    status: "soon",
  },
  {
    title: "Savings recommendations",
    text: "Advisory suggestions with evidence. A person reviews every one; nothing changes your cloud automatically.",
    status: "soon",
  },
];

export default function Landing({ navigate }) {
  return (
    <div className="landing">
      <header className="landing-nav">
        <div className="brand" style={{ padding: 0 }}>
          Cloud<span>Cost</span>
        </div>
        <div className="actions">
          <button type="button" className="btn-ghost" onClick={() => navigate("login")}>
            Log in
          </button>
          <button type="button" className="btn" onClick={() => navigate("register")}>
            Sign up
          </button>
        </div>
      </header>

      <main>
        <section className="hero">
          <h1>Understand your cloud bill. Spot unusual spending.</h1>
          <p>
            CloudCost helps you see where cloud money goes, forecast what comes next and find
            advisory ways to save, with a person reviewing every suggestion.
          </p>
          <div className="actions">
            <button type="button" className="btn" onClick={() => navigate("app")}>
              Open the demo dashboard
            </button>
            <button type="button" className="btn-ghost" onClick={() => navigate("register")}>
              Create an account
            </button>
          </div>
          <div className="demo-note">
            Demo mode: all data is synthetic and simulated (USD). Nothing connects to a real cloud
            account, and no real payments exist.
          </div>
        </section>

        <section aria-label="Features" className="features">
          {FEATURES.map((feature) => (
            <article className="feature" key={feature.title}>
              <h3>{feature.title}</h3>
              <p>{feature.text}</p>
              <span className={`tag ${feature.status === "available" ? "available" : "later"}`}>
                {feature.status === "available" ? "Available in the demo" : "In development"}
              </span>
            </article>
          ))}
        </section>
      </main>

      <footer className="landing-footer">
        Final-year CSE project (CSE/26/GROUP/02) · AI-Powered Cloud Cost Optimization and Forecasting
        Platform
      </footer>
    </div>
  );
}
