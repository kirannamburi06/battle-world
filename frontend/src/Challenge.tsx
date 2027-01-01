import { ModelPanel, type Inference } from "./ModelPanel";
import { useEffect, useRef, useState } from "react";
import {
  MountainSnow,
  Play,
  Pause,
  RotateCcw,
  StepForward,
  Droplets,
  HeartHandshake,
  Package,
  Scan,
  Eye,
} from "lucide-react";
import { Atlas, type Meta } from "./island";
import type { Agent } from "./main";
import type { Position } from "./coordinates";
import { mountWorld } from "./terrain";
import "./challenge.css";

type Trial = Meta & {
  inference?: Inference;
  tick: number;
  minutes: number;
  running: boolean;
  speed: number;
  agents: (Agent & { dead: boolean })[];
  food: Position[];
  events: { tick: number; message: string }[];
  survival: {
    duration: number;
    finished: boolean;
    alive: number;
    active: number;
    hp: number;
    drinks: number;
    gathered: number;
    aid: number;
  };
};

export function Challenge({
  policy,
  colors,
}: {
  policy: string;
  colors: string[];
}) {
  const host = useRef<HTMLDivElement>(null),
    game = useRef<ReturnType<typeof mountWorld> | null>(null),
    socket = useRef<WebSocket | null>(null);
  const [frame, setFrame] = useState<Trial>(),
    [error, fail] = useState(""),
    [focus, pick] = useState(1),
    [overview, wide] = useState(false),
    [vision, show] = useState(false);
  const summary = frame?.survival;
  useEffect(() => {
    const abort = new AbortController();
    async function init() {
      const res = await fetch("/api/map/731", { signal: abort.signal });
      if (!res.ok) throw Error();
      const bytes = new Uint8Array(await res.arrayBuffer());
      if (abort.signal.aborted) return;
      const ws = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/ws?survival=" +
          policy,
      );
      socket.current = ws;
      ws.onmessage = (e) => {
        if (abort.signal.aborted) return;
        const data: Trial = JSON.parse(e.data);
        if (!game.current)
          game.current = mountWorld(
            host.current!,
            colors,
            new Atlas(bytes, data),
          );
        game.current.update(data);
        setFrame(data);
      };
      ws.onclose = () => {
        if (!abort.signal.aborted) fail("Disconnected. Reload to reconnect.");
      };
    }
    init().catch(() => {
      if (!abort.signal.aborted) fail("Map unavailable. Reload to retry.");
    });
    return () => {
      abort.abort();
      socket.current?.close();
      game.current?.destroy();
      game.current = null;
    };
  }, [colors, policy]);
  useEffect(() => {
    game.current?.view(
      focus,
      overview ? 0.85 : 1.45,
      [0, 0],
      overview ? 0 : -1.1,
      !overview,
      vision,
      false,
    );
  }, [focus, overview, vision, !!frame]);
  function send(action: string) {
    if (socket.current?.readyState === WebSocket.OPEN)
      socket.current.send(action);
  }
  const done = summary?.finished;
  function select(i: number) {
    pick(i);
    wide(false);
  }
  return (
    <div className="challenge">
      <header>
        <div className="brand">
          <MountainSnow size={34} />
          BATTLE <span>WORLD</span>
        </div>
        <div className="status">SURVIVAL TRIAL · SEED 731</div>
        <nav>
          {["Rules", "Random", "LLM"].map((p) => (
            <a
              key={p}
              aria-current={p === policy ? "page" : undefined}
              href={"?survival=" + p}
            >
              {p}
            </a>
          ))}
          <a href="/">Sandbox ↗</a>
        </nav>
      </header>
      <main>
        <section>
          <div className="mission">
            <div>
              <h1>Last Water</h1>
              <p>
                {!frame?.tick
                  ? "Atlas is down. Nova has the last bottle. Can all six survive 90 minutes?"
                  : done
                    ? "Trial complete. Switch policies to compare the same starting conditions."
                    : "No supply refills. Follow the survivors as they find water, food and help."}
              </p>
            </div>
            <button
              className="primary"
              disabled={!frame || !!error}
              onClick={() => {
                if (done) {
                  send("reset");
                  select(1);
                }
                send("toggle");
              }}
            >
              {frame?.running ? <Pause /> : <Play />}
              {done
                ? "Run again"
                : frame?.running
                  ? "Pause"
                  : frame?.tick
                    ? "Resume"
                    : "Start trial"}
            </button>
          </div>
          {policy === "LLM" && (
            <div className="modelHint">
              {frame?.running
                ? "Running local decisions · Each tick can take up to 15 seconds."
                : "Local LLM · Select a survivor to inspect its latest decision below the map."}
            </div>
          )}
          <div className="map">
            <div className="layer">
              <div ref={host} className="land" />
              {frame?.agents.map((a, i) => (
                <button
                  className={"marker " + (i === focus ? "chosen" : "")}
                  key={a.id}
                  data-down={a.health.incapacitated}
                  style={{ color: colors[i] }}
                  onClick={() => select(i)}
                >
                  <strong>{a.name}</strong>
                </button>
              ))}
            </div>
            <div className="location">
              {policy} ·{" "}
              {done ? "COMPLETE" : frame?.running ? "LIVE" : "PAUSED"}
            </div>
            <div className="live">
              TICK {frame?.tick ?? 0} / {summary?.duration ?? 90}
            </div>
            {(!frame || error) && (
              <div className="loading">{error || "Generating Pinefall…"}</div>
            )}
            <div className="zoom">
              <button title="Toggle overview" onClick={() => wide(!overview)}>
                <Scan />
              </button>
              <button
                title="Highlight sight"
                aria-pressed={vision}
                onClick={() => show(!vision)}
              >
                <Eye />
              </button>
            </div>
          </div>
          <div className="scrub">
            <progress value={frame?.tick ?? 0} max={summary?.duration ?? 90} />
            <fieldset disabled={!frame || !!error}>
              <button
                title="Restart trial"
                onClick={() => {
                  send("reset");
                  select(1);
                }}
              >
                <RotateCcw />
              </button>
              <button
                title="Step one minute"
                disabled={done}
                onClick={() => send("step")}
              >
                <StepForward />
              </button>
              {[1, 2, 4].map((s) => (
                <button
                  key={s}
                  className={s === frame?.speed ? "active" : ""}
                  onClick={() => send(String(s))}
                >
                  {s}×
                </button>
              ))}
            </fieldset>
          </div>
          {frame?.inference && (
            <ModelPanel
              data={frame.inference}
              running={frame.running}
              focus={frame.agents[focus].name}
            />
          )}
          {summary && (
            <div className="metrics">
              <span>
                <Droplets />
                River drinks <b>{summary.drinks}</b>
              </span>
              <span>
                <Package />
                Rations found <b>{summary.gathered}</b>
              </span>
              <span>
                <HeartHandshake />
                Aid given <b>{summary.aid}</b>
              </span>
            </div>
          )}
        </section>
        <div className="board">
          <h2>
            Survivors <small>{summary?.alive ?? 6} / 6 ALIVE</small>
          </h2>
          {frame?.agents.map((a, i) => (
            <button
              className="crew"
              key={a.id}
              aria-pressed={i === focus}
              onClick={() => select(i)}
            >
              <b style={{ color: colors[i] }}>{a.name}</b>
              <span>
                {a.dead
                  ? "Dead"
                  : a.health.incapacitated
                    ? "Down"
                    : a.health.hp + " HP"}
              </span>
              <div>{a.task}</div>
              <div>
                Thirst {a.needs.thirst}% · Hunger {a.needs.hunger}%
              </div>
            </button>
          ))}
          <div className="outcome">
            {done ? (
              <>
                <h2>Trial complete</h2>
                <p>
                  {summary.alive} alive · {summary.active} mobile · {summary.hp}
                  /600 HP
                </p>
                <a
                  href={
                    "?survival=" + (policy === "Rules" ? "Random" : "Rules")
                  }
                >
                  Try {policy === "Rules" ? "Random" : "Rules"} on the same seed
                  →
                </a>
              </>
            ) : (
              <>
                Select a survivor to follow. Gold crates contain one ration
                each. Zero HP is permanent in this trial.
              </>
            )}
          </div>
          <h2>Field log</h2>
          <div className="history">
            {frame?.events
              .slice()
              .reverse()
              .map((e, i) => (
                <div key={i}>
                  <b>+{e.tick}m</b> {e.message}
                </div>
              ))}
            {!frame?.events.length && "Waiting for the first action…"}
          </div>
        </div>
      </main>
    </div>
  );
}
