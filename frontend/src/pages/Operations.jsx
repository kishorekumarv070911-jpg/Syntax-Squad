import { useState } from "react";
import {
  phantomApi,
  apiRequest,
} from "../services/phantomApi";

export default function Operations() {
  const [username, setUsername] = useState("auditor");
  const [password, setPassword] = useState("");
  const [token, setToken] = useState("");
  const [summary, setSummary] = useState(null);
  const [events, setEvents] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [questions, setQuestions] = useState("");
  const [result, setResult] = useState(null);
  const [audit, setAudit] = useState(null);
  const [verification, setVerification] = useState(null);
  const [canaryResult, setCanaryResult] = useState(null);
  const [phoenixStatus, setPhoenixStatus] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const card =
    "bg-slate-900 border border-slate-700 rounded-xl p-5";

  const button =
    "bg-cyan-600 hover:bg-cyan-500 rounded-lg px-5 py-2 font-semibold disabled:opacity-50";

  const input =
    "bg-slate-950 border border-slate-700 rounded-lg p-3 w-full text-white";

  async function run(task) {
    setBusy(true);
    setError("");

    try {
      await task();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function login(e) {
    e.preventDefault();

    await run(async () => {
      const data = await phantomApi.login(username, password);
      const accessToken = data.access_token || data.token;

      if (!accessToken) {
        throw new Error("Access token missing from response.");
      }

      setToken(accessToken);
      setPassword("");
    });
  }

  async function refresh() {
    await run(async () => {
      const responses = await Promise.allSettled([
        phantomApi.summary(token),
        phantomApi.events(token),
        phantomApi.alerts(token),
      ]);

      if (responses[0].status === "fulfilled")
        setSummary(responses[0].value);

      if (responses[1].status === "fulfilled")
        setEvents(responses[1].value.events || []);

      if (responses[2].status === "fulfilled")
        setAlerts(responses[2].value || []);

      setError(
        responses
          .filter((r) => r.status === "rejected")
          .map((r) => r.reason.message)
          .join(" | ")
      );
    });
  }

  async function analyze() {
    setResult(null);

    await run(async () => {
      const items = questions
        .split("\n")
        .map((q) => q.trim())
        .filter(Boolean);

      if (items.length < 20 || items.length > 90) {
        throw new Error("Enter 20–90 questions, one per line.");
      }

      setResult(await phantomApi.analyze(items, token));
    });
  }

  async function loadAudit() {
    await run(async () => {
      setAudit(await phantomApi.auditTimeline(token));
    });
  }

  async function verifyAudit() {
    setVerification(null);

    await run(async () => {
      const data = await phantomApi.auditVerify(token);
      setVerification(data);
    });
  }

  async function logout() {
    await run(async () => {
      try {
        await apiRequest("/auth/logout", {
          method: "POST",
          token,
        });
      } finally {
        setToken("");
        setSummary(null);
        setEvents([]);
        setAlerts([]);
        setResult(null);
        setAudit(null);
        setVerification(null);
        setCanaryResult(null);
        setPhoenixStatus(null);
        setQuestions("");
      }
    });
  }

  function riskColor(level) {
    if (level === "HIGH") return "text-red-400";
    if (level === "MEDIUM") return "text-yellow-400";
    return "text-green-400";
  }

  return (
    <div className="min-h-screen bg-slate-950 text-white p-6 space-y-6">
      <header>
        <p className="text-cyan-400 tracking-widest">
          PHANTOM PROTOCOL
        </p>
        <h1 className="text-3xl font-bold mt-2">
          Ghost Operations Centre
        </h1>
        <p className="text-slate-400 mt-2">
          Live security monitoring, forensic intelligence
          and audit verification.
        </p>
      </header>

      {error && (
        <div className="bg-red-950 border border-red-700 p-4 rounded-lg">
          {error}
        </div>
      )}

      {!token ? (
        <form
          onSubmit={login}
          className={`${card} max-w-md space-y-4`}
        >
          <h2 className="text-xl font-bold">
            Secure Authentication
          </h2>

          <input
            className={input}
            placeholder="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            required
          />

          <input
            className={input}
            type="password"
            placeholder="Runtime password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />

          <button className={button} disabled={busy}>
            Authenticate
          </button>
        </form>
      ) : (
        <>
          <div className="flex flex-wrap gap-3">
            <button
              className={button}
              disabled={busy}
              onClick={refresh}
            >
              Refresh Monitoring
            </button>

            <button
              className={button}
              disabled={busy}
              onClick={logout}
            >
              Logout
            </button>
          </div>


          <section className={card}>
            <h2 className="text-xl font-bold text-cyan-400 mb-3">
              Ghost Bait & Phoenix Recovery
            </h2>

            <p className="text-slate-400 mb-4">
              Controlled synthetic security demonstration
            </p>

            <div className="flex flex-wrap gap-3">
              <button
                className={button}
                disabled={busy}
                onClick={() => run(async () => {
                  const data = await apiRequest(
                    "/security/canaries", { token }
                  );

                  if (!data.synthetic_only || !data.decoys?.length) {
                    throw new Error("Synthetic decoys unavailable");
                  }

                  const result = await apiRequest(
                    "/security/canaries/simulate", {
                      method: "POST",
                      token,
                      body: {
                        resource_id: data.decoys[0].resource_id
                      }
                    }
                  );

                  setCanaryResult(result);
                  setAlerts(await phantomApi.alerts(token));
                  setAudit(await phantomApi.auditTimeline(token));
                })}
              >
                Simulate Ghost Bait
              </button>

              <button
                className={button}
                disabled={busy}
                onClick={() => run(async () => {
                  setPhoenixStatus(await apiRequest(
                    "/phoenix/status", { token }
                  ));
                })}
              >
                Verify Phoenix Recovery
              </button>
            </div>

            {canaryResult && (
              <pre className="mt-4 p-4 bg-slate-950 rounded-lg overflow-auto text-xs">
                {JSON.stringify(canaryResult, null, 2)}
              </pre>
            )}

            {phoenixStatus && (
              <pre className="mt-4 p-4 bg-slate-950 rounded-lg overflow-auto text-xs">
                {JSON.stringify(phoenixStatus, null, 2)}
              </pre>
            )}
          </section>

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            {[
              ["Total Events", summary?.total_events],
              ["Denied Events", summary?.denied_events],
              ["High Risk", summary?.high_risk_events],
              ["Critical Events", summary?.critical_events],
            ].map(([label, value]) => (
              <div className={card} key={label}>
                <p className="text-slate-400">{label}</p>
                <p className="text-3xl font-bold text-cyan-400 mt-2">
                  {value ?? "—"}
                </p>
              </div>
            ))}
          </div>

          <section className={card}>
            <h2 className="text-xl font-bold mb-4">
              Ghost Sentinel — Security Alerts
            </h2>

            {alerts.length === 0 && (
              <p className="text-slate-400">
                No alerts loaded.
              </p>
            )}

            <div className="space-y-3">
              {alerts.map((alert) => (
                <div
                  key={alert.alert_id}
                  className="bg-slate-950 rounded-lg p-4"
                >
                  <p className={riskColor(alert.risk_level)}>
                    {alert.risk_level} — {alert.event_type}
                  </p>
                  <p>{alert.reason}</p>
                  <small className="text-slate-400">
                    {alert.actor_id} | {alert.status}
                  </small>
                </div>
              ))}
            </div>
          </section>

          <section className={card}>
            <h2 className="text-xl font-bold mb-4">
              Live Security Events
            </h2>

            <div className="overflow-x-auto">
              <table className="w-full text-left">
                <thead className="text-slate-400">
                  <tr>
                    <th className="p-3">Actor</th>
                    <th>Event</th>
                    <th>Risk</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {events.map((event) => (
                    <tr
                      key={event.event_id}
                      className="border-t border-slate-800"
                    >
                      <td className="p-3">{event.actor_id}</td>
                      <td>{event.event_type}</td>
                      <td className={riskColor(event.risk_level)}>
                        {event.risk_level}
                      </td>
                      <td>{event.status}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className={`${card} space-y-4`}>
            <h2 className="text-xl font-bold">
              AI Leak Detective
            </h2>

            <textarea
              className={input}
              rows={8}
              placeholder="Enter 20–90 synthetic questions, one per line"
              value={questions}
              onChange={(e) => setQuestions(e.target.value)}
            />

            <button
              className={button}
              disabled={busy}
              onClick={analyze}
            >
              Analyze Evidence
            </button>

            {result && (
              <div className="grid md:grid-cols-3 gap-4">
                {[
                  ["Matched", result.leak_analysis?.matched_count],
                  ["Match Rate", `${result.leak_analysis?.match_rate}%`],
                  ["Potentially Affected", result.blast_radius?.affected_papers],
                  ["Confirmed Affected", result.blast_radius?.confirmed_affected_papers],
                  ["Attribution", result.attribution?.verdict],
                  ["Uncertainty", result.attribution?.uncertainty],
                ].map(([label, value]) => (
                  <div
                    key={label}
                    className="bg-slate-950 rounded-lg p-4"
                  >
                    <p className="text-slate-400">{label}</p>
                    <p className="text-xl text-cyan-400 font-bold">
                      {value ?? "—"}
                    </p>
                  </div>
                ))}
              </div>
            )}

            <p className="text-slate-400 text-sm">
              Source attribution is evidence for investigation,
              not proof of individual guilt.
            </p>
          </section>

          <section className={card}>
            <h2 className="text-xl font-bold mb-4">
              Phoenix Recovery
            </h2>

            <p className="text-yellow-400 font-bold">
              {result?.recovery_authorized === true
                ? "Recovery authorization reported"
                : "Recovery not authorized"}
            </p>

            <p className="text-slate-400 mt-2">
              Recovery execution and secure revision activation
              require a verified backend endpoint.
            </p>
          </section>

          <section className={`${card} space-y-4`}>
            <h2 className="text-xl font-bold">
              Ghost Witness — Independent Audit
            </h2>

            <div className="flex flex-wrap gap-3">
              <button
                className={button}
                disabled={busy}
                onClick={loadAudit}
              >
                Load Audit Timeline
              </button>

              <button
                className={button}
                disabled={busy}
                onClick={verifyAudit}
              >
                Verify Integrity
              </button>
            </div>

            {audit && (
              <div>
                <p>Records: {audit.total_database_events}</p>
                <p>Verified: {audit.verified_events}</p>
                <p>Unverified: {audit.unverified_events}</p>
                <p>Status: {audit.audit_status}</p>

                {audit.timeline?.map((event) => (
                  <div
                    key={event.event_id}
                    className="border-t border-slate-700 p-3"
                  >
                    {event.sequence}. {event.event_type} —{" "}
                    {event.integrity_status}
                  </div>
                ))}
              </div>
            )}

            {verification && (
              <pre className="overflow-auto bg-slate-950 p-4 rounded-lg">
                {JSON.stringify(verification, null, 2)}
              </pre>
            )}
          </section>
        </>
      )}

      {busy && (
        <p className="text-cyan-400">
          Processing request...
        </p>
      )}
    </div>
  );
}