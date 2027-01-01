import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type Stats } from "./api";

const ROWS = [
  ["model", "Trained model"],
  ["rule", "Hand-written formula"],
  ["average", "Everyone gets the place's average"],
] as const;

export function How() {
  const [stats, setStats] = useState<Stats | null>(null);
  useEffect(() => {
    api.stats().then(setStats, () => undefined);
  }, []);
  const report = stats?.report;

  return (
    <main className="narrow prose">
      <h1>How it picks</h1>

      <h2>It guesses how each person would rate each place</h2>
      <p>
        Every place has a noise level, a crowd level and an activity level from 0 to 10. Senergy compares those with your
        answers and predicts a rating from 1 to 5. The levels are our own starting estimates, not measurements.
      </p>

      <h2>It looks after whoever would like it least</h2>
      <p>
        A place's group score is 60% the unhappiest person's rating and 40% the average. Three people who'd love it can't
        outvote one who'd hate it. If anyone is under 19 or over budget, the place is off the list for everyone.
      </p>

      <h2>It learns from ratings</h2>
      {stats && (
        <p>
          So far {stats.raters} {stats.raters === 1 ? "person has" : "people have"} rated places, for {stats.ratings}{" "}
          {stats.ratings === 1 ? "rating" : "ratings"} across {stats.places} places.{" "}
          <Link to="/rate">Add yours</Link>
        </p>
      )}
      {report ? (
        <>
          <p>
            The model in use was trained on {report.ratings} ratings from {report.raters} people. It was tested on people
            it had never seen:
          </p>
          <table>
            <thead>
              <tr><th>Method</th><th>Stars off</th><th>Puts the better place first</th></tr>
            </thead>
            <tbody>
              {ROWS.map(([key, label]) => {
                const r = report.results[key];
                return (
                  <tr key={key}>
                    <td>{label}</td>
                    <td>{r.error.toFixed(2)}</td>
                    <td>{r.order === null ? "n/a" : `${Math.round(r.order * 100)}%`}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </>
      ) : (
        <p>
          Right now the predictions come from a hand-written formula. A trained model replaces it only once there are at
          least 150 ratings from 20 people, and only if it predicts new people's ratings better than both the formula and
          each place's average.
        </p>
      )}

      <h2>What it keeps</h2>
      <p>
        Your first name, answers, votes and ratings. There's no account, email or location. You can delete all of it from{" "}
        <Link to="/you">your answers</Link>.
      </p>
    </main>
  );
}
