"""The run table: an index in Postgres or YugabyteDB over what Meko holds. It can be dropped at any time.

SQL makes the counts, beside the engine's own table builder; the two must agree. The engine stays the judge.
"""

from __future__ import annotations

import functools
import time
from collections.abc import Callable, Collection, Sequence
from typing import Any, ParamSpec, TypeVar

from .engine.dominoes import pattern
from .engine.pile import Run, file_of, prepare, victims
from .engine.pool import Counts, Table, Verdict, judge
from .memory import Harvest

P = ParamSpec("P")
T = TypeVar("T")

SCHEMA = """
create table if not exists runs (
  run_id text primary key, exit_code int not null,
  conversation_id text not null, message_id text not null,
  project text not null, branch text not null, commit_hash text not null, tree_hash text not null,
  tool text not null, agent_id text not null, started_at timestamptz not null, seconds real not null,
  whole_suite boolean not null
);
create table if not exists results (
  run_id text references runs on delete cascade, worker text not null, position int not null,
  test_id text not null, test_file text not null,
  outcome text not null check (outcome in ('passed','failed','error','skipped')),
  primary key (run_id, worker, position)
);
create table if not exists conditions (
  run_id text references runs on delete cascade, name text not null, value text not null,
  primary key (run_id, name)
);
create table if not exists shrugs (
  run_id text primary key references runs on delete cascade,
  source text not null check (source in ('said','asked','silent')), words text
);
"""

# What the pool may look at: the engine's branch rules have been applied, values are grouped.
PILE = """
create temp table pool_results (
  run_id text, worker text, position int, test_id text, bad boolean, barred boolean
);
create temp table pool_conditions (run_id text, name text, value text);
"""

COUNTS = """
with ran as (                   -- order inside one process: two workers never share a leak
  select run_id, worker, test_id, bad, barred,
         row_number() over (partition by run_id, worker order by position) - 1 as pos
  from pool_results
),
victim as (                     -- failing tests; not those that failed in all of 5 or more runs they ran in
  select * from ran where test_id in (
    select test_id from (select test_id, run_id, bool_or(bad) as bad from ran group by 1, 2) seen
    group by test_id having count(*) filter (where bad) > 0
      and (count(*) filter (where not bad) > 0 or count(*) < 5))
),
part as (select run_id, worker, count(*) as n from ran group by run_id, worker),
cand as (                       -- every test, with a null position where it did not run
  select x.test_id as x, p.run_id, p.worker, r.pos::numeric as pos
  from (select distinct test_id from ran where not barred) x cross join part p
  left join ran r on r.run_id = p.run_id and r.worker = p.worker and r.test_id = x.test_id
  union all                     -- and nine marks for "it simply ran late"
  select 'late ' || k * 10 || '%', run_id, worker, n * k / 10.0 - 0.5
  from part cross join generate_series(1, 9) as k
),
entry as (                      -- per run and X: one row "after X", one "not after X"
  select c.x, v.run_id, coalesce(v.pos > c.pos, false) as after_x, bool_or(v.bad) as any_failed
  from cand c join victim v on v.run_id = c.run_id and v.worker = c.worker and v.test_id <> c.x
  group by 1, 2, 3
  union all                     -- run-wide conditions: workers, load, clock, time zone, ports
  select k.name || '=' || k.value, v.run_id, r.value = k.value, bool_or(v.bad)
  from (select distinct name, value from pool_conditions) k
  join pool_conditions r on r.name = k.name join victim v on v.run_id = r.run_id
  group by 1, 2, 3
)
select x,
  count(*) filter (where after_x and any_failed)         as after_failed,
  count(*) filter (where after_x and not any_failed)     as after_passed,
  count(*) filter (where not after_x and any_failed)     as other_failed,
  count(*) filter (where not after_x and not any_failed) as other_passed
from entry group by x
"""


