/** What the dots beside the sign-in form draw. Every shape is a list of places around the middle, from -1 to 1. */
export type Mood = "idle" | "name" | "secret" | "code" | "ai" | "wrong" | "in" | "out";
/** Across, down, and for the code which of its six boxes a dot belongs to. */
export type Place = [x: number, y: number, slot: number];

const ring = (n: number, x: number, y: number, r: number, from = 0, to = 2 * Math.PI, slot = 9): Place[] =>
  Array.from({ length: n }, (_, i) => {
    const a = from + ((to - from) * i) / (to - from > 6.28 ? n : n - 1);
    return [x + Math.cos(a) * r, y + Math.sin(a) * r, slot];
  });
const line = (n: number, [ax, ay]: [number, number], [bx, by]: [number, number]): Place[] =>
  Array.from({ length: n }, (_, i) => [ax + ((bx - ax) * i) / (n - 1), ay + ((by - ay) * i) / (n - 1), 9]);

// The first three dots are the large ones, as in the logo, so each shape begins with the places that matter most.
const SHAPES: Partial<Record<Mood, Place[]>> = {
  name: [[-0.14, -0.5, 9], [0.14, -0.5, 9], [0, -0.3, 9], ...ring(17, 0, -0.42, 0.4), ...ring(18, 0, 0.92, 0.78, Math.PI, 2 * Math.PI), ...line(8, [-0.6, 0.92], [0.6, 0.92])],
  secret: [
    [0, 0.3, 9], [0, 0.44, 9], [0, 0.58, 9],
    ...line(8, [-0.6, -0.08], [0.6, -0.08]), ...line(8, [-0.6, 0.9], [0.6, 0.9]), ...line(5, [-0.6, 0.11], [-0.6, 0.71]), ...line(5, [0.6, 0.11], [0.6, 0.71]),
    ...line(3, [-0.38, -0.25], [-0.38, -0.45]), ...line(3, [0.38, -0.25], [0.38, -0.45]), ...ring(11, 0, -0.52, 0.38, Math.PI, 2 * Math.PI),
  ],
  // six boxes, filled from the left: one dot of each in turn, so that the large ones are spread too
  code: [0, 1, 2, 3, 4, 5, 6].flatMap((dot) => [0, 1, 2, 3, 4, 5].map((box) => ring(7, -1.05 + box * 0.42, 0, 0.15, 0, 2 * Math.PI, box)[dot])),
  ai: [
    [-0.72, 0, 9], [0.95, 0, 9], [0.62, 0.34, 9],
    ...ring(18, -0.72, 0, 0.42), ...line(13, [-0.22, 0], [0.86, 0]), ...line(4, [0.62, 0.08], [0.62, 0.26]), ...line(5, [0.92, 0.08], [0.92, 0.38]), ...ring(3, -0.72, 0, 0.14),
  ],
};
SHAPES.wrong = SHAPES.secret;

export const shapeOf = (mood: Mood): Place[] | undefined => SHAPES[mood];
