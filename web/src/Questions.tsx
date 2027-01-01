import { useState, type FormEvent } from "react";
import { api, type Answers } from "./api";

const SLIDERS = [
  { key: "noise", label: "How loud should it be?", low: "We can talk quietly", high: "We have to shout" },
  { key: "crowd", label: "How many strangers around?", low: "Just us", high: "Packed" },
  { key: "active", label: "How much are you doing?", low: "Sitting and talking", high: "Moving the whole time" },
] as const;

const BUDGETS = ["Free only", "Under $15", "$15 to $30", "Anything goes"];

interface Props {
  start: Answers | null;
  button: string;
  onDone: (me: Answers) => Promise<void> | void;
}

export function Questions({ start, button, onDone }: Props) {
  const [answers, setAnswers] = useState<Answers>(
    start ?? { name: "", noise: 5, crowd: 5, active: 5, budget: 2, over_19: false },
  );
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (change: Partial<Answers>) => setAnswers((a) => ({ ...a, ...change }));

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!answers.name.trim()) return setError("Add your name so your friends know which chair is yours.");
    setBusy(true);
    setError("");
    try {
      await onDone(await api.saveMe(answers));
    } catch (err) {
      setError((err as Error).message);
    }
    setBusy(false);
  }

  return (
    <form className="questions" onSubmit={submit} noValidate>
      <label className="field">
        <span>Your first name</span>
        <input type="text" value={answers.name} maxLength={24} autoComplete="given-name" onChange={(e) => set({ name: e.target.value })} />
      </label>

      {SLIDERS.map(({ key, label, low, high }) => (
        <label className="field" key={key}>
          <span>{label}</span>
          <input type="range" min={0} max={10} value={answers[key]} onChange={(e) => set({ [key]: Number(e.target.value) })} />
          <span className="ends">
            <span>{low}</span>
            <span>{high}</span>
          </span>
        </label>
      ))}

      <fieldset className="field">
        <legend>What can you spend?</legend>
        <div className="choices">
          {BUDGETS.map((text, i) => (
            <label key={text}>
              <input type="radio" name="budget" checked={answers.budget === i} onChange={() => set({ budget: i })} />
              <span>{text}</span>
            </label>
          ))}
        </div>
      </fieldset>

      <label className="check">
        <input type="checkbox" checked={answers.over_19} onChange={(e) => set({ over_19: e.target.checked })} />
        <span>I'm 19 or older</span>
      </label>

      <p className="quiet">
        Friends on your plan see your name, your votes and how much you'd probably like each place. They don't see these
        answers.
      </p>
      {error && <p className="error" role="alert">{error}</p>}
      <button className="button" disabled={busy}>{busy ? "Saving" : button}</button>
    </form>
  );
}
