import type { ReactNode } from "react";
import { chairAngle, chairDistance, colour, feeling, TABLE_RADIUS } from "./seating";

export interface Chair {
  name: string;
  /** Predicted rating for the place on the table. Leave out if there isn't one yet. */
  fit?: number;
}

interface Props {
  chairs: Chair[];
  /** Dashed outlines for people who haven't joined yet. */
  empty?: number;
  children: ReactNode;
}

const SIZE = 232;

export function Table({ chairs, empty = 0, children }: Props) {
  const total = chairs.length + empty;
  const described = chairs
    .map((c) => (c.fit === undefined ? `${c.name} is seated` : `${c.name} ${feeling(c.fit)}`))
    .join(", ");

  return (
    <div className="table">
      <svg viewBox={`${-SIZE} ${-SIZE} ${SIZE * 2} ${SIZE * 2}`} role="img" aria-label={`A round table. ${described}.`}>
        {Array.from({ length: total }, (_, i) => {
          const chair = chairs[i];
          const angle = chairAngle(i, total);
          const distance = chairDistance(chair?.fit);
          return (
            <g key={i} className="chair" style={{ transform: `rotate(${angle}deg) translateY(${-distance}px)` }}>
              {chair ? (
                <>
                  <rect x="-25" y="-19" width="50" height="38" rx="12" fill={colour(i)} />
                  <path d="M-25 -17 Q0 -31 25 -17" fill="none" stroke="var(--ink)" strokeWidth="7" strokeLinecap="round" />
                  <text className="initial" style={{ transform: `rotate(${-angle}deg)` }}>
                    {[...chair.name][0]?.toUpperCase()}
                  </text>
                </>
              ) : (
                <rect className="empty-chair" x="-25" y="-19" width="50" height="38" rx="12" />
              )}
            </g>
          );
        })}
        <circle className="table-edge" r={TABLE_RADIUS} />
        <circle className="table-top" r={TABLE_RADIUS - 7} />
      </svg>
      <div className="on-table">{children}</div>
    </div>
  );
}

/** Shrinks names with a long word in them, so they stay on the table. */
export function PlaceName({ name }: { name: string }) {
  const longest = Math.max(...name.split(/\s+/).map((word) => word.length));
  return <strong style={{ fontSize: `${Math.min(1, 9 / longest)}em` }}>{name}</strong>;
}