DOMINOES = """
with start as (                 -- where the suspect began in each process
  select run_id, worker, min(position) as pos from pool_results
  where test_id = any(%(suspect)s) group by 1, 2
),
later as (                      -- what ran after it
  select r.run_id, r.worker, r.test_id, r.position as pos, r.bad
  from pool_results r join start s on s.run_id = r.run_id and s.worker = r.worker and r.position > s.pos
  where r.test_id <> all(%(suspect)s)
),
failing as (select distinct test_id from later where bad),
always as (                     -- fails every time
  select test_id from later group by test_id having bool_and(bad)
),
domino as (                     -- fails exactly when d has failed before it
  select v.test_id, f.test_id as d
  from later v join failing using (test_id) cross join failing f
  left join later x on x.run_id = v.run_id and x.worker = v.worker and x.test_id = f.test_id
  where f.test_id <> v.test_id and v.test_id not in (select test_id from always)
  group by 1, 2 having bool_and(coalesce(x.bad and x.pos < v.pos, false) = v.bad)
)
select test_id, 'always' from always
union all select test_id, d from domino
union all select test_id, 'unclear' from failing
  where test_id not in (select test_id from always) and test_id not in (select test_id from domino)
"""


def again(work: Callable[P, T]) -> Callable[P, T]:
    """YugabyteDB may ask for a whole transaction to be run again (SQLSTATE 40001). Each of these is one."""

    @functools.wraps(work)
    def tried(*args: P.args, **kwargs: P.kwargs) -> T:
        import psycopg

        for pause in (0.1, 0.5, 2.0):
            try:
                return work(*args, **kwargs)
            except psycopg.errors.SerializationFailure:
                time.sleep(pause)
        return work(*args, **kwargs)

    return tried


@again
def rebuild(url: str, h: Harvest) -> str:
    """Drops everything and fills the table from what was read back from Meko."""
    import psycopg

    with psycopg.connect(url) as db, db.cursor() as cur:
        cur.execute("drop table if exists shrugs, conditions, results, runs cascade")
        cur.execute(SCHEMA)
        fill: dict[str, list[tuple[Any, ...]]] = {"runs": [], "results": [], "conditions": [], "shrugs": []}
        for i, c in h.cards.items():
            head = (i, c.exit_code, *h.where[i], c.project, c.branch, c.commit, c.tree)
            fill["runs"].append(
                (*head, c.tool, c.agent, c.started, c.seconds, bool(c.whole) and c.exit_code in (0, 1))
            )
            for w in c.workers:
                fill["results"] += [(i, w, n, r.test, r.file, r.outcome) for n, r in enumerate(c.results(w))]
            fill["conditions"] += [(i, k, v) for k, v in c.conditions.items()]
        fill["shrugs"] = [(i, source, words) for i, (source, words) in h.shrugs().items()]
        for name, rows in fill.items():
            with cur.copy(f"copy {name} from stdin") as out:
                for row in rows:
                    out.write_row(row)
        counts = []
        for name in ("runs", "results", "conditions", "shrugs"):
            cur.execute(f"select count(*) from {name}")
            counts.append(f"{(cur.fetchone() or (0,))[0]} {name}")
    return ", ".join(counts)


@again
def read(url: str, project: str | None = None) -> list[Run]:
    """The runs as the table holds them, in the order in which they were made."""
    import psycopg

    from .engine.pile import grouped

    with psycopg.connect(url) as db, db.cursor() as cur:
        cur.execute(
            "select run_id, branch, whole_suite from runs where %(p)s::text is null or project = %(p)s "
            "order by started_at, run_id",
            {"p": project},
        )
        heads = cur.fetchall()
        cur.execute("select run_id, worker, test_id, outcome from results order by run_id, worker, position")
        tests: dict[str, dict[str, list[tuple[str, bool]]]] = {}
        for run, worker, test, outcome in cur.fetchall():
            rows = tests.setdefault(run, {}).setdefault(worker, [])
            if outcome != "skipped":
                rows.append((test, outcome in ("failed", "error")))
        cur.execute("select run_id, name, value from conditions")
        seen: dict[str, dict[str, str]] = {}
        for run, name, value in cur.fetchall():
            if (v := grouped(name, value)) is not None:
                seen.setdefault(run, {})[name] = v
    return [
        Run(i, branch, {w: tuple(r) for w, r in tests.get(i, {}).items()}, seen.get(i, {}), whole)
        for i, branch, whole in heads
    ]


