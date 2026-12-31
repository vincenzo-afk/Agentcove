/**
 * For pages that are made once and renewed now and then. When the API does not answer (`undefined`) while such a page is
 * being renewed, renewing it fails on purpose: Next.js then goes on showing the last good page instead of an empty one.
 * While the website is built, or on a developer's computer, the page is shown without the data.
 */
export async function orKeepLast<T extends readonly unknown[]>(...answers: { [K in keyof T]: Promise<T[K]> }): Promise<T> {
  const all = (await Promise.all(answers)) as unknown as T;
  const renewing = process.env.NODE_ENV === "production" && process.env.NEXT_PHASE !== "phase-production-build";
  if (renewing && all.includes(undefined)) throw new Error("The API did not answer; the last good page stays.");
  return all;
}
