import Dashboard from "./Dashboard.jsx";
import { useView } from "./hooks/useView.js";
import AccountPlaceholder from "./screens/AccountPlaceholder.jsx";
import Landing from "./screens/Landing.jsx";

export default function App() {
  const [view, navigate] = useView();

  if (view === "app") return <Dashboard navigate={navigate} />;
  if (view === "login" || view === "register") {
    return <AccountPlaceholder kind={view} navigate={navigate} />;
  }
  return <Landing navigate={navigate} />;
}