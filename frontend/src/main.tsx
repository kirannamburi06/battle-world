import { ModelPanel, type Inference } from "./ModelPanel";
import { Challenge } from "./Challenge";
import { inSight } from "./fog";
import { Inspector } from "./Inspector";
import type { Vision } from "./vision";
import { SkillPanel, type Skills } from "./Skills";
import { Backpack, type Inventory } from "./Backpack";
import { Fragment, useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Eye,
  CloudFog,
  Maximize,
  Minimize,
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
  Moon,
  MapPin,
  ChevronRight,
  Activity,
  MountainSnow,
  Footprints,
  Zap,
  Droplets,
  Utensils,
} from "lucide-react";
import "@fontsource/barlow-condensed/700.css";
import "@fontsource/ibm-plex-mono/500.css";
import { mountWorld } from "./terrain";
import "./style.css";

export type Agent = {
  dead: boolean;
  thinking: string;
  goal: string;
  journal: {
    notes: { point: Position; tick: number; kind: string; source: string }[];
    messages: string[];
    trust: Record<string, number>;
  };
  fallback: string;
  policy: string;
  decision: string;
  gesture: string;
  sequence: number;
  vision: Vision;
  inventory: Inventory;
  skills: Skills;
  sleep: { debt: number; maximum: number; asleep: boolean };
  energy: { level: number; resting: boolean; speed: number };
  needs: { hunger: number; thirst: number; damage: number };
  health: {
    hp: number;
    maximum: number;
    cooldown: number;
    incapacitated: boolean;
  };
  id: string;
  physical: { strength: number; agility: number; endurance: number };
  personality: Record<string, number>;
  controller: string;
  destination: Position | null;
  motion: Position[];
  name: string;
  x: number;
  y: number;
  task: string;
};
import type { Grid, Position } from "./coordinates";
import { Atlas, type Meta } from "./island";
import { toScene } from "./coordinates";
type Frame = Meta & {
  permanent_death: boolean;
  inference: Inference | null;
  relaxed: boolean;
  auto_supply: boolean;
  minutes: number;
  notice: string;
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

const trial = new URLSearchParams(location.search).get("rescue") === "1";
function App() {
  const [seed, setSeed] = useState(731);
  const mode = new URLSearchParams(location.search).get("survival");
  if (mode === "Rules" || mode === "Random" || mode === "LLM")
    return <Challenge policy={mode} colors={colors} />;
  return <Session key={seed} seed={seed} regenerate={setSeed} />;
}
function Session({
  seed,
  regenerate,
}: {
  seed: number;
  regenerate: (s: number) => void;
}) {
  const [atlas, setAtlas] = useState<Atlas>();
  const [problem, fail] = useState("");
  const [cinema, setCinema] = useState(false);
  const [expanded, expand] = useState(false);
  const [showVision, setVision] = useState(false);
  const [fogMode, setFogMode] = useState(false);
  const [follow, track] = useState(trial);
  const [draft, setDraft] = useState(String(seed));
  const [frame, setFrame] = useState<Frame>(),
    [online, connect] = useState(false);
  const [selectedId, pick] = useState<string | undefined>(
    trial ? "BW-002" : undefined,
  );
  const selected = Math.max(
      0,
      frame?.agents.findIndex((a) => a.id === selectedId) ?? 0,
    ),
    [zoom, scale] = useState(trial ? 2 : 1),
    [offset, move] = useState([0, 0]);
  const [pin, setPin] = useState<Position | "outside" | null>(null);
  const press = useRef<number[]>([]);
  const [angle, turn] = useState(0);
  const world = useRef<ReturnType<typeof mountWorld> | null>(null);
  useEffect(
    () =>
      world.current?.view(
        selected,
        zoom,
        offset,
        angle,
        follow,
        showVision && !cinema,
        fogMode,
      ),
    [selected, zoom, offset, angle, atlas, follow, showVision, fogMode, cinema],
  );
  const [log, record] = useState<string[]>([]);
  const selections = useRef(new Map<string, string>());
  const socket = useRef<WebSocket | null>(null),
    host = useRef<HTMLDivElement>(null),
    drag = useRef<number[]>([]);
  useEffect(() => {
    const abort = new AbortController();
    let done = false,
      timer = 0;
    let bytes: Uint8Array;
    let game: ReturnType<typeof mountWorld> | undefined;
    async function init() {
      try {
        const res = await fetch("/api/map/" + seed, { signal: abort.signal });
        if (!res.ok) throw new Error("World generation failed");
        bytes = new Uint8Array(await res.arrayBuffer());
        if (!done) open();
      } catch {
        if (!done) fail("Could not load terrain. Refresh to retry.");
      }
    }
    function open() {
      const ws = new WebSocket(
        (location.protocol === "https:" ? "wss://" : "ws://") +
          location.host +
          "/ws?seed=" +
          seed +
          (trial ? "&rescue=true" : ""),
      );
      socket.current = ws;
      ws.onopen = () => {
        if (done) return;
        for (const choice of selections.current.values()) ws.send(choice);
        if (selections.current.size)
          record(["Reconnected · New world with your controller selections"]);
      };
      let previous: Frame | undefined;
      ws.onmessage = (e) => {
        if (done) return;
        const f: Frame = JSON.parse(e.data);
        if (!game) {
          const data = new Atlas(bytes, f);
          game = world.current = mountWorld(host.current!, colors, data);
          setAtlas(data);
        }
        const promotions: string[] = [];
        if (previous && f.tick > previous.tick) {
          for (const a of f.agents) {
            const before = previous.agents.find((old) => old.id === a.id);
            for (const key of ["navigation", "hauling"] as const) {
              const level = a.skills[key].level;
              if (before && level > before.skills[key].level)
                promotions.push(
                  a.name +
                    " · " +
                    (key === "navigation" ? "Navigation" : "Hauling") +
                    " level " +
                    level,
                );
            }
          }
        }
        previous = f;
        if (promotions.length)
          record((old) => [...promotions, ...old].slice(0, 3));
        game.update(f);
        setFrame(f);
        connect(true);
        if (f.notice)
          record((old) =>
            old[0] === f.notice ? old : [f.notice, ...old].slice(0, 3),
          );
        else if (f.tick === 0)
          record(["Six survivors entered Pinefall · Seed " + seed]);
        else if (!promotions.length && f.tick % 6 === 0) {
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
    init();
    return () => {
      done = true;
      abort.abort();
      clearTimeout(timer);
      socket.current?.close();
      game?.destroy();
    };
  }, [seed]);
  function send(cmd: string) {
    if (cmd === "reset") selections.current.clear();
    if (cmd.startsWith("policy:"))
      selections.current.set(cmd.split(",")[0], cmd);
    if (socket.current?.readyState === WebSocket.OPEN) socket.current.send(cmd);
  }
  function resize(z: number) {
    scale(Math.min(3, Math.max(0.25, z)));
  }
  const tick = frame?.tick ?? 0,
    minutes = frame?.minutes ?? 480;
  const time = [Math.floor(minutes / 60) % 24, minutes % 60]
    .map((v) => String(v).padStart(2, "0"))
    .join(":");
  const focused = frame?.agents[selected];
  const nearest = atlas?.meta.sites.find(
    (p) =>
      Math.hypot(p.x - 256 - offset[0] * 8, p.y - 256 - offset[1] * 8) < 38,
  );
  const obscured =
    fogMode && pin && (pin === "outside" || !focused || !inSight(focused, pin));
  const tile =
    atlas && pin && pin !== "outside" && !obscured ? atlas.tile(pin) : null;
  useEffect(() => {
    if (obscured && pin !== "outside") setPin("outside");
  }, [obscured, pin]);
  const focus = (p: Position) => {
    if (!atlas) return;
    const q = toScene(p, atlas.meta.world);
    move([q.x, q.z]);
  };
  function select(i: number) {
    pick(frame?.agents[i].id);
    track(true);
    if (frame) focus(frame.agents[i]);
    resize(1.5);
  }
  function home() {
    if (fogMode) {
      select(selected);
      turn(0);
      return;
    }
    track(false);
    resize(1);
    turn(0);
    move([0, 0]);
    expand(false);
  }
  function shift(origin: number[], dx: number, dy: number) {
    const clamp = (n: number) => Math.max(-31.9, Math.min(31.8, n));
    track(false);
    move([
      clamp(origin[0] + dx * Math.cos(angle) + dy * Math.sin(angle)),
      clamp(origin[1] - dx * Math.sin(angle) + dy * Math.cos(angle)),
    ]);
  }
  useEffect(() => {
    if (follow && focused) focus(focused);
  }, [follow, focused, atlas]);
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      if (
        e.target instanceof HTMLInputElement ||
        e.altKey ||
        e.ctrlKey ||
        e.metaKey
      )
        return;
      const keys: Record<string, number[]> = {
        w: [0, -1],
        a: [-1, 0],
        s: [0, 1],
        d: [1, 0],
      };
      const delta = keys[e.key.toLowerCase()];
      if (delta)
        shift(offset, (delta[0] * 0.55) / zoom, (delta[1] * 0.55) / zoom);
      if (e.key.toLowerCase() === "h" && !e.repeat) setCinema((v) => !v);
      if (e.key === "Escape") {
        expand(false);
        setCinema(false);
      }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [offset, angle, zoom]);
  useEffect(() => {
    const el = host.current!;
    const wheel = (e: WheelEvent) => {
      e.preventDefault();
      resize(zoom + (e.deltaY > 0 ? -0.25 : 0.25));
    };
    el.addEventListener("wheel", wheel, { passive: false });
    return () => el.removeEventListener("wheel", wheel);
  }, [zoom]);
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
        <a
          className="trialLink"
          href="/?survival=Rules"
          target="_blank"
          rel="noreferrer"
        >
          Survival trial ↗
        </a>
        <div className="clock">
          {minutes % 1440 >= 360 && minutes % 1440 < 1080 ? (
            <Sun size={19} />
          ) : (
            <Moon size={19} />
          )}{" "}
          DAY {String(Math.floor(minutes / 1440) + 1).padStart(2, "0")}{" "}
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
              home();
              setPin(null);
              world.current?.clearPin();
              resize(1);
              pick(undefined);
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
          <button
            title="Advance lighting by six hours"
            onClick={() => send("clock")}
          >
            +6h
          </button>
        </fieldset>
      </header>
      <main>
        <section>
          <div
            className={cinema ? "map cinema" : "map"}
            onPointerDown={(e) => {
              press.current =
                (e.target as Element).tagName === "CANVAS"
                  ? [e.clientX, e.clientY]
                  : [];
              if (press.current.length) {
                e.currentTarget.setPointerCapture(e.pointerId);
                drag.current = offset;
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
              if (!press.current.length) return;
              const factor = 8 / e.currentTarget.clientHeight / zoom;
              const dx = press.current[0] - e.clientX,
                dy = press.current[1] - e.clientY;
              if (Math.hypot(dx, dy) > 4)
                shift(drag.current, dx * factor, dy * factor * 1.45);
            }}
            style={{
              touchAction: "none",
              cursor: zoom > 1 ? "grab" : "crosshair",
            }}
          >
            <div className="layer" data-zoom={zoom} data-angle={angle}>
              <div ref={host} className="land" />
              {frame?.agents.map((a, i) => (
                <button
                  key={a.id}
                  title={"Locate " + a.name}
                  data-down={a.health.incapacitated}
                  data-asleep={a.sleep.asleep}
                  aria-label={
                    a.health.incapacitated
                      ? a.name + " · Incapacitated"
                      : a.name
                  }
                  onClick={() => (fogMode ? select(i) : pick(a.id))}
                  className={"marker " + (selected === i ? "chosen" : "")}
                  style={{
                    color: colors[i],
                  }}
                >
                  <strong>
                    {a.name}
                    {a.thinking && " · " + a.thinking}
                    {a.sleep.asleep
                      ? " · Zzz"
                      : a.energy.resting &&
                        !a.health.incapacitated &&
                        " · REST"}
                  </strong>
                </button>
              ))}
            </div>
            {!atlas && (
              <div className="loading">{problem || "Generating island…"}</div>
            )}
            {atlas && !fogMode && (
              <div className={"mini " + (expanded ? "big" : "")}>
                <button
                  className="chart"
                  title="Navigate world"
                  onClick={(e) => {
                    const r = e.currentTarget.getBoundingClientRect();
                    track(false);
                    focus({
                      x: Math.min(
                        511,
                        Math.floor((512 * (e.clientX - r.left)) / r.width),
                      ),
                      y: Math.min(
                        511,
                        Math.floor((512 * (e.clientY - r.top)) / r.height),
                      ),
                    });
                    expand(false);
                  }}
                >
                  <img alt="World minimap" src={atlas.image} />
                  {atlas.meta.sites.map((s) => (
                    <span
                      key={s.name}
                      className="site"
                      style={{ left: s.x / 5.12 + "%", top: s.y / 5.12 + "%" }}
                    >
                      ◆{expanded && s.name}
                    </span>
                  ))}
                  {frame?.agents.map((a, i) => (
                    <span
                      key={a.id}
                      className="dot"
                      hidden={a.dead}
                      style={{
                        left: a.x / 5.12 + "%",
                        top: a.y / 5.12 + "%",
                        background: colors[i],
                      }}
                    />
                  ))}
                  <span
                    className="viewport"
                    style={{
                      left: (256 + offset[0] * 8) / 5.12 + "%",
                      top: (256 + offset[1] * 8) / 5.12 + "%",
                      width: 21 / zoom + "%",
                      height: 16 / zoom + "%",
                      transform:
                        "translate(-50%,-50%) rotate(" + -angle + "rad)",
                    }}
                  />
                </button>
                {expanded && (
                  <div className="places">
                    {atlas.meta.sites.map((s) => (
                      <button
                        key={s.name}
                        onClick={() => {
                          track(false);
                          focus(s);
                          expand(false);
                          resize(1);
                        }}
                      >
                        {s.name}
                      </button>
                    ))}
                  </div>
                )}
                <button className="enlarge" onClick={() => expand(!expanded)}>
                  {expanded ? "Close map" : "World map"}
                </button>
              </div>
            )}
            <div className="location">
              <MapPin size={16} />{" "}
              {fogMode
                ? focused?.name.toUpperCase() + " · FOG OF WAR"
                : (nearest?.name.toUpperCase() ?? "WILDERNESS")}{" "}
              · {seed}
            </div>
            <div className="live">
              {!online ? "OFFLINE" : frame?.running ? "▶ LIVE" : "Ⅱ PAUSED"} ·
              TICK {tick}
            </div>
            <button
              className="cinemaBtn"
              title={
                cinema ? "Exit cinematic view (Esc)" : "Cinematic view (H)"
              }
              onClick={() => setCinema(!cinema)}
            >
              {cinema ? <Minimize /> : <Maximize />}
            </button>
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
                disabled={zoom <= 0.25}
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
              <button title="Fit map" onClick={home}>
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
                  : obscured
                    ? "Out of sight"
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
          {tile && (
            <div className="inspect">
              <b>
                {tile.biome} · {tile.feature}
              </b>
              <span>Elevation {tile.elevation}</span>
              <span>{tile.heat}°C</span>
              <span>Moisture {tile.wet}%</span>
              <button
                disabled={
                  !online ||
                  !focused ||
                  focused.health.incapacitated ||
                  tile.blocked
                }
                onClick={() => {
                  if (focused && pin && pin !== "outside")
                    send("goto:" + focused.id + "," + pin.x + "," + pin.y);
                }}
              >
                {tile.blocked ? "Blocked" : "Send " + focused?.name}
              </button>
            </div>
          )}
          <div className="tools">
            <button
              className={follow ? "active" : ""}
              disabled={!focused}
              onClick={() => track(!follow)}
            >
              {follow ? "Following " : "Follow "}
              {focused?.name}
            </button>
            <button
              aria-pressed={showVision}
              className={showVision ? "visionOn" : ""}
              onClick={() => setVision(!showVision)}
              disabled={!focused}
              title="Highlight visible tiles"
            >
              <Eye size={15} /> Vision
            </button>
            <button
              aria-pressed={fogMode}
              className={fogMode ? "visionOn" : ""}
              disabled={!focused}
              onClick={() => {
                if (!fogMode) {
                  select(selected);
                  expand(false);
                }
                setFogMode(!fogMode);
                setPin(null);
                world.current?.clearPin();
              }}
            >
              <CloudFog size={15} /> Fog of war
            </button>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (Number(draft) === seed) {
                  home();
                  send("reset");
                  world.current?.clearPin();
                  setPin(null);
                  pick(undefined);
                } else regenerate(Number(draft));
              }}
            >
              <label>
                Seed{" "}
                <input
                  type="number"
                  min="0"
                  max="999999"
                  required
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                />
              </label>
              <button>Generate</button>
            </form>
          </div>
          {(showVision || fogMode) && focused && (
            <div className="visionReadout">
              <b>
                {focused.name} · {fogMode ? "Fog of war" : "Vision"}
              </b>
              {focused.vision.radius ? (
                <>
                  <span>Range {focused.vision.radius} tiles</span>
                  <span>{focused.vision.count} visible tiles</span>
                  <span>
                    In sight ·{" "}
                    {focused.vision.contacts.join(", ") || "No survivors"}
                  </span>
                </>
              ) : (
                <span>
                  {focused.sleep.asleep ? "Sleeping" : "Incapacitated"} · No
                  sight
                </span>
              )}
            </div>
          )}
          {!fogMode && frame?.notice && (
            <div className="notice">
              {frame.notice}
              {!frame.running && frame.notice.includes("step")
                ? " · Press play to move"
                : ""}
            </div>
          )}
          {focused && (
            <Inspector
              agent={focused}
              online={online && !focused.dead}
              send={send}
            />
          )}
          {frame?.inference && focused && !fogMode && (
            <ModelPanel
              data={frame.inference}
              running={frame.running}
              focus={focused.name}
            />
          )}
          {focused && (
            <Backpack
              survivor={focused}
              online={online && !focused.dead}
              send={send}
            />
          )}{" "}
          {focused && (
            <SkillPanel name={focused.name} skills={focused.skills} />
          )}
          {!fogMode && (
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
          )}
        </section>
        <aside>
          <h2>
            <Users /> SURVIVORS{" "}
            <small>
              {frame?.agents.filter((a) => !a.dead).length ?? 0} / 6
            </small>
          </h2>
          {frame && (
            <button
              className="supply"
              role="switch"
              aria-checked={frame.auto_supply}
              disabled={!online}
              onClick={() => send("toggle-supply")}
              title="Use backpack supplies at 80% need while available"
            >
              Auto supplies · all survivors{" "}
              <b>{frame.auto_supply ? "ON" : "OFF"}</b>
            </button>
          )}
          {frame && (
            <button
              className="supply"
              aria-pressed={frame.permanent_death}
              disabled={!online}
              onClick={() => send("toggle-death")}
              title="At zero HP a survivor dies until reset. Turning this off keeps existing deaths."
            >
              Permanent death <b>{frame.permanent_death ? "ON" : "OFF"}</b>
            </button>
          )}
          {frame && (
            <button
              className="supply"
              disabled={!online}
              onClick={() => send("toggle-pace")}
              aria-pressed={frame.relaxed}
              title="Changes hunger and thirst gain. Energy use is unchanged."
            >
              Hunger & thirst <b>{frame.relaxed ? "½ SPEED" : "NORMAL"}</b>
            </button>
          )}
          {frame?.agents.map((a, i) => (
            <Fragment key={a.id}>
              <button
                className={"row " + (i === selected ? "selected" : "")}
                aria-pressed={i === selected}
                onClick={() => select(i)}
              >
                <div className="icon" style={{ background: colors[i] + "20" }}>
                  <Sprite index={i} />
                </div>
                <div>
                  <h3>
                    {a.name} <span className="identity">{a.id}</span>
                  </h3>
                  {fogMode && i !== selected ? (
                    <div>
                      {focused?.vision.contacts.includes(a.name)
                        ? "In sight"
                        : "Out of sight"}
                    </div>
                  ) : (
                    <>
                      <div>
                        {a.policy === "LLM" &&
                          !a.dead &&
                          (a.fallback ? "Rules fallback · " : "LLM · ")}
                        {a.thinking || a.goal || a.task}
                      </div>
                      {(!a.inventory.items.ration.count ||
                        !a.inventory.items.water.count) && (
                        <div className="needWarning">
                          {!a.inventory.items.ration.count && "No food "}
                          {!a.inventory.items.water.count && "No water"}
                        </div>
                      )}
                      {a.energy.speed === 0.5 && !a.health.incapacitated && (
                        <span className="needWarning">Fatigued · ½ speed</span>
                      )}
                      {(a.needs.hunger >= 80 || a.needs.thirst >= 80) && (
                        <span className="needWarning">
                          {a.needs.hunger >= 80 ? "Hungry " : ""}
                          {a.needs.thirst >= 80 ? "Thirsty" : ""}
                        </span>
                      )}
                    </>
                  )}
                </div>
                <ChevronRight size={16} color={colors[i]} />
                {i === selected && (
                  <>
                    <span className="health" data-down={a.health.incapacitated}>
                      <span>HEALTH</span>
                      <progress
                        aria-label={a.name + " health"}
                        value={a.health.hp}
                        max={a.health.maximum}
                      />
                      <b>
                        {a.health.hp}/{a.health.maximum} HP
                      </b>
                    </span>
                    <div className="detail">
                      CURIOSITY{" "}
                      <span className="trait">
                        <i
                          style={{ width: a.personality.curiosity * 10 + "%" }}
                        />
                      </span>
                      <b>{a.personality.curiosity}/10</b>
                    </div>
                    <div className="detail">
                      CAUTION{" "}
                      <span className="trait">
                        <i
                          style={{ width: a.personality.caution * 10 + "%" }}
                        />
                      </span>
                      <b>{a.personality.caution}/10</b>
                    </div>
                    <span className="physical">
                      {(["strength", "agility", "endurance"] as const).map(
                        (stat) => (
                          <span key={stat}>
                            {stat}
                            <strong>
                              {a.physical[stat]}
                              <small>/10</small>
                            </strong>
                          </span>
                        ),
                      )}
                    </span>
                    <div className="detail">
                      CONTROLLER <b className="controller">{a.controller}</b>
                    </div>
                    <div className="detail">
                      <Activity size={15} /> LAST TILE{" "}
                      <b>
                        X {a.x} · Y {a.y}
                      </b>
                    </div>
                    <div className="detail">
                      DESTINATION{" "}
                      <b className="destination">
                        {a.destination
                          ? `X ${a.destination.x} · Y ${a.destination.y}`
                          : "—"}
                      </b>
                    </div>
                  </>
                )}
              </button>
              {selected === i && !a.dead && (
                <>
                  <div className="needs">
                    <div data-need="energy" data-high={a.energy.speed === 0.5}>
                      <Zap size={14} />
                      <span>Energy</span>
                      <progress
                        aria-label={a.name + " energy"}
                        max={100}
                        value={a.energy.level}
                      />
                      <b>{Math.ceil(a.energy.level)}%</b>
                      <button
                        title="Sit until energy is full, then resume the route"
                        disabled={
                          !online ||
                          a.health.incapacitated ||
                          a.sleep.asleep ||
                          a.energy.resting ||
                          a.energy.level === 100
                        }
                        onClick={() => send("rest:" + a.id)}
                      >
                        Rest
                      </button>
                    </div>
                    <div
                      data-need="sleep"
                      title="Sleepiness increases while awake. Sleep reduces it by two minutes per tick."
                    >
                      <Moon size={14} />
                      <span>Sleepy</span>
                      <progress
                        aria-label={a.name + " sleepiness"}
                        value={a.sleep.debt}
                        max={a.sleep.maximum}
                      />
                      <b>
                        {Math.ceil((a.sleep.debt * 100) / a.sleep.maximum)}%
                      </b>
                      <button
                        disabled={
                          !online ||
                          a.health.incapacitated ||
                          (!a.sleep.asleep &&
                            (!a.sleep.debt || !!a.needs.damage))
                        }
                        onClick={() =>
                          send((a.sleep.asleep ? "wake:" : "sleep:") + a.id)
                        }
                      >
                        {a.sleep.asleep ? "Wake" : "Sleep"}
                      </button>
                    </div>
                    {(["hunger", "thirst"] as const).map((need) => {
                      const food = need === "hunger";
                      const value = a.needs[need];
                      return (
                        <div
                          key={need}
                          data-need={need}
                          data-high={value >= 80}
                        >
                          {food ? (
                            <Utensils size={14} />
                          ) : (
                            <Droplets size={14} />
                          )}
                          <span>{food ? "Hunger" : "Thirst"}</span>
                          <progress
                            aria-label={a.name + " " + need}
                            max={100}
                            value={value}
                          />
                          <b>{value}%</b>
                          <button
                            disabled={
                              !online ||
                              !value ||
                              !a.inventory.items[food ? "ration" : "water"]
                                .count
                            }
                            title={
                              a.inventory.items[food ? "ration" : "water"].count
                                ? "Use one item to reduce this need by up to 50 points"
                                : "Backpack empty for this item"
                            }
                            onClick={() =>
                              send((food ? "eat:" : "drink:") + a.id)
                            }
                          >
                            {food ? "Eat" : "Drink"}
                          </button>
                        </div>
                      );
                    })}
                  </div>
                  <div className="healthActions">
                    <span>
                      {a.needs.damage
                        ? "−" + a.needs.damage + " HP/tick"
                        : a.health.cooldown
                          ? "Heal delay · " + a.health.cooldown + "t"
                          : a.health.hp === a.health.maximum
                            ? "Full health"
                            : "Recovering"}
                    </span>
                    <button
                      disabled={!online || a.health.hp === 0}
                      onClick={() => send("injure:" + a.id)}
                    >
                      Test injury −25 HP
                    </button>
                  </div>
                </>
              )}
            </Fragment>
          ))}
          <footer>8-WAY A* · {focused?.policy.toUpperCase()} CONTROL</footer>
        </aside>
      </main>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
