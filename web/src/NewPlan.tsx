import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api, type Answers, type Kind } from "./api";
import { Questions } from "./Questions";

const KINDS: [Kind, string][] = [
  ["any", "Anything"],
  ["food", "Food or drinks"],
  ["activity", "Something to do"],
  ["outside", "Outside"],
];

export function NewPlan({ me, setMe }: { me: Answers | null; setMe: (me: Answers) => void }) {
  const go = useNavigate();
  const [title, setTitle] = useState("");
  const [kind, setKind] = useState<Kind>("any");
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function create() {
    const { id } = await api.createPlan(title, kind);
    go(`/p/${id}`);
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!title.trim()) return setError("Give the plan a name.");
    setError("");
    if (!me) return setAsking(true);
    setBusy(true);
    try {
      await create();
    } catch (err) {
      setError((err as Error).message);
      setBusy(false);
    }
  }

  if (asking)
    return (
      <main className="narrow">
        <h1>What's a good night out for you?</h1>
        <Questions
          start={me}
          button="Set the table"
          onDone={async (saved) => {
            setMe(saved);
            await create();
          }}
        />
      </main>
    );

  return (
    <main className="narrow">
      <h1>What's the plan?</h1>
      <form className="questions" onSubmit={submit} noValidate>
        <label className="field">
          <span>Plan name</span>
          <input type="text" value={title} maxLength={60} placeholder="Friday after midterms" onChange={(e) => setTitle(e.target.value)} />
        </label>
        <fieldset className="field">
          <legend>What are you in the mood for?</legend>
          <div className="choices">
            {KINDS.map(([value, text]) => (
              <label key={value}>
                <input type="radio" name="kind" checked={kind === value} onChange={() => setKind(value)} />
                <span>{text}</span>
              </label>
            ))}
          </div>
        </fieldset>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="button" disabled={busy}>{me ? "Set the table" : "Next"}</button>
      </form>
    </main>
  );
}
