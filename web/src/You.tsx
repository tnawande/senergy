import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, type Answers } from "./api";
import { Questions } from "./Questions";

export function You({ me, setMe }: { me: Answers | null; setMe: (me: Answers | null) => void }) {
  const go = useNavigate();
  const [saved, setSaved] = useState(false);
  const [sure, setSure] = useState(false);
  const [error, setError] = useState("");

  async function remove() {
    try {
      await api.deleteMe();
      setMe(null);
      go("/");
    } catch (e) {
      setError((e as Error).message);
    }
  }

  return (
    <main className="narrow">
      <h1>{me ? "Your answers" : "What's a good night out for you?"}</h1>
      <Questions
        start={me}
        button="Save answers"
        onDone={(next) => {
          setMe(next);
          setSaved(true);
        }}
      />
      {saved && <p role="status">Answers saved. Your plans now use these.</p>}
      {me && !sure && <button className="text-button" onClick={() => setSure(true)}>Delete everything about me</button>}
      {me && sure && (
        <div className="row" role="group" aria-label="Confirm deleting">
          <span>This deletes your answers, votes and ratings for good.</span>
          <button className="button small" onClick={remove}>Delete</button>
          <button className="button small plain" onClick={() => setSure(false)}>Keep them</button>
        </div>
      )}
      {error && <p className="error" role="alert">{error}</p>}
    </main>
  );
}
