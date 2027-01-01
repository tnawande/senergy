/** Where everyone sits. Kept apart from the drawing so it can be tested. */

export const COLOURS = [
  "#E2472F", "#2C5CC5", "#12897B", "#EE86A8", "#F08A24",
  "#7B3F72", "#62B2E2", "#8A9A2B", "#A65A2E", "#5B6472",
] as const;

export const colour = (seat: number): string => COLOURS[seat % COLOURS.length]!;

export const TABLE_RADIUS = 100;
const TUCKED_IN = 122;
const PUSHED_BACK = 196;

/** A happy person is tucked in at the table. An unhappy one is halfway out the door. */
export function chairDistance(fit: number | undefined): number {
  if (fit === undefined) return TUCKED_IN + 12;
  const unhappy = (5 - Math.min(5, Math.max(1, fit))) / 4;
  return TUCKED_IN + unhappy * (PUSHED_BACK - TUCKED_IN);
}

/** Degrees clockwise from the top, spread evenly. */
export const chairAngle = (seat: number, chairs: number): number => (360 / chairs) * seat;

export function feeling(fit: number): string {
  if (fit >= 4.3) return "would love it";
  if (fit >= 3.6) return "would like it";
  if (fit >= 2.8) return "would be fine with it";
  return "would rather not";
}

/** The same rough rule the server uses, for the demo on the home page. */
export function roughFit(wants: readonly number[], spot: readonly number[]): number {
  const gap = wants.reduce((sum, w, i) => sum + Math.abs(w - (spot[i] ?? w)), 0);
  return 5 - (4 * gap) / (10 * wants.length);
}

export function listNames(names: string[]): string {
  if (names.length < 2) return names.join("");
  return `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`;
}

/** One sentence on how a place lands with the group. */
export function verdict(names: string[], fits: number[]): string {
  const unhappy = names.filter((_, i) => (fits[i] ?? 5) < 2.8);
  if (unhappy.length) return `${listNames(unhappy)} would rather not.`;
  if (fits.every((f) => f >= 4.3)) return "Everyone would love it.";
  if (fits.every((f) => f >= 3.6)) return "Everyone would like it.";
  const least = names[fits.indexOf(Math.min(...fits))];
  return `Works for everyone. ${least} is the least sold.`;
}