@again
def counts(url: str, runs: Sequence[Run]) -> dict[str, Counts]:
    """The counts of the pooling query, one row for each condition."""
    import psycopg

    pile, barred = prepare(runs)
    with psycopg.connect(url) as db, db.cursor() as cur:
        lay_out(cur, pile, barred)
        cur.execute(COUNTS)
        got = cur.fetchall()
        cur.execute("drop table pool_results, pool_conditions")
    return {
        (x if ("=" in x and ".py" not in x) or x.startswith("late ") else f"after {x}"): (a, b, c, d)
        for x, a, b, c, d in got
    }


def lay_out(cur: Any, pile: Sequence[Run], barred: Collection[str]) -> None:
    """The pile after the engine's branch rules, in two temporary tables."""
    cur.execute(PILE)
    with cur.copy("copy pool_results from stdin") as out:
        for r in pile:
            for w, ts in r.workers.items():
                for n, (t, bad) in enumerate(ts):
                    out.write_row((r.id, w, n, t, bad, t in barred))
    with cur.copy("copy pool_conditions from stdin") as out:
        for r in pile:
            for k, v in r.conditions.items():
                out.write_row((r.id, k, v))


@again
def dominoes(url: str, runs: Sequence[Run], suspect: Collection[str]) -> dict[str, list[str]]:
    """Which other failure stands between the suspect and each failing test? As in engine/dominoes.py."""
    import psycopg

    with psycopg.connect(url) as db, db.cursor() as cur:
        lay_out(cur, runs, ())
        cur.execute(DOMINOES, {"suspect": sorted(suspect)})
        found: dict[str, list[str]] = {}
        for test, needs in cur.fetchall():
            found.setdefault(test, []).append(needs)
        cur.execute("drop table pool_results, pool_conditions")
    return {t: sorted(ds) for t, ds in sorted(found.items())}


def compare(url: str, runs: Sequence[Run]) -> list[str]:
    """Conditions for which SQL and the engine count differently. Must be empty."""
    pile, barred = prepare(runs)
    ours, theirs = Table(pile, victims(pile), no_candidates=barred).as_dict(), counts(url, runs)
    return sorted(x for x in ours.keys() | theirs.keys() if ours.get(x) != theirs.get(x))


def check(url: str, runs: Sequence[Run], v: Verdict, project: str, say: Callable[[str], None]) -> bool:
    """Says whether the run table and the engine agree: on every count, on the dominoes, on the suspect."""
    wrong = compare(url, runs)
    n = len(counts(url, runs))
    say(
        f"SQL and engine agree on all {n} conditions." if not wrong else f"SQL and engine DIFFER: {wrong[:5]}"
    )
    for s in v.suspects:
        file = {t for r in runs for t in r.ran if file_of(t) in {file_of(x) for x in s.tests}}
        if file:
            same = dominoes(url, runs, file) == pattern(runs, file)
            say(f"What fails after {file_of(s.tests[0])}, and because of which other failure: SQL and engine "
                f"{'agree' if same else 'DIFFER'}.")  # fmt: skip
            wrong += [] if same else ["dominoes"]
    alone = judge(read(url, project), estimate=v.more_runs is not None)
    say(f"The run table alone gives {'the same answer' if alone == v else 'ANOTHER answer'}.")
    return not wrong and alone == v


__all__ = ["check", "compare", "counts", "dominoes", "read", "rebuild"]
