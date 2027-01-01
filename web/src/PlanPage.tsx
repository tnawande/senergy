import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, ApiError, type Answers, type Match, type Plan } from "./api";
import { Questions } from "./Questions";
import { colour, feeling, listNames, verdict } from "./seating";
import { PlaceName, Table } from "./Table";

const REFRESH_MS = 4000;
const PRICES = ["Free", "Under $15", "$15 to $30", "Over $30"];

const mapLink = (m: Match) =>
  `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${m.place.name} ${m.place.address} Waterloo Ontario`)}`;

export function PlanPage({ me, setMe }: { me: Answers | null; setMe: (me: Answers) => void }) {
  const { id = "" } = useParams();
  const [plan, setPlan] = useState<Plan | null>(null);
  const [chosen, setChosen] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [missing, setMissing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [joining, setJoining] = useState(false);
  // Counts your own changes, so a refresh that started earlier can't undo them on screen.
  const changes = useRef(0);

  const refresh = useCallback(async () => {
    const before = changes.current;
    try {
      const fresh = await api.plan(id);
      if (before === changes.current) setPlan(fresh);
      setError("");
    } catch (e) {
      if (e instanceof ApiError && e.status === 404) setMissing(true);
      else setError((e as Error).message);
    }
  }, [id]);

  useEffect(() => {
    void refresh();
    const timer = setInterval(() => {
      if (!document.hidden) void refresh();
    }, REFRESH_MS);
    return () => clearInterval(timer);
  }, [refresh]);

  async function change(action: () => Promise<Plan>) {
    changes.current++;
    try {
      const next = await action();
      changes.current++;
      setPlan(next);
      setError("");
    } catch (e) {
      setError((e as Error).message);
    }
  }

  async function share() {
    const url = location.href;
    if (navigator.share && matchMedia("(pointer: coarse)").matches) {
      await navigator.share({ title: plan?.title, url }).catch(() => undefined);
      return;
    }
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      prompt("Copy this link", url);
    }
  }

  if (missing)
    return (
      <main className="narrow">
        <h1>No plan at this link</h1>
        <p>Ask whoever sent it to copy the link again, or start your own.</p>
        <Link className="button" to="/new">Start a plan</Link>
      </main>
    );
  if (!plan) return <main className="narrow"><p>{error || "Setting the table"}</p></main>;

  const you = plan.seats.find((s) => s.you);
  const names = plan.seats.map((s) => s.name);
  const shownId = chosen ?? plan.picked_place;
  const shown = plan.matches.find((m) => m.place.id === shownId) ?? plan.matches[0];
  const picked = plan.matches.find((m) => m.place.id === plan.picked_place);
  const voters = (placeId: string) => plan.seats.flatMap((s, i) => (s.vote === placeId ? [i] : []));

  if (joining)
    return (
      <main className="narrow">
        <h1>What's a good night out for you?</h1>
        <Questions
          start={me}
          button="Take a seat"
          onDone={async (saved) => {
            setMe(saved);
            await change(() => api.join(id));
            setJoining(false);
          }}
        />
      </main>
    );

  return (
    <main className="plan">
      <section className="stage">
        <h1>{plan.title}</h1>
        <Table chairs={plan.seats.map((s, i) => ({ name: s.name, fit: shown?.fits[i] }))} empty={plan.seats.length < 4 ? 4 - plan.seats.length : 0}>
          {shown ? <PlaceName name={shown.place.name} /> : <span>Waiting for one more</span>}
        </Table>
        {shown && <p className="verdict" aria-live="polite">{verdict(names, shown.fits)}</p>}
        <ul className="people">
          {plan.seats.map((s, i) => (
            <li key={i}>
              <i style={{ background: colour(i) }} />
              <span>
                {s.name}
                {s.you && " (you)"}
              </span>
              {shown && <span className="quiet">{feeling(shown.fits[i]!)}</span>}
            </li>
          ))}
        </ul>
        <div className="row">
          {!you && !plan.full && (
            <button className="button" onClick={() => (me ? change(() => api.join(id)) : setJoining(true))}>
              Take a seat
            </button>
          )}
          <button className={you ? "button" : "button plain"} onClick={share}>{copied ? "Link copied" : "Invite friends"}</button>
          {you && (
            <button
              className="text-button"
              onClick={() =>
                change(async () => {
                  await api.leave(id);
                  return api.plan(id);
                })
              }
            >
              Leave the table
            </button>
          )}
        </div>
        {!you && plan.full && <p>This table is full.</p>}
        {error && <p className="error" role="alert">{error}</p>}
      </section>

      <section className="options">
        {picked ? (
          <div className="picked">
            <h2>You're going to {picked.place.name}</h2>
            <p>
              {[picked.place.address, picked.place.area].filter(Boolean).join(", ")}.{" "}
              <a href={mapLink(picked)} target="_blank" rel="noreferrer">Open in Maps</a>
            </p>
            <p>Check their hours before you leave.</p>
            {plan.you_host && (
              <button className="button plain" onClick={() => change(() => api.pick(id, null))}>Reopen voting</button>
            )}
          </div>
        ) : plan.seats.length < 2 ? (
          <>
            <h2>Invite your friends</h2>
            <p>Places show up here once a second person sits down. Everyone who joins changes the list.</p>
          </>
        ) : plan.matches.length === 0 ? (
          <>
            <h2>Nothing fits everyone's limits</h2>
            <p>Someone's budget or age rules out every place in this category. Try a new plan with "Anything" selected.</p>
          </>
        ) : (
          <h2>Best for the group first</h2>
        )}

        {!picked && (
          <ol className="matches">
            {plan.matches.map((m) => {
              const votes = voters(m.place.id);
              const open = m.place.id === shown?.place.id;
              return (
                <li key={m.place.id} className={open ? "match open" : "match"}>
                  <button className="match-head" aria-expanded={open} onClick={() => setChosen(m.place.id)}>
                    <span>
                      <b>{m.place.name}</b>
                      <span className="quiet">
                        {m.place.category}, {m.place.area}. {PRICES[m.place.price]}
                      </span>
                    </span>
                    <span className="dots" aria-label={votes.length ? `Votes: ${listNames(votes.map((i) => names[i]!))}` : undefined}>
                      {votes.map((i) => <i key={i} style={{ background: colour(i) }} />)}
                    </span>
                  </button>
                  {open && <p className="match-verdict">{verdict(names, m.fits)}</p>}
                  {open && (
                    <div className="row">
                      {you && (
                        <button className="button small" onClick={() => change(() => api.vote(id, you.vote === m.place.id ? null : m.place.id))}>
                          {you.vote === m.place.id ? "Take back vote" : "Vote for this"}
                        </button>
                      )}
                      {plan.you_host && (
                        <button className="button small plain" onClick={() => change(() => api.pick(id, m.place.id))}>Pick this place</button>
                      )}
                      <a href={mapLink(m)} target="_blank" rel="noreferrer">Open in Maps</a>
                    </div>
                  )}
                </li>
              );
            })}
          </ol>
        )}
      </section>
    </main>
  );
}
