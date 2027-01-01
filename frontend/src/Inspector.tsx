import { Activity, HeartHandshake } from "lucide-react";
import type { Agent } from "./main";
import "./inspector.css";

export function Inspector({
  agent: a,
  online,
  send,
}: {
  agent: Agent;
  online: boolean;
  send: (s: string) => void;
}) {
  const current = a.dead
    ? "Dead"
    : a.thinking ||
      (a.health.incapacitated
        ? "Incapacitated"
        : a.sleep.asleep
          ? "Sleeping"
          : a.energy.resting
            ? "Resting"
            : a.destination
              ? "Walking"
              : "Idle");
  return (
    <section className="inspector" aria-label={a.name + " inspector"}>
      <header>
        <h2>
          <Activity size={17} />
          {a.name} · Inspector
        </h2>
        <label>
          Controller{" "}
          <select
            disabled={!online}
            value={a.policy}
            onChange={(e) => send("policy:" + a.id + "," + e.target.value)}
          >
            {["Patrol", "Random", "Rules", "LLM"].map((name) => (
              <option key={name}>{name}</option>
            ))}
          </select>
        </label>
      </header>
      <div className="decision">
        <b>{current}</b>
        {a.fallback && (
          <strong className="needWarning">Rules fallback · {a.fallback}</strong>
        )}
        {a.goal && <span>Objective · {a.goal}</span>}
        <span>Last decision · {a.decision}</span>
      </div>
      <div className="vitals">
        {[
          ["Health", a.health.hp],
          ["Energy", a.energy.level],
          ["Hunger", a.needs.hunger],
          ["Thirst", a.needs.thirst],
          ["Sleep debt", Math.round((100 * a.sleep.debt) / a.sleep.maximum)],
        ].map(([name, n]) => (
          <span key={name}>
            {name} <b>{n}%</b>
          </span>
        ))}
      </div>
      <div className="gear">
        Equipped · Backpack / {a.inventory.items.ration.count} rations ·{" "}
        {a.inventory.items.water.count} water
      </div>
      {!a.dead && (
        <div className="fieldActions">
          <span>At current tile</span>
          <button
            disabled={!online || a.health.incapacitated}
            onClick={() => send("gather:" + a.id)}
          >
            Gather ration
          </button>
          <button
            disabled={!online || a.health.incapacitated}
            onClick={() => send("bank:" + a.id)}
          >
            Drink at bank
          </button>
        </div>
      )}
      {a.vision.distress.map((c) => (
        <div className="assist" key={c.id}>
          <HeartHandshake size={16} />
          {c.name} needs help{!c.adjacent && " · Move beside them first"}
          {c.items.map((kind) => (
            <button
              key={kind}
              disabled={
                !online ||
                !c.adjacent ||
                a.energy.resting ||
                !a.inventory.items[kind].count
              }
              onClick={() => send("assist:" + a.id + "," + c.id + "," + kind)}
            >
              Give {kind}
            </button>
          ))}
        </div>
      ))}
      {a.journal && (
        <details className="journal">
          <summary>
            Field journal · {a.journal.notes.length} locations ·{" "}
            {a.journal.messages.length} messages
          </summary>
          <div className="journalBody">
            <div>
              <b>Remembered locations</b>
              {a.journal.notes.length === 0 && <p>No observations yet.</p>}
              {a.journal.notes.map((n) => (
                <p key={n.kind + n.point.x + "," + n.point.y}>
                  {n.kind} · {n.point.x}, {n.point.y} · T{n.tick} · {n.source}
                </p>
              ))}
            </div>
            <div>
              <b>Nearby messages</b>
              {a.journal.messages.length === 0 && <p>No reports yet.</p>}
              {a.journal.messages
                .slice()
                .reverse()
                .map((m, i) => (
                  <p key={i}>{m}</p>
                ))}
              <b>Trust gained from aid</b>
              {Object.entries(a.journal.trust).map(([who, n]) => (
                <p key={who}>
                  {who} +{n}
                </p>
              ))}
              {!Object.keys(a.journal.trust).length && (
                <p>No aid received yet.</p>
              )}
            </div>
          </div>
        </details>
      )}
      <details>
        <summary>Personality · 10 traits</summary>
        <div className="traits">
          {Object.entries(a.personality).map(([key, n]) => (
            <div key={key}>
              {key}
              <span>
                <i style={{ width: n * 10 + "%" }} />
              </span>
              <b>{n}</b>
            </div>
          ))}
        </div>
      </details>
      <footer>
        <span>
          {a.policy === "LLM"
            ? "Chooses from visible actions using the local model"
            : a.policy === "Rules"
              ? "Prioritizes needs and weighs rescue costs"
              : a.policy === "Random"
                ? "Samples local actions"
                : "Explores near home"}
          . Changes apply at the next decision.
        </span>
        <a href="/?rescue=1" target="_blank" rel="noreferrer">
          Open rescue trial ↗
        </a>
      </footer>
    </section>
  );
}
