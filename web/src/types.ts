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
