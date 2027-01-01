import { BrainCircuit } from "lucide-react";

type Decision = {
  tick: number;
  reviewed?: number;
  name: string;
  action: string;
  reason: string;
  source: "LLM" | "Rules fallback";
  tokens: number | null;
  ms: number;
  outcome: string;
};
export type Inference = {
  model: string;
  calls: number;
  limit: number;
  accepted: number;
  invalid: number;
  tokens: number;
  unreported: number;
  fallbacks: number;
  blocked: string;
  latency_ms: number;
  records: Decision[];
};

export function ModelPanel({
  data,
  running,
  focus,
}: {
  data: Inference;
  running: boolean;
  focus: string;
}) {
  const rows = data.records.slice().reverse();
  const current = rows.find((row) => row.name === focus);
  return (
    <section className="modelPanel" aria-label="Model decisions">
      <div className="modelHead">
        <BrainCircuit size={19} />
        <b>LOCAL MODEL</b>
        <span>{data.model}</span>
        <span className="budget">
          {data.calls} / {data.limit} requests
        </span>
      </div>
      <div className="modelNumbers">
        <span>
          Valid choices <b>{data.accepted}</b>
        </span>
        <span>
          Rules fallbacks <b>{data.fallbacks}</b>
        </span>
        <span>
          Invalid <b>{data.invalid}</b>
        </span>
        <span>
          Reported tokens <b>{data.tokens}</b>
        </span>
        <span>
          Decision time <b>{(data.latency_ms / 1000).toFixed(1)}s</b>
        </span>
      </div>
      {data.blocked ? (
        <div className="modelWarn">
          {data.blocked} · Rules will handle remaining decisions. Restart to
          retry.
        </div>
      ) : data.calls >= data.limit ? (
        <div className="modelWarn">
          Request budget reached · Remaining choices use Rules.
        </div>
      ) : null}
      {current ? (
        <div className="modelChoice">
          <div>
            <strong>{current.name}</strong> · {current.source} · Tick{" "}
            {current.tick}
            {current.reviewed && " → " + current.reviewed} · {current.ms} ms
          </div>
          Choice · <b>{current.action}</b>
          <br /> Engine · {current.outcome}
          <div>
            {current.source === "LLM" ? "Model explanation" : "Fallback reason"}{" "}
            · {current.reason}
          </div>
        </div>
      ) : (
        <div>
          {rows.length
            ? "No recent decision for " + focus + "."
            : running
              ? "Waiting for the first local decisions…"
              : "Start or step to request a decision. If the model is unavailable, Rules takes over."}
        </div>
      )}
      <details>
        <summary>Recent decisions · {rows.length}</summary>
        <div className="modelRows">
          {rows.map((row) => (
            <p key={row.name + row.tick}>
              <b>
                +{row.tick}m{row.reviewed && " → " + row.reviewed + "m"} ·{" "}
                {row.name} · {row.source}
              </b>{" "}
              · {row.ms} ms{" "}
              {row.tokens !== null && " · " + row.tokens + " tokens"}
              <br />
              {row.action} → {row.outcome}
              <br />
              {row.reason}
            </p>
          ))}
        </div>
      </details>
      {!!data.unreported && (
        <div>Usage missing for {data.unreported} requests.</div>
      )}
    </section>
  );
}
