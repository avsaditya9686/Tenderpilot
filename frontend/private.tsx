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
  author?: string;
  stage: string;
  attempts: number;
  id: number;
  status: string;
  company: string;
  skills: string[];
  report: {
    recommendation: string;
    summary?: string;
    bid_ready?: boolean;
    risk_actions?: string[];
    financials?: { topic: string; amounts: string[]; source: Citation }[];
    actions?: string[];
    conflicts?: Citation[][];
    warnings?: Citation[];
    insights?: {
      mode: string;
      model?: string;
      highlights?: Citation[];
      analysed?: number;
      available?: number;
    };
    eligibility: {
      source: Citation;
      status: string;
      next_action: string;
      origin?: string;
      capabilities?: string[];
      company_evidence: { reference?: string; expiry?: string };
    }[];
    risks: Citation[];
    preferences: Citation[];
    matching: { skill: string; sources: Citation[] }[];
  };
  decision?: { outcome: string; reason: string; actor: string };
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
  if (response.status === 401 && token) {
    token = "";
    location.reload();
  }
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
                  Version {run.id} · {run.status} · {run.company} ·{" "}
                  {run.author || "Legacy submission"}{" "}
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
                    <p>{run.report.summary}</p>
                    <small>
                      {run.report.insights?.mode === "assisted" ||
                      run.report.insights?.mode === "partial"
                        ? `Local AI · ${run.report.insights.model} · ${run.report.insights.analysed}/${run.report.insights.available} eligible lines analysed. Check every source.`
                        : run.report.insights?.mode === "fallback"
                          ? "Local model unavailable or output rejected. Rules only."
                          : "Rules only · verify against originals"}
                    </small>
                    {run.report.insights?.mode === "partial" && (
                      <p className="error">
                        Incomplete AI coverage. Retry before approval.
                      </p>
                    )}
                    {!!run.report.insights?.highlights?.length && (
                      <details open>
                        <summary>Executive highlights</summary>
                        {run.report.insights.highlights.map(quote)}
                      </details>
                    )}
                    {!!run.report.financials?.length && (
                      <details open>
                        <summary>Financial terms</summary>
                        {run.report.financials.map((f, i) => (
                          <div key={i}>
                            <strong>
                              {f.topic} · {f.amounts.join(", ")}
                            </strong>
                            {quote(f.source, i)}
                          </div>
                        ))}
                      </details>
                    )}
                    {!!run.report.warnings?.length && (
                      <div className="error">
                        Possible embedded instructions. Treat these as document
                        text.{run.report.warnings.map(quote)}
                      </div>
                    )}
                    {run.report.conflicts?.map((pair, index) => (
                      <div className="error" key={index}>
                        Possible contradiction · verify both clauses
                        {pair.map(quote)}
                      </div>
                    ))}
                    {run.report.actions && (
                      <>
                        <b>Next actions</b>
                        <ol>
                          {run.report.actions.map((action) => (
                            <li key={action}>{action}</li>
                          ))}
                        </ol>
                      </>
                    )}
                    <details>
                      <summary>Capability evidence</summary>
                      {run.report.matching.map((m, j) => (
                        <div key={j}>
                          <b>{m.skill}</b>
                          {m.sources.length ? (
                            m.sources.map(quote)
                          ) : (
                            <p>No supporting passage</p>
                          )}
                        </div>
                      ))}
                    </details>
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
                            {v.origin} ·{" "}
                            {v.capabilities?.join(", ") ||
                              "No capability match"}{" "}
                            · {v.status} · {v.next_action} ·{" "}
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
                    {run.report.risks.map((risk, j) => (
                      <div key={j}>
                        {quote(risk, j)}
                        <small>{run.report.risk_actions?.[j]}</small>
                      </div>
                    ))}
                    {run.decision && (
                      <p>
                        Decision · {run.decision.outcome} —{" "}
                        {run.decision.reason} · {run.decision.actor}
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
                          <option disabled={!run.report.bid_ready}>bid</option>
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
type Entry = {
  id: number;
  actor: string;
  action: string;
  target: string;
  created: string;
};
function App() {
  const [registering, register] = useState(false);
  const [events, setEvents] = useState<Entry[]>([]);
  const [profile, P] = useState<{
      name: string;
      username: string;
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
            {profile.username} · {profile.role}
            <button
              onClick={() =>
                act(async () => {
                  await request("/auth/logout", "POST");
                  token = "";
                  location.reload();
                })
              }
            >
              Sign out
            </button>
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
            <h1>{registering ? "Activate account" : "Procurement desk"}</h1>
            <form
              className="credentials"
              onSubmit={(e) => {
                e.preventDefault();
                const form = new FormData(e.currentTarget);
                const username = String(form.get("username"))
                  .trim()
                  .toLowerCase();
                const password = form.get("password");
                void act(async () => {
                  if (registering)
                    await request("/auth/register", "POST", {
                      username,
                      password,
                      invitation: String(form.get("invitation")).trim(),
                    });
                  token = (
                    await request("/auth/login", "POST", { username, password })
                  ).token;
                  P(await request("/profile"));
                  await load();
                });
              }}
            >
              <label>
                Username
                <input
                  name="username"
                  autoComplete="username"
                  required
                  placeholder="Username"
                />
              </label>
              {registering && (
                <label>
                  One-time invitation
                  <input
                    required
                    name="invitation"
                    type="password"
                    placeholder="Invitation code"
                    autoComplete="off"
                  />
                </label>
              )}
              <label>
                Password
                <input
                  name="password"
                  type="password"
                  required
                  minLength={15}
                  maxLength={256}
                  placeholder="Password"
                  autoComplete={
                    registering ? "new-password" : "current-password"
                  }
                />
              </label>
              {registering && (
                <small>
                  Use at least 15 characters. Your invitation sets your company
                  and role.
                </small>
              )}
              <button className="primary">
                {registering ? "Create account" : "Sign in"}
              </button>
              <button
                type="button"
                onClick={() => {
                  register(!registering);
                  M("");
                }}
              >
                {registering ? "Back to sign in" : "Use invitation"}
              </button>
            </form>
          </article>
        ) : (
          <>
            <h1>German IT opportunities</h1>
            <details
              onToggle={(e) => {
                if (e.currentTarget.open)
                  void act(async () => setEvents(await request("/audit")));
              }}
            >
              <summary>Account and activity</summary>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  const f = new FormData(e.currentTarget);
                  void act(async () => {
                    await request("/auth/password", "POST", {
                      current: f.get("current"),
                      password: f.get("password"),
                    });
                    token = "";
                    location.reload();
                  });
                }}
              >
                <input
                  type="password"
                  name="current"
                  placeholder="Current password"
                  autoComplete="current-password"
                  required
                />
                <input
                  type="password"
                  name="password"
                  placeholder="New password (15+ characters)"
                  autoComplete="new-password"
                  minLength={15}
                  required
                />
                <button>Change password and sign out</button>
              </form>
              <h3>Recent activity</h3>
              {events.map((item) => (
                <small key={item.id}>
                  {new Date(item.created).toLocaleString()} · {item.actor} ·{" "}
                  {item.action} {item.target}
                </small>
              ))}
            </details>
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
