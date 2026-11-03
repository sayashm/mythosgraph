export type EntityType = "Deity" | "Titan" | "Hero" | "MythologicalBeing" | "Person";

export interface Mention {
  name: string;
  type: EntityType;
  entity_id: string | null;
  count: number;
}

export interface ContextPassage {
  label: string;
  chunk_id: string;
  source_id: string;
  work: string;
  references: string[];
  score: number;
  cited: boolean;
  text: string | null;
  word_count: number | null;
  mentions: Mention[];
}

export interface ReviewError {
  type: string;
  severity: string;
  detail: string;
}

export interface PilotQuestion {
  id: string;
  category: "answerable" | "partial" | "out_of_scope";
  work: string | null;
  question: string;
  expected: string;
  where: string | null;
  answer: string;
  insufficient_evidence: boolean;
  verdict: "correct" | "partially_correct" | "incorrect";
  faithful: "yes" | "minor_issue" | "no";
  errors: ReviewError[];
  model: string;
  prompt_version: string;
  usage: { input_tokens: number; output_tokens: number };
  seconds: number;
  retrieved_candidates: number;
  question_mentions: Mention[];
  context: ContextPassage[];
}

export interface Source {
  source_id: string;
  work: string;
  title: string;
  author: string;
  translator: string | null;
  year: number;
  format: string;
  language: string;
  source_url: string;
  license: string | null;
  license_status: string;
  redistribution_status: string;
  text_shown: boolean;
}

export interface Claim {
  subject: string;
  subject_surface: string;
  subject_type: EntityType;
  predicate: "PARENT_OF" | "SIBLING_OF" | "SPOUSE_OF";
  object: string;
  object_surface: string;
  object_type: EntityType;
  passage_id: string;
  reference: string;
  source_id: string;
  passage_text: string | null;
}

export interface LiveCitationOrigin {
  chunk_id: string;
  rank: number;
  score: number;
  citation: {
    display: string;
    source: { source_id: string; title?: string; author?: string; translator?: string | null; year?: number; format?: string };
    references: string[];
    passages: { passage_id: string; reference: string; quote: string }[];
  };
}

export type LiveSource =
  | {
      label: string;
      kind: "vector";
      evidence_id: string;
      used_in_answer: boolean;
      data: { text: string; text_sha256: string; origins: LiveCitationOrigin[] };
    }
  | {
      label: string;
      kind: "graph";
      evidence_id: string;
      used_in_answer: boolean;
      data: {
        source: { source_id: string; catalog_title?: string; catalog_author?: string; catalog_translator?: string };
        passage: { passage_id: string; reference?: string; page?: number | null; section?: string | null };
        claim: { claim_id: string; predicate: string; evidence_text: string };
      };
    };

export interface LiveEntity {
  entity_id: string;
  canonical_name?: string;
  entity_type?: string;
}

export interface LiveAnswer {
  schema_version: "1.0";
  question: string;
  Answer: {
    text: string | null;
    status: "answered" | "insufficient_evidence" | "invalid_output";
    valid: boolean;
    insufficient_evidence: boolean;
    statements: { text: string; kind: string; evidence_labels: string[]; support_quotes: { label: string; text: string }[] }[];
    limitations: string[];
  };
  Sources: LiveSource[];
  Entities: LiveEntity[];
  Relationships: { claim_id: string; subject_id: string; predicate: string; object_id: string; evidence_label: string }[];
  Conflicts: {
    link_id: string;
    kind: "CONTRADICTS" | "ALTERNATIVE_ACCOUNT";
    review: { reviewer_id: string; reviewed_at: string; rationale: string };
    accounts: { label: string; claim_id: string; subject: LiveEntity; predicate: string; object: LiveEntity }[];
    resolution: "unresolved_accounts_preserved";
  }[];
  Retrieval: {
    incomplete: boolean;
    upstream_status: { graph?: string; vector?: string };
    paths: { ancestor_id?: string; supporting_paths: { entity_ids: string[]; evidence_ids: string[] }[] }[];
    entity_linking?: { status?: string; mentions?: { text: string; status: string; entity_id: string | null; candidate_ids: string[] }[] };
  };
  Generation: { model?: string | null; prompt_version?: string; semantic_review_required?: boolean };
}
