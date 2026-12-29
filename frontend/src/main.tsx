import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  RotateCw,
  Pause,
  Play,
  StepForward,
  RotateCcw,
  Plus,
  Minus,
  Scan,
  Users,
  Radio,
  Sun,
  MapPin,
  ChevronRight,
  Activity,
  MountainSnow,
  Footprints,
} from "lucide-react";
import "@fontsource/barlow-condensed/700.css";
import "@fontsource/ibm-plex-mono/500.css";
import { mountWorld } from "./terrain";
import "./style.css";

type Agent = { name: string; x: number; y: number; task: string };
import type { Grid, Position } from "./coordinates";
type Frame = {
  world: Grid;
  agents: Agent[];
  tick: number;
  speed: number;
  running: boolean;
};
const colors = [
  "#ffc358",
  "#6fe2c5",
  "#bca4ff",
  "#ff8871",
  "#76caff",
  "#c3e47c",
];
function Sprite({ index: i }: { index: number }) {
  const skin = [
    "#ce8054",
    "#ac6145",
    "#f4b67c",
    "#905438",
    "#e29b6b",
    "#b6794c",
  ][i];
  const hair = [
    "#693b27",
    "#3d2830",
    "#c3c8ce",
    "#231c2f",
    "#bc5227",
    "#4e3929",
  ][i];
  return (
    <svg
      width="40"
      height="48"
      viewBox="0 0 16 20"
      shapeRendering="crispEdges"
      aria-hidden="true"
    >
      <path
        fill="#281e21"
        d="M4 0h8v1h2v2h1v7h-2v1h2v2h1v4h-3v3H9v-3H7v3H3v-3H0v-5h2v-2H1V3h1V1h2z"
      />
      <path fill={hair} d="M4 1h8v1h1v2h1v5H2V3h2z" />
      <path fill={skin} d="M4 5h9v5H5V9H3V7h1z" />
      <path fill="#311f21" d="M6 6h1v2H6zm5 0h1v2h-1z" />
      <path
        fill={colors[i]}
        d="M3 3h10v2H3zm0 7h10v2H3zm-1 2h2v2H2zm10 0h2v2h-2z"
      />
      <path fill="#515055" d="M5 12h6v4H5zm-1 5h2v2H4zm6 0h2v2h-2z" />
      <path fill="#efc381" d="M5 14h6v1H5zM1 14h2v2H1zm12 0h2v2h-2z" />
      {i % 2 === 1 && <path fill={hair} d="M1 2h3v7H0V4h1zm3-1h7v3H4z" />}
    </svg>
  );
}
function App() {
  const [frame, setFrame] = useState<Frame>(),
    [online, connect] = useState(false);
  const [selected, pick] = useState(0),
    [zoom, scale] = useState(1),
    [offset, move] = useState([0, 0]);
  const [pin, setPin] = useState<Position | "outside" | null>(null);
  const press = useRef<number[]>([]);
  const [angle, turn] = useState(0);
  const world = useRef<ReturnType<typeof mountWorld> | null>(null);
  useEffect(
    () => world.current?.view(selected, zoom, offset, angle),
    [selected, zoom, offset, angle],
  );
  const [log, record] = useState<string[]>([]);
  const socket = useRef<WebSocket | null>(null),
    host = useRef<HTMLDivElement>(null),
    drag = useRef<number[]>([]);
  useEffect(() => {
    const game = (world.current = mountWorld(host.current!, colors));
    let done = false,
      timer = 0;
    function open() {
      const ws = new WebSocket("ws://" + location.host + "/ws");
      socket.current = ws;
      ws.onmessage = (e) => {
        const f: Frame = JSON.parse(e.data);
        if (!f.world) return;
        game.update(f);
        setFrame(f);
        connect(true);
        if (f.tick === 0) record(["Six survivors entered Pinefall Valley"]);
        else if (f.tick % 6 === 0) {
          const a = f.agents[Math.floor(f.tick / 6) % 6];
          const message = a.name + " reached " + a.x + ", " + a.y;
          record((old) =>
            old[0] === message ? old : [message, ...old].slice(0, 3),
          );
        }
      };
      ws.onclose = () => {
        connect(false);
        if (!done) timer = window.setTimeout(open, 1800);
      };
    }
    open();
    return () => {
      done = true;
      clearTimeout(timer);
      socket.current?.close();
      game.destroy();
    };
  }, []);
  function send(cmd: string) {
    if (online) socket.current?.send(cmd);
  }
  function resize(z: number) {
    scale(Math.min(3, Math.max(1, z)));
    move([0, 0]);
  }
  const tick = frame?.tick ?? 0,
    minutes = 480 + tick;
  const time = [Math.floor(minutes / 60) % 24, minutes % 60]
    .map((v) => String(v).padStart(2, "0"))
    .join(":");
  function select(i: number) {
    pick(i);
    resize(1);
    turn(0);
  }
  return (
    <>
      <header>
        <div className="brand">
          <MountainSnow size={34} />
          BATTLE <span>WORLD</span>
        </div>
        <div className="status">
          <i style={{ background: online ? "#75e1b3" : "#ff906e" }} />
          {online ? "CONNECTED" : "CONNECTING"}
        </div>
        <div className="clock">
          <Sun size={19} /> DAY{" "}
          {String(Math.floor(minutes / 1440) + 1).padStart(2, "0")}{" "}
          <b>{time}</b>
        </div>
        <fieldset disabled={!online}>
          <button
            className="primary"
            title={frame?.running ? "Pause" : "Play"}
            onClick={() => send("toggle")}
          >
            {frame?.running ? <Pause /> : <Play />}
          </button>
          <button
            title="Advance one tick and pause"
            onClick={() => send("step")}
          >
            <StepForward />
          </button>
          <button
            title="Restart preview"
            onClick={() => {
              send("reset");
              setPin(null);
              world.current?.clearPin();
              resize(1);
              pick(0);
              turn(0);
            }}
          >
            <RotateCcw />
          </button>
          {[1, 2, 4].map((s) => (
            <button
              className={frame?.speed === s ? "active" : ""}
              key={s}
              onClick={() => send(String(s))}
            >
              {s}×
            </button>
          ))}
        </fieldset>
      </header>
      <main>
        <section>
          <div
            className="map"
            onPointerDown={(e) => {
              press.current =
                (e.target as Element).tagName === "CANVAS"
                  ? [e.clientX, e.clientY]
                  : [];
              if (zoom > 1 && !(e.target as Element).closest("button")) {
                e.currentTarget.setPointerCapture(e.pointerId);
                drag.current = [e.clientX - offset[0], e.clientY - offset[1]];
              }
            }}
            onPointerUp={(e) => {
              if (
                press.current.length &&
                Math.hypot(
                  e.clientX - press.current[0],
                  e.clientY - press.current[1],
                ) < 5 &&
                frame
              ) {
                setPin(
                  world.current!.inspect(e.clientX, e.clientY, frame.world),
                );
              }
              press.current = [];
            }}
            onPointerMove={(e) => {
              if (!e.currentTarget.hasPointerCapture(e.pointerId)) return;
              const limit = (v: number, n: number) =>
                Math.min(n, Math.max(-n, v));
              move([
                limit(
                  e.clientX - drag.current[0],
                  (e.currentTarget.clientWidth * (zoom - 1)) / 2,
                ),
                limit(
                  e.clientY - drag.current[1],
                  (e.currentTarget.clientHeight * (zoom - 1)) / 2,
                ),
              ]);
            }}
            style={{
              touchAction: zoom > 1 ? "none" : "pan-y",
              cursor: zoom > 1 ? "grab" : "crosshair",
            }}
          >
            <div className="layer" data-zoom={zoom} data-angle={angle}>
              <div ref={host} className="land" />
              {frame?.agents.map((a, i) => (
                <button
                  key={a.name}
                  title={"Locate " + a.name}
                  onClick={() => pick(i)}
                  className={"marker " + (selected === i ? "chosen" : "")}
                  style={{
                    color: colors[i],
                  }}
                >
                  <strong>{a.name}</strong>
                </button>
              ))}
            </div>
            <div className="location">
              <MapPin size={16} /> PINEFALL VALLEY
            </div>
            <div className="live">
              {!online ? "OFFLINE" : frame?.running ? "▶ LIVE" : "Ⅱ PAUSED"} ·
              TICK {tick}
            </div>
            <div className="zoom">
              <button
                title="Zoom in"
                disabled={zoom >= 3}
                onClick={() => resize(zoom + 0.5)}
              >
                <Plus />
              </button>
              <button
                title="Zoom out"
                disabled={zoom <= 1}
                onClick={() => resize(zoom - 0.5)}
              >
                <Minus />
              </button>
              <button title="Orbit left" onClick={() => turn(angle - 0.22)}>
                <RotateCcw />
              </button>
              <button title="Orbit right" onClick={() => turn(angle + 0.22)}>
                <RotateCw />
              </button>
              <button
                title="Fit map"
                onClick={() => {
                  resize(1);
                  turn(0);
                }}
              >
                <Scan />
              </button>
            </div>
          </div>
          {frame && (
            <div className="coordinates">
              <span>
                <MapPin size={16} /> {frame.world.width} × {frame.world.height}
              </span>
              <output>
                {!pin
                  ? "Click the ground to inspect coordinates"
                  : pin === "outside"
                    ? "Outside the world"
                    : `X ${pin.x} · Y ${pin.y}`}
              </output>
              {pin && (
                <button
                  onClick={() => {
                    setPin(null);
                    world.current?.clearPin();
                  }}
                >
                  Clear
                </button>
              )}
            </div>
          )}
          <div className="feed">
            <h2>
              <Radio /> WORLD EVENTS
            </h2>
            {log.map((line, i) => (
              <div key={i}>
                <Footprints size={14} />
                {line}
              </div>
            ))}
          </div>
        </section>
        <aside>
          <h2>
            <Users /> SURVIVORS <small>{frame?.agents.length ?? 0} / 6</small>
          </h2>
          {frame?.agents.map((a, i) => (
            <button
              className={"row " + (i === selected ? "selected" : "")}
              key={a.name}
              aria-pressed={i === selected}
              onClick={() => select(i)}
            >
              <div className="icon" style={{ background: colors[i] + "20" }}>
                <Sprite index={i} />
              </div>
              <div>
                <h3>{a.name}</h3>
                <div>{a.task}</div>
              </div>
              <ChevronRight size={16} color={colors[i]} />
              {i === selected && (
                <div className="detail">
                  <Activity size={15} /> POSITION{" "}
                  <b>
                    X {a.x} · Y {a.y}
                  </b>
                </div>
              )}
            </button>
          ))}
          <footer>PREVIEW · SCRIPTED PATROLS</footer>
        </aside>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
