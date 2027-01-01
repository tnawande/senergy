export type Kind = "any" | "food" | "activity" | "outside";

export interface Answers {
  name: string;
  noise: number;
  crowd: number;
  active: number;
  budget: number;
  over_19: boolean;
}

export interface Place {
  id: string;
  name: string;
  category: string;
  kind: Exclude<Kind, "any">;
  area: string;
  address: string;
  noise: number;
  crowd: number;
  active: number;
  price: number;
  adults_only: boolean;
}

export interface Match {
  place: Place;
  /** One predicted rating, 1 to 5, per seat and in seat order. */
  fits: number[];
  score: number;
}

export interface Seat {
  name: string;
  vote: string | null;
  you: boolean;
}

export interface Plan {
  id: string;
  title: string;
  kind: Kind;
  picked_place: string | null;
  you_host: boolean;
  full: boolean;
  seats: Seat[];
  matches: Match[];
  matcher: "rule" | "model";
}

interface Score {
  error: number;
  order: number | null;
}

export interface Stats {
  ratings: number;
  raters: number;
  places: number;
  matcher: "rule" | "model";
  report: {
    raters: number;
    ratings: number;
    trained: string;
    results: Record<"model" | "rule" | "average", Score>;
  } | null;
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

// Private browsing can block localStorage, so the token also lives in memory.
const KEY = "senergy-token";
let token: string | null = null;
try {
  token = localStorage.getItem(KEY);
} catch {
  /* memory only */
}

function setToken(next: string | null) {
  token = next;
  try {
    if (next) localStorage.setItem(KEY, next);
    else localStorage.removeItem(KEY);
  } catch {
    /* memory only */
  }
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers: {
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
  } catch {
    throw new ApiError(0, "Can't reach Senergy. Check your connection and try again.");
  }
  if (!res.ok) {
    const detail = await res.json().then(
      (d: { detail?: unknown }) => d.detail,
      () => null,
    );
    throw new ApiError(
      res.status,
      typeof detail === "string" ? detail : "That didn't save. Check what you entered and try again.",
    );
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

export const api = {
  async me(): Promise<Answers | null> {
    if (!token) return null;
    try {
      return await call<Answers>("GET", "/me");
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) {
        setToken(null);
        return null;
      }
      throw e;
    }
  },
  async saveMe(answers: Answers): Promise<Answers> {
    if (token) return call<Answers>("PUT", "/me", answers);
    const made = await call<{ token: string; me: Answers }>("POST", "/me", answers);
    setToken(made.token);
    return made.me;
  },
  async deleteMe() {
    await call<void>("DELETE", "/me");
    setToken(null);
  },
  createPlan: (title: string, kind: Kind) => call<{ id: string }>("POST", "/plans", { title, kind }),
  plan: (id: string) => call<Plan>("GET", `/plans/${id}`),
  join: (id: string) => call<Plan>("PUT", `/plans/${id}/seat`),
  leave: (id: string) => call<void>("DELETE", `/plans/${id}/seat`),
  vote: (id: string, place_id: string | null) => call<Plan>("PUT", `/plans/${id}/vote`, { place_id }),
  pick: (id: string, place_id: string | null) => call<Plan>("PUT", `/plans/${id}/pick`, { place_id }),
  places: () => call<Place[]>("GET", "/places"),
  ratings: () => call<Record<string, number>>("GET", "/ratings"),
  rate: (id: string, stars: number) => call<void>("PUT", `/ratings/${id}`, { stars }),
  unrate: (id: string) => call<void>("DELETE", `/ratings/${id}`),
  stats: () => call<Stats>("GET", "/stats"),
};
