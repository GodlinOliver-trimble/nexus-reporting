import { useMemo, useState } from "react";

const DONE = new Set(["Resolved", "Complete", "Closed", "Cancelled", "Done"]);
const URGENT = new Set(["Critical", "Highest", "High"]);

const fmtDate = (iso) => (iso ? iso.slice(0, 10) : "–");
const count = (items, key) =>
  items.reduce((m, t) => ((m[t[key] || "None"] = (m[t[key] || "None"] || 0) + 1), m), {});

function Stat({ label, value, tone }) {
  return (
    <div className={`stat ${tone || ""}`}>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
}

function Breakdown({ title, counts }) {
  const rows = Object.entries(counts).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...rows.map(([, n]) => n));
  return (
    <div className="breakdown">
      <h4>{title}</h4>
      {rows.map(([label, n]) => (
        <div className="bar-row" key={label}>
          <span className="bar-label">{label}</span>
          <span className="bar-track">
            <span className="bar-fill" style={{ width: `${(n / max) * 100}%` }} />
          </span>
          <span className="bar-n">{n}</span>
        </div>
      ))}
    </div>
  );
}

export default function TicketPanel({ title, subtitle, days, query }) {
  const { data, loading, error, reload } = query;
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [sortAsc, setSortAsc] = useState(false);

  const tickets = data?.tickets ?? [];
  const stats = useMemo(
    () => ({
      open: tickets.filter((t) => !DONE.has(t.status)).length,
      urgent: tickets.filter((t) => URGENT.has(t.priority) && !DONE.has(t.status)).length,
      unassigned: tickets.filter((t) => !t.assignee && !DONE.has(t.status)).length,
      byStatus: count(tickets, "status"),
      byAssignee: count(tickets, "assignee"),
    }),
    [tickets]
  );

  const rows = useMemo(() => {
    const q = search.trim().toLowerCase();
    const filtered = tickets.filter(
      (t) =>
        (!status || t.status === status) &&
        (!q || `${t.key} ${t.summary} ${t.assignee} ${t.reporter}`.toLowerCase().includes(q))
    );
    return filtered.sort((a, b) =>
      sortAsc ? a.created.localeCompare(b.created) : b.created.localeCompare(a.created)
    );
  }, [tickets, search, status, sortAsc]);

  return (
    <section className="panel">
      <header className="panel-head">
        <div>
          <h2>{title}</h2>
          <p className="muted">{subtitle} · last {days} day{days === 1 ? "" : "s"}</p>
        </div>
        <button className="btn" onClick={reload} disabled={loading}>
          {loading ? "Loading…" : "Refresh"}
        </button>
      </header>

      {error && <div className="error">Could not load tickets: {error}</div>}
      {loading && !data && <div className="muted pad">Loading tickets…</div>}

      {data && (
        <div className={loading ? "dim" : ""}>
          <div className="stats">
            <Stat label="Total" value={data.count} />
            <Stat label="Open" value={stats.open} />
            <Stat label="High / Critical open" value={stats.urgent} tone={stats.urgent ? "warn" : ""} />
            <Stat label="Unassigned open" value={stats.unassigned} tone={stats.unassigned ? "warn" : ""} />
          </div>

          <div className="breakdowns">
            <Breakdown title="By status" counts={stats.byStatus} />
            <Breakdown title="By assignee" counts={stats.byAssignee} />
          </div>

          <div className="filters">
            <input
              type="search"
              placeholder="Search key, summary, people…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <select value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">All statuses</option>
              {Object.keys(stats.byStatus).sort().map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
            <span className="muted">{rows.length} shown</span>
          </div>

          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Key</th>
                  <th>Summary</th>
                  <th>Status</th>
                  <th>Priority</th>
                  <th>Assignee</th>
                  <th className="sortable" onClick={() => setSortAsc((v) => !v)}>
                    Created {sortAsc ? "▲" : "▼"}
                  </th>
                </tr>
              </thead>
              <tbody>
                {rows.map((t) => (
                  <tr key={t.key}>
                    <td><a href={t.url} target="_blank" rel="noreferrer">{t.key}</a></td>
                    <td className="summary" title={t.summary}>{t.summary}</td>
                    <td><span className={`pill ${DONE.has(t.status) ? "done" : "open"}`}>{t.status}</span></td>
                    <td><span className={`prio ${t.priority}`}>{t.priority || "–"}</span></td>
                    <td>{t.assignee || <span className="muted">Unassigned</span>}</td>
                    <td>{fmtDate(t.created)}</td>
                  </tr>
                ))}
                {!rows.length && (
                  <tr><td colSpan={6} className="muted pad">No tickets match.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
