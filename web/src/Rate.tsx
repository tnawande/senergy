import { useEffect, useState } from "react";
import { api, type Answers, type Place } from "./api";
import { Questions } from "./Questions";

const STARS = ["Hated it", "Didn't like it", "It was fine", "Liked it", "Loved it"];

export function Rate({ me, setMe }: { me: Answers | null; setMe: (me: Answers) => void }) {
  const [places, setPlaces] = useState<Place[] | null>(null);
  const [ratings, setRatings] = useState<Record<string, number>>({});
  const [error, setError] = useState("");

  useEffect(() => {
    if (!me) return;
    Promise.all([api.places(), api.ratings()]).then(
      ([p, r]) => {
        setPlaces(p);
        setRatings(r);
      },
      (e: Error) => setError(e.message),
    );
  }, [me]);

  async function rate(id: string, stars: number) {
    const old = ratings[id];
    const show = (value: number | undefined) =>
      setRatings((all) => {
        const next = { ...all };
        if (value === undefined) delete next[id];
        else next[id] = value;
        return next;
      });
    const next = old === stars ? undefined : stars;
    show(next);
    try {
      await (next === undefined ? api.unrate(id) : api.rate(id, next));
      setError("");
    } catch (e) {
      show(old);
      setError((e as Error).message);
    }
  }

  if (!me)
    return (
      <main className="narrow">
        <h1>First, what's a good night out for you?</h1>
        <p className="lead">Then you'll rate places you've been. Senergy learns from both.</p>
        <Questions start={null} button="Next" onDone={setMe} />
      </main>
    );

  const done = Object.keys(ratings).length;
  const areas = ["University", "Uptown"];
  for (const p of places ?? []) if (!areas.includes(p.area)) areas.push(p.area);

  return (
    <main className="rate">
      <h1>Where have you been?</h1>
      <p className="lead">Rate the places you've actually gone to and skip the rest. Tap a rating again to remove it.</p>
      <p className="tally" aria-live="polite">{done === 1 ? "1 place rated" : `${done} places rated`}</p>
      {error && <p className="error" role="alert">{error}</p>}
      {areas.map((area) => (
        <section key={area}>
          <h2>{area}</h2>
          <ul className="rate-list">
            {places?.filter((p) => p.area === area).map((p) => (
              <li key={p.id}>
                <span>
                  <b>{p.name}</b>
                  <span className="quiet">{p.category}</span>
                </span>
                <span className="stars" role="group" aria-label={`Rate ${p.name}`}>
                  {STARS.map((label, i) => (
                    <button key={label} title={label} aria-label={label} aria-pressed={ratings[p.id] === i + 1} onClick={() => rate(p.id, i + 1)}>
                      {i + 1}
                    </button>
                  ))}
                </span>
                <span className="said">{ratings[p.id] ? STARS[ratings[p.id]! - 1] : ""}</span>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </main>
  );
}
