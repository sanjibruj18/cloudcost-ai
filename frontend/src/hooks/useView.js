import { useEffect, useState } from "react";

// Which page is shown: landing | login | register | app (the dashboard).
// It is kept in the address as #landing, #login, #register or #app, so reload and the
// browser Back button work. No address means the landing page.
const VIEWS = ["landing", "login", "register", "app"];

function viewFromHash() {
  const name = window.location.hash.replace("#", "");
  return VIEWS.includes(name) ? name : "landing";
}

export function useView() {
  const [view, setView] = useState(viewFromHash);

  useEffect(() => {
    const onChange = () => setView(viewFromHash());
    window.addEventListener("hashchange", onChange);
    return () => window.removeEventListener("hashchange", onChange);
  }, []);

  function navigate(next) {
    window.location.hash = next;
    window.scrollTo(0, 0);
  }

  return [view, navigate];
}