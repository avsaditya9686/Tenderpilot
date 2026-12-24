import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { searchURL } from "./search.mjs";

type Tender = {
  id: number;
  title: string;
  contracting_authority: string | null;
  country: string;
};
function App() {
  const [q, setQ] = useState("");
  const [rows, setRows] = useState<Tender[]>([]);
  const [status, setStatus] = useState("Loading…");
  async function load(query: string) {
    setStatus("Loading…");
    setRows([]);
    try {
      const r = await fetch(searchURL(query));
      if (!r.ok) throw Error();
      const data: Tender[] = await r.json();
      setRows(data);
      setStatus(
        data.length
          ? "Showing up to 20 matches"
          : "No matches. Try a different keyword.",
      );
    } catch {
      setStatus("Search failed. Check the API and try again.");
    }
  }
  useEffect(() => {
    void load("");
  }, []);
  return (
    <>
      <small>COLLEGE DEMO · SAMPLE DATA</small>
      <h1>TenderPilot DE</h1>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void load(q);
        }}
      >
        <input
          aria-label="Tender keyword"
          placeholder="Search by title or description"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <button disabled={status === "Loading…"}>Search</button>
      </form>
      <p role="status">{status}</p>
      <ul>
        {rows.map((t) => (
          <li key={t.id}>
            <strong>{t.title}</strong>
            <small>
              {t.contracting_authority || "Buyer unknown"} · {t.country}
            </small>
          </li>
        ))}
      </ul>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
