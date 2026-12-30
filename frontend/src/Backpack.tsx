import { Backpack as Bag, Droplets, Utensils, Plus, Minus } from "lucide-react";

export type Inventory = {
  weight: number;
  capacity: number;
  items: Record<"ration" | "water", { count: number; grams: number }>;
};

type Props = {
  survivor: { id: string; name: string; inventory: Inventory };
  online: boolean;
  send: (command: string) => void;
};

export function Backpack({ survivor, online, send }: Props) {
  const { inventory: bag, name, id } = survivor;
  return (
    <section className="pack" aria-label={name + " backpack"}>
      <div className="packTitle">
        <Bag size={17} /> {name} · Backpack
        <b>
          {bag.weight / 1000} / {bag.capacity / 1000} kg
        </b>
      </div>
      <progress
        aria-label={name + " carried weight"}
        max={bag.capacity}
        value={bag.weight}
      />
      <div className="stacks">
        {(["ration", "water"] as const).map((kind) => {
          const { count, grams } = bag.items[kind];
          const full = bag.weight + grams > bag.capacity;
          const label = kind === "ration" ? "Rations" : "Water";
          return (
            <div
              key={kind}
              className="stack"
              data-kind={kind}
              data-empty={count === 0}
            >
              {kind === "ration" ? (
                <Utensils size={18} />
              ) : (
                <Droplets size={18} />
              )}
              <div>
                {label}
                <span>{grams} g each</span>
              </div>
              <button
                aria-label={"Remove one " + kind}
                disabled={!online || !count}
                title="Remove one from this preview"
                onClick={() => send("unpack:" + id + "," + kind)}
              >
                <Minus size={14} />
              </button>
              <b>{count}</b>
              <button
                aria-label={"Add one " + kind}
                title={full ? "Not enough space" : "Add one to this preview"}
                disabled={!online || full}
                onClick={() => send("pack:" + id + "," + kind)}
              >
                <Plus size={14} />
              </button>
            </div>
          );
        })}
      </div>
      <p>
        Preview controls · Adjust stock with − / +. Eat and Drink use one item
        each.
      </p>
    </section>
  );
}
