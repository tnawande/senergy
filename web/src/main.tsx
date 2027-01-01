import "@fontsource/dela-gothic-one/latin-400.css";
import "@fontsource-variable/schibsted-grotesk";
import "./style.css";
import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, NavLink, Route, Routes, useLocation } from "react-router-dom";
import { api, type Answers } from "./api";
import { Home } from "./Home";
import { How } from "./How";
import { NewPlan } from "./NewPlan";
import { PlanPage } from "./PlanPage";
import { Rate } from "./Rate";
import { You } from "./You";

function App() {
  const [me, setMe] = useState<Answers | null>(null);
  const [state, setState] = useState<"loading" | "ready" | "failed">("loading");
  const { pathname } = useLocation();

  useEffect(() => {
    api.me().then(
      (found) => {
        setMe(found);
        setState("ready");
      },
      () => setState("failed"),
    );
  }, []);
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [pathname]);

  return (
    <>
      <header>
        <Link className="logo" to="/">Senergy</Link>
        <nav>
          <NavLink to="/rate">Rate places</NavLink>
          <NavLink to="/how">How it picks</NavLink>
          <NavLink to="/you">{me?.name ?? "You"}</NavLink>
        </nav>
      </header>
      {state === "failed" && (
        <main className="narrow">
          <h1>Can't reach Senergy</h1>
          <p>Check your connection, then try again.</p>
          <button className="button" onClick={() => location.reload()}>Try again</button>
        </main>
      )}
      {state === "ready" && (
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/new" element={<NewPlan me={me} setMe={setMe} />} />
          <Route path="/p/:id" element={<PlanPage me={me} setMe={setMe} />} />
          <Route path="/rate" element={<Rate me={me} setMe={setMe} />} />
          <Route path="/you" element={<You me={me} setMe={setMe} />} />
          <Route path="/how" element={<How />} />
          <Route
            path="*"
            element={
              <main className="narrow">
                <h1>Nothing at this address</h1>
                <Link className="button" to="/">Go to the start</Link>
              </main>
            }
          />
        </Routes>
      )}
      <footer>
        Map data from <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>. Made in Waterloo.
      </footer>
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </StrictMode>,
);
