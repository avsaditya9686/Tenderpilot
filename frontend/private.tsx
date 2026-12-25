import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
type Tender = {
  id: number;
  title: string;
  contracting_authority: string;
  submission_deadline: string;
  source_url: string;
  procurement_type: string;
  description: string;
};
type Doc = {
  id: number;
  filename: string;
  page_count: number;
  processing_status: string;
};
type Citation = { document: number; page: number; text: string };
type Source = {
  lots?: string[];
  dates?: string[];
  times?: string[];
  amends?: string;
  version?: number;
};
function berlin(value: string) {
  return value
    ? new Date(value).toLocaleString("en-GB", {
        timeZone: "Europe/Berlin",
        dateStyle: "medium",
        timeStyle: "short",
      }) + " Berlin"
    : "Check TED";
}
type Run = {
  stage: string;
  attempts: number;
  id: number;
  status: string;
  company: string;
  skills: string[];
  report: {
    recommendation: string;
    eligibility: {
      source: Citation;
      status: string;
      next_action: string;
      company_evidence: { reference?: string; expiry?: string };
    }[];
    risks: Citation[];
    preferences: Citation[];
    matching: { skill: string; sources: Citation[] }[];
  };
  decision?: { outcome: string; reason: string };
};
let token = "";
async function request(path: string, method = "GET", data?: object) {
  const response = await fetch(path, {
    method,
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type":
        data instanceof File ? "application/pdf" : "application/json",
    },
    body: data instanceof File ? data : JSON.stringify(data),
  });
  if (!response.ok) {
    const msg = await response.json();
    throw Error(
      typeof msg.detail === "string"
        ? msg.detail
        : "Check the submitted values",
    );
  }
  return path.startsWith("/pdf/") ? response.blob() : response.json();
}
function save(blob: Blob, name: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}
function Case({ t, analyst }: { t: Tender; analyst: boolean }) {
  const base = "/cases/" + t.id;
  const [source, setSource] = useState<Source>({});
  const [docs, D] = useState<Doc[]>([]),
    [runs, R] = useState<Run[]>([]),
    [error, E] = useState(""),
    [busy, B] = useState(false);
  const [answer, A] = useState<{ answer: string; sources: Citation[] }>();
  async function load() {
    const [d, r, metadata] = await Promise.all([
      request("/tenders/" + t.id + "/documents"),
      request(base + "/runs"),
      request(base + "/source"),
    ]);
    setSource(metadata);
    D(d);
    R(r);
  }
  async function act(fn: () => Promise<unknown>) {
    B(true);
    E("");
    try {
      await fn();
      await load();
    } catch (e) {
      E(String(e));
    } finally {
      B(false);
    }
  }
  useEffect(() => {
    void act(load);
  }, [t]);
  const r = runs[0];
  useEffect(() => {
    if (r?.status === "queued") {
      const timer = setTimeout(() => load().catch((e) => E(String(e))), 2000);
      return () => clearTimeout(timer);
    }
  }, [runs]);
  function quote(c: Citation, i: number) {
    return (
      <blockquote key={i}>
        {c.text}
        <small>
          {docs.find((d) => d.id === c.document)?.filename} · p. {c.page}
        </small>
      </blockquote>
    );
  }
  return (
    <article>
      <small>
        NOTICE · {t.id} · CPV {t.procurement_type || "—"}
      </small>
      <h2>{t.title}</h2>
      <p>{t.contracting_authority}</p>
      <p>{t.description}</p>
      <p>
        Deadline {berlin(t.submission_deadline)} ·{" "}
        {t.source_url?.startsWith("https://ted.europa.eu/") && (
          <a target="_blank" rel="noreferrer" href={t.source_url}>
            Verify lots and time on TED ↗
          </a>
        )}
      </p>
      <section>
        {source.amends && (
          <p className="error">
            Amendment to {source.amends}. Verify the revised terms on TED.
          </p>
        )}
        {!!source.lots?.length && (
          <details>
            <summary>
              TED lots ({source.lots.length}) · version{" "}
              {source.version ?? "unknown"}
            </summary>
            <p>{source.lots.join(", ")}</p>
            <p>Dates · {source.dates?.join(", ") || "Unavailable"}</p>
            <p>Times · {source.times?.join(", ") || "Unavailable"}</p>
            <small>
              TED returns separate lists. Verify each lot’s deadline in the
              source notice.
            </small>
          </details>
        )}
        <h3>Source documents</h3>
        {docs.map((d) => (
          <p key={d.id}>
            <button
              onClick={() =>
                act(async () => save(await request("/pdf/" + d.id), d.filename))
              }
            >
              {d.filename} ↓
            </button>{" "}
            {d.page_count} pages · {d.processing_status}
          </p>
        ))}
        {analyst && (
          <label>
            Upload an authorised PDF · up to 12 MB
            <input
              type="file"
              accept=".pdf"
              disabled={busy}
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f)
                  void act(() =>
                    request(
                      base + "/pdf?name=" + encodeURIComponent(f.name),
                      "POST",
                      f,
                    ),
                  );
              }}
            />
          </label>
        )}
      </section>
      {error && (
        <p role="alert" className="error">
          {error}
        </p>
      )}
      {busy && <p role="status">Working…</p>}
      {!!docs.length && (
        <>
          <section>
            <h3>Ask the documents</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                void act(async () =>
                  A(
                    await request(
                      base +
                        "/ask?q=" +
                        encodeURIComponent(String(data.get("q"))) +
                        "&semantic=" +
                        data.has("semantic"),
                    ),
                  ),
                );
              }}
            >
              <input
                required
                minLength={2}
                name="q"
                placeholder="Which certifications are required?"
              />
              <label>
                <input
                  style={{ minWidth: 0 }}
                  type="checkbox"
                  name="semantic"
                  defaultChecked
                />{" "}
                Semantic
              </label>
              <button disabled={busy}>Find evidence</button>
            </form>
            {answer && (
              <>
                <p>{answer.answer}</p>
                <details>
                  <summary>Source passages ({answer.sources.length})</summary>
                  {answer.sources.map(quote)}
                </details>
              </>
            )}
          </section>
          <section>
            <div className="line">
              <h3>Assessment</h3>
              {analyst && (
                <button
                  className="primary"
                  disabled={busy || r?.status === "queued"}
                  onClick={() => act(() => request(base + "/runs", "POST"))}
                >
                  Assess tender
                </button>
              )}
            </div>
            <small>
              Save the company profile first. Verify all requirements against
              original documents. Partial extraction can omit pages.
            </small>
            {runs.map((run, i) => (
              <details key={run.id} open={!i}>
                <summary>
                  Version {run.id} · {run.status} · {run.company}{" "}
                  {["queued", "failed"].includes(run.status) && (
                    <span>
                      {" "}
                      · {run.stage} · attempt {run.attempts || 1}
                    </span>
                  )}
                </summary>
                {run.report && (
                  <>
                    <h3>{run.report.recommendation}</h3>
                    <p>
                      Profile matches ·{" "}
                      {run.report.matching
                        .filter((m) => m.sources.length)
                        .map((m) => m.skill)
                        .join(", ") || "None"}
                    </p>
                    <b>Mandatory clauses ({run.report.eligibility.length})</b>
                    <form
                      style={{ display: "block" }}
                      onSubmit={(e) => {
                        e.preventDefault();
                        const data = new FormData(e.currentTarget);
                        void act(() =>
                          request(
                            "/runs/" + run.id + "/proofs",
                            "POST",
                            run.report.eligibility.map((v, j) => ({
                              status: data.get("status" + j),
                              reference: data.get("ref" + j),
                              expiry: data.get("expiry" + j) || null,
                            })),
                          ),
                        );
                      }}
                    >
                      {run.report.eligibility.map((v, j) => (
                        <div key={j}>
                          <small>
                            {v.status} · {v.next_action} ·{" "}
                            {v.company_evidence.reference}{" "}
                            {v.company_evidence.expiry}
                          </small>
                          {quote(v.source, j)}
                          {analyst && !i && run.status === "review" && (
                            <div className="line">
                              <select
                                name={"status" + j}
                                defaultValue={v.status}
                              >
                                <option>unknown</option>
                                <option>met</option>
                                <option>unmet</option>
                              </select>
                              <input
                                name={"ref" + j}
                                placeholder="Company evidence reference"
                                defaultValue={v.company_evidence.reference}
                              />
                              <label>
                                Valid through{" "}
                                <input
                                  type="date"
                                  name={"expiry" + j}
                                  defaultValue={v.company_evidence.expiry || ""}
                                />
                              </label>
                            </div>
                          )}
                        </div>
                      ))}
                      {analyst &&
                        !i &&
                        run.status === "review" &&
                        run.report.eligibility.length > 0 && (
                          <button disabled={busy}>
                            Reassess with evidence
                          </button>
                        )}
                    </form>
                    <b>Preferences ({run.report.preferences.length})</b>
                    {run.report.preferences.map(quote)}
                    <b>Risk flags ({run.report.risks.length})</b>
                    {run.report.risks.map(quote)}
                    {run.decision && (
                      <p>
                        Decision · {run.decision.outcome} —{" "}
                        {run.decision.reason}
                      </p>
                    )}
                    {!analyst && !i && run.status === "review" && (
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          const data = new FormData(e.currentTarget);
                          void act(() =>
                            request("/runs/" + run.id + "/decision", "POST", {
                              outcome: data.get("outcome"),
                              reason: data.get("reason"),
                            }),
                          );
                        }}
                      >
                        <select name="outcome">
                          <option>revise</option>
                          <option>bid</option>
                          <option>no-bid</option>
                        </select>
                        <input
                          name="reason"
                          placeholder="Review rationale"
                          required
                          minLength={3}
                        />
                        <button>Record decision</button>
                      </form>
                    )}
                    <button
                      onClick={() =>
                        save(
                          new Blob(
                            [JSON.stringify({ tender: t, ...run }, null, 2)],
                            { type: "application/json" },
                          ),
                          "report-" + run.id + ".json",
                        )
                      }
                    >
                      Download report ↓
                    </button>
                  </>
                )}
              </details>
            ))}
          </section>
        </>
      )}
    </article>
  );
}
function App() {
  const [profile, P] = useState<{
      name: string;
      role: string;
      capabilities: string;
    }>(),
    [rows, R] = useState<Tender[]>([]),
    [selected, S] = useState<Tender>(),
    [msg, M] = useState(""),
    [q, Q] = useState(""),
    [page, N] = useState(0);
  async function act(fn: () => Promise<void>) {
    M("");
    try {
      await fn();
    } catch (e) {
      M(String(e));
    }
  }
  async function load(n = 0) {
    const rows = await request(
      "/tenders/search?limit=20&skip=" + 20 * n + "&q=" + encodeURIComponent(q),
    );
    R(rows);
    S(rows[0]);
    N(n);
  }
  const analyst = profile?.role === "ANALYST";
  return (
    <>
      <header>
        <b>
          TenderPilot <span>DE</span>
        </b>
        {profile && (
          <>
            {profile.role}
            <button onClick={() => location.reload()}>Sign out</button>
          </>
        )}
      </header>
      <main>
        {msg && (
          <p role="status" className="error">
            {msg}
          </p>
        )}
        {!profile ? (
          <article className="login">
            <small>PRIVATE WORKSPACE</small>
            <h1>Procurement desk</h1>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                token = String(new FormData(e.currentTarget).get("token"));
                void act(async () => {
                  P(await request("/profile"));
                  await load();
                });
              }}
            >
              <input
                name="token"
                type="password"
                required
                placeholder="Workspace key"
              />
              <button className="primary">Sign in</button>
            </form>
          </article>
        ) : (
          <>
            <h1>German IT opportunities</h1>
            <details>
              <summary>
                Company profile · {profile.name || "Set up your company"}
              </summary>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const data = new FormData(e.currentTarget);
                  void act(async () => {
                    await request("/profile", "PUT", {
                      name: data.get("name"),
                      capabilities: data.get("skills"),
                    });
                    P(await request("/profile"));
                    M("Profile saved");
                  });
                }}
              >
                <input
                  name="name"
                  required
                  readOnly={!analyst}
                  placeholder="Company name"
                  defaultValue={profile.name}
                />
                <input
                  name="skills"
                  required
                  readOnly={!analyst}
                  placeholder="Cloud, ISO 27001, Java"
                  defaultValue={profile.capabilities}
                />
                {analyst && <button>Save profile</button>}
              </form>
            </details>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                void act(() => load());
              }}
            >
              <input
                placeholder="Search notices"
                value={q}
                onChange={(e) => Q(e.target.value)}
              />
              <button className="primary">Search</button>
              {analyst && (
                <button
                  type="button"
                  onClick={() =>
                    act(async () => {
                      const data = await request("/sync", "POST");
                      M(
                        data.inserted +
                          " new notices · " +
                          data.updated +
                          " refreshed · " +
                          data.skipped +
                          " skipped",
                      );
                      await load();
                    })
                  }
                >
                  Sync TED
                </button>
              )}
            </form>
            <div className="grid">
              <aside>
                <nav>
                  <button
                    disabled={!page}
                    onClick={() => act(() => load(page - 1))}
                  >
                    ←
                  </button>
                  Page {page + 1}
                  <button
                    disabled={rows.length < 20}
                    onClick={() => act(() => load(page + 1))}
                  >
                    →
                  </button>
                </nav>
                <div className="list">
                  {!rows.length && "No matching notices"}
                  {rows.map((t) => (
                    <button
                      key={t.id}
                      className={selected?.id === t.id ? "active" : ""}
                      onClick={() => S(t)}
                    >
                      <small>
                        {t.contracting_authority} ·{" "}
                        {berlin(t.submission_deadline)}
                      </small>
                      {t.title}
                    </button>
                  ))}
                </div>
              </aside>
              {selected && (
                <Case key={selected.id} t={selected} analyst={analyst} />
              )}
            </div>
          </>
        )}
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
