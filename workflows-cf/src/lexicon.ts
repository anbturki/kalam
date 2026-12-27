import type { Sql } from "./db";
import { phraseKeyPattern } from "./domain/coverage";
import { normalize } from "./domain/normalize";

export const COLLECTION = { OWN: "own", REFERENCE: "reference" } as const;
type Collection = (typeof COLLECTION)[keyof typeof COLLECTION];

export type PhraseSample = { collection: Collection; text: string };
export type PhraseHits = { phrase: string; total: number; own: number; reference: number; samples: PhraseSample[] };

function toCollection(value: string): Collection {
  return value === COLLECTION.OWN ? COLLECTION.OWN : COLLECTION.REFERENCE;
}

export async function wordCounts(sql: Sql, words: string[]): Promise<Map<string, number>> {
  const rows = await sql`
    select w, count(*)::int as n
    from chunks c, regexp_split_to_table(c.key, '\\s+') as w
    where w in (select jsonb_array_elements_text(${sql.json(words)}))
    group by w`;
  return new Map(rows.map((row) => [String(row.w), Number(row.n)]));
}

export async function stemKnown(sql: Sql, words: string[]): Promise<Set<string>> {
  const rows = await sql`
    with q as (
      select w, unnest(tsvector_to_array(to_tsvector('arabic', w))) as stem
      from jsonb_array_elements_text(${sql.json(words)}) as w
    )
    select q.w from q
    where q.stem in (select word from ts_stat('select tsv from chunks'))
    group by q.w`;
  return new Set(rows.map((row) => String(row.w)));
}

export async function phraseHits(sql: Sql, phrase: string, limit: number): Promise<PhraseHits> {
  const pattern = phraseKeyPattern(normalize(phrase));
  const totalRows = await sql`
    select coalesce(t.collection, ${COLLECTION.REFERENCE}) as collection, coalesce(sum(regexp_count(c.key, ${pattern})), 0)::int as n
    from chunks c left join transcripts t on t.video_id = c.video_id
    where c.key ~ ${pattern}
    group by 1`;
  const sampleRows = await sql`
    select c.text, coalesce(t.collection, ${COLLECTION.REFERENCE}) as collection
    from chunks c
    join videos v on v.id = c.video_id
    left join transcripts t on t.video_id = c.video_id
    where c.key ~ ${pattern}
    order by (coalesce(t.collection, ${COLLECTION.REFERENCE}) = ${COLLECTION.OWN}) desc, regexp_count(c.key, ${pattern}) desc, c.id
    limit ${limit}`;
  const totals = new Map(totalRows.map((row) => [String(row.collection), Number(row.n)]));
  const own = totals.get(COLLECTION.OWN) ?? 0;
  const reference = totals.get(COLLECTION.REFERENCE) ?? 0;
  return {
    phrase,
    total: own + reference,
    own,
    reference,
    samples: sampleRows.map((row) => ({ collection: toCollection(String(row.collection)), text: String(row.text) })),
  };
}
