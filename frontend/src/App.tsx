import { NavLink, Route, BrowserRouter as Router, Routes } from "react-router-dom";
import { AppProvider } from "@/context/AppContext";
import { LivePage } from "@/pages/LivePage";
import { SessionsPage } from "@/pages/SessionsPage";

function Nav() {
  const cls = ({ isActive }: { isActive: boolean }) =>
    `px-3 py-1.5 rounded text-sm ${isActive ? "bg-accent text-black font-semibold" : "text-neutral-300 hover:bg-neutral-800"}`;
  return (
    <nav className="bg-panel border-b border-border px-4 py-3 flex items-center gap-3">
      <div className="font-bold text-lg mr-4">Pose Exercise Counter</div>
      <NavLink to="/" end className={cls}>
        Live
      </NavLink>
      <NavLink to="/sessions" className={cls}>
        Sessions
      </NavLink>
    </nav>
  );
}

export default function App() {
  return (
    <Router>
      <AppProvider>
        <Nav />
        <Routes>
          <Route path="/" element={<LivePage />} />
          <Route path="/sessions" element={<SessionsPage />} />
        </Routes>
      </AppProvider>
    </Router>
  );
}
