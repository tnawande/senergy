import { useState } from "react";
import { Link } from "react-router-dom";
import { roughFit, verdict } from "./seating";
import { PlaceName, Table } from "./Table";

// Made-up friends for the demo: how loud, how crowded, how active they like it.
const FRIENDS = [
  { name: "Priya", wants: [2, 2, 1] },
  { name: "Marcus", wants: [9, 9, 7] },
  { name: "Jo", wants: [5, 4, 5] },
  { name: "Dev", wants: [7, 6, 8] },
  { name: "Lena", wants: [4, 3, 3] },
];

const NIGHTS = [
  { name: "The library", spot: [1, 2, 0] },
  { name: "A quiet cafe", spot: [3, 4, 1] },
  { name: "Board games", spot: [5, 5, 4] },
  { name: "Bowling", spot: [7, 6, 7] },
  { name: "A nightclub", spot: [10, 10, 8] },
];

export function Home() {
  const [night, setNight] = useState(4);
  const { name, spot } = NIGHTS[night]!;
  const chairs = FRIENDS.map((f) => ({ name: f.name, fit: roughFit(f.wants, spot) }));

  return (
    <main className="home">
      <section className="pitch">
        <h1>Find a spot the whole table likes</h1>
        <p className="lead">
          Send one link to the group chat. Everyone answers a few questions, and Senergy finds a Waterloo spot that works
          for all of you.
        </p>
        <div className="row">
          <Link className="button" to="/new">Start a plan</Link>
          <Link className="button plain" to="/rate">Rate places you've been</Link>
        </div>
      </section>

      <section className="demo" aria-label="Try it with five made-up friends">
        <Table chairs={chairs}>
          <PlaceName name={name} />
        </Table>
        <label className="field demo-slider">
          <span>Change the plan and see who backs away</span>
          <input type="range" min={0} max={NIGHTS.length - 1} value={night} aria-valuetext={name} onChange={(e) => setNight(Number(e.target.value))} />
          <span className="ends">
            <span>Quiet</span>
            <span>Loud</span>
          </span>
        </label>
        <p className="verdict" aria-live="polite">{verdict(chairs.map((c) => c.name), chairs.map((c) => c.fit))}</p>
      </section>
    </main>
  );
}
