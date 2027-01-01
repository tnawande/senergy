import { expect, test } from "vitest";
import { chairAngle, chairDistance, listNames, roughFit, TABLE_RADIUS, verdict } from "./seating";

test("the less someone likes a place, the further back they sit", () => {
  const distances = [5, 4, 3, 2, 1].map(chairDistance);
  expect(distances).toEqual([...distances].sort((a, b) => a - b));
  expect(distances[0]).toBeGreaterThan(TABLE_RADIUS);
});

test("out of range scores don't send a chair off the page", () => {
  expect(chairDistance(9)).toBe(chairDistance(5));
  expect(chairDistance(-2)).toBe(chairDistance(1));
});

test("chairs are spread evenly", () => {
  expect([0, 1, 2, 3].map((i) => chairAngle(i, 4))).toEqual([0, 90, 180, 270]);
});

test("names read like a sentence", () => {
  expect(listNames(["Ana"])).toBe("Ana");
  expect(listNames(["Ana", "Ben"])).toBe("Ana and Ben");
  expect(listNames(["Ana", "Ben", "Cy"])).toBe("Ana, Ben and Cy");
});

test("the verdict names whoever is unhappy", () => {
  expect(verdict(["Ana", "Ben"], [4.9, 2])).toBe("Ben would rather not.");
  expect(verdict(["Ana", "Ben"], [4.9, 4.5])).toBe("Everyone would love it.");
  expect(verdict(["Ana", "Ben"], [4.9, 3])).toBe("Works for everyone. Ben is the least sold.");
});

test("the demo scores a perfect match 5 and the opposite 1", () => {
  expect(roughFit([5, 5], [5, 5])).toBe(5);
  expect(roughFit([0, 0], [10, 10])).toBe(1);
});
