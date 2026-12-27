/** Clamp a step position into [0, count-1]; an empty plan has no position. */
export function clampStep(i: number, count: number): number {
  if (count <= 0) return -1;
  return Math.min(Math.max(i, 0), count - 1);
}
