import { useEffect, useState } from "react";
import { getHealth } from "./api/client.js";
import { SCREENS } from "./screens.js";
import Overview from "./screens/Overview.jsx";
import Placeholder from "./screens/Placeholder.jsx";
import Upload from "./screens/Upload.jsx";

// Screens that are fully built; every other screen still shows its placeholder.
const BUILT_SCREENS = { overview: Overview, upload: Upload };

const STATUS_LABELS = {
  checking: "Checking backend...",
  online: "Backend online",
  offline: "Backend offline",
  problem: "Backend problem",
};

// Asks GET /health now and then; never throws, so the page works with the backend off.
function useBackendStatus() {
  const [status, setStatus] = useState({ state: "checking", detail: "" });

  useEffect(() => {
    let active = true;

    async function check() {
      try {
        const data = await getHealth();
        if (!active) return;
        setStatus({
          state: data && data.status === "ok" ? "online" : "problem",
          detail: data && data.version ? `API version ${data.version}` : "",
        });
      } catch (error) {
        if (active) setStatus({ state: "offline", detail: error.message });
      }
    }

    check();
    const timer = setInterval(check, 15000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  return status;
}

export default function Dashboard({ navigate }) {
  const [screenId, setScreenId] = useState(SCREENS[0].id);
  const backend = useBackendStatus();
  const screen = SCREENS.find((item) => item.id === screenId);
  const BuiltScreen = BUILT_SCREENS[screen.id];

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          Cloud<span>Cost</span>
        </div>
        <nav aria-label="Main">
          {SCREENS.map((item) => (
            <button
              key={item.id}
              type="button"
              className="nav-button"
              style={{ display: "block", width: "100%" }}
              aria-current={item.id === screenId ? "page" : undefined}
              onClick={() => setScreenId(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>
      </aside>

      <div className="main">
        <header className="topbar">
          <div style={{ alignItems: "center", display: "flex", flexWrap: "wrap", gap: 10 }}>
            <button
              type="button"
              className="btn-ghost btn-small"
              style={{ marginTop: 0 }}
              onClick={() => navigate("landing")}
            >
              ← Home
            </button>
            <span className="pill demo">Demo mode · synthetic billing data · USD</span>
          </div>
          <span className={`pill ${backend.state}`} title={backend.detail}>
            {STATUS_LABELS[backend.state]}
          </span>
        </header>
        <main className="content">
          {BuiltScreen ? <BuiltScreen goTo={setScreenId} /> : <Placeholder screen={screen} />}
        </main>
      </div>
    </div>
  );
}