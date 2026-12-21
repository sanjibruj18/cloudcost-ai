const TEXT = {
  login: {
    title: "Log in",
    note: "The login page is built in the next step. There is no account system in the backend yet, so nobody can log in.",
  },
  register: {
    title: "Create a company account",
    note: "The sign-up page is built in a later step. There is no account system in the backend yet, so no account can be created.",
  },
};

export default function AccountPlaceholder({ kind, navigate }) {
  const text = TEXT[kind];
  return (
    <div className="landing">
      <header className="landing-nav">
        <div className="brand" style={{ padding: 0 }}>
          Cloud<span>Cost</span>
        </div>
        <button type="button" className="btn-ghost" onClick={() => navigate("landing")}>
          ← Home
        </button>
      </header>
      <main className="hero" style={{ textAlign: "left", maxWidth: 720 }}>
        <h1>{text.title}</h1>
        <div className="card">
          <span className="tag later">Not built yet</span>
          <p>{text.note}</p>
          <button type="button" className="btn" onClick={() => navigate("app")}>
            Open the demo dashboard
          </button>
        </div>
      </main>
    </div>
  );
}