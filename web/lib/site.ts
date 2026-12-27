import data from "../data/site.json";

export const REPO = "https://github.com/edycutjong/shrug";
/** A file, not a page: the newest version of the case, read from Meko and checked against its hash. */
export const CASE_FILE = "/api/case/1";

export type Arm = { arm: string; waved: number; blamed: number; unsure: number; shrug?: boolean };
export type Cells = Record<string, unknown>;
export type Example = { change: string; seed: number; test: string; word: string; why: string; cells: Cells; others: unknown; breaks: string };
export type B3 = {
  verdicts: number; real: number; innocent: number; arms: Arm[];
  examples: { innocent?: Example; broke?: Example };
  yours: { verdicts: number; changes: number; waved: number; unsure: number };
  waved: { change: string; what: string }[]; seconds: number; skipped: string[]; changes: number; replayed: number;
};
export type Counted = { right: number; wrong: number; nothing: number };
export type B1 = {
  draws: number;
  cases: { case: string; seen: string; key: string[]; rules: Record<string, Record<string, Counted>>; ownOrderFailures: number | null }[];
};

export type B2 = {
  head: string[]; rows: (string | number)[][]; sessions: number; models: string[];
  lookup: { head: string[]; rows: string[][]; "plain table S1": string; "plain table S2": string; unknown: number };
};

export const site = {
  ...data,
  b1: data.b1 as unknown as B1 | null,
  b2: data.b2 as unknown as B2 | null,
  b3: data.b3 as unknown as B3 | null,
  own: data.own,
};
