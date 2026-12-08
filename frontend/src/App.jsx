import { useState } from "react";
import TicketPanel from "./TicketPanel.jsx";
import { useTickets } from "./useTickets.js";

const PRESETS = [1, 7, 14, 30, 60, 90];
const MAX_DAYS = 365;

export default function App() {
  const [days, setDays] = useState(7);
  const [draft, setDraft] = useState("7");

  const cis = useTickets("cis", days);
  const etools = useTickets("etools", days);

  const choose = (n) => {
    setDays(n);
    setDraft(String(n));
  };
  const onCustom = (e) => {
    setDraft(e.target.value);
    const n = Number(e.target.value);
    if (Number.isInteger(n) && n >= 1 && n <= MAX_DAYS) setDays(n);
  };
  const invalid = !(Number.isInteger(Number(draft)) && Number(draft) >= 1 && Number(draft) <= MAX_DAYS);

  return (
    <main>
      <header className="top">
        <div>
          <h1>Nexus Reporting</h1>
          <p className="muted">CIS and E-Tools Jira tickets in one view</p>
        </div>
        <div className="range">
          <span className="muted">Time range</span>
          <div className="seg">
            {PRESETS.map((n) => (
              <button key={n} className={n === days ? "on" : ""} onClick={() => choose(n)}>
                {n}d
              </button>
            ))}
          </div>
          <label className={`custom ${invalid ? "bad" : ""}`}>
            <input type="number" min="1" max={MAX_DAYS} value={draft} onChange={onCustom} />
            <span>days</span>
          </label>
        </div>
      </header>
      {invalid && <div className="error">Enter a whole number of days between 1 and {MAX_DAYS}.</div>}

      <div className="grid">
        <TicketPanel
          title="CIS Jira"
          subtitle="Business Applications Support · DX Support Request (APP) · AXP"
          days={days}
          query={cis}
        />
        <TicketPanel
          title="E-Tools Jira"
          subtitle="Project NEX · reporter svcacct_xops_itsm"
          days={days}
          query={etools}
        />
      </div>
    </main>
  );
}
