import { Compass, Package } from "lucide-react";

type Progress = {
  xp: number;
  level: number;
  start: number;
  next: number | null;
};
export type Skills = {
  navigation: Progress;
  hauling: Progress;
  savings: number;
  extra_capacity: number;
};

export function SkillPanel({ name, skills }: { name: string; skills: Skills }) {
  return (
    <section className="skills" aria-label={name + " skills"}>
      {(["navigation", "hauling"] as const).map((kind) => {
        const nav = kind === "navigation";
        const title = nav ? "Navigation" : "Hauling";
        const { level, xp, start, next } = skills[kind];
        const bonus = nav
          ? skills.savings + "% less walking energy"
          : "+" + skills.extra_capacity / 1000 + " kg capacity";
        return (
          <div key={kind} className={"skill " + kind}>
            <div className="skillTitle">
              {nav ? <Compass size={17} /> : <Package size={17} />}
              {title}
              <b>LV {level}</b>
            </div>
            <div className="skillBonus">{bonus}</div>
            <progress
              aria-label={name + " " + title + " experience"}
              max={next === null ? 1 : next - start}
              value={next === null ? 1 : xp - start}
            />
            <div className="xp">
              <span>{nav ? "Walk to train" : "Carry weight to train"}</span>
              <b>
                {next === null
                  ? "MAX"
                  : Math.floor(xp * 10) / 10 + " / " + next + " XP"}
              </b>
            </div>
          </div>
        );
      })}
    </section>
  );
}
