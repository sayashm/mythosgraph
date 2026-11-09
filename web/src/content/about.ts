export const ABOUT = {
  name: "Sajjad Ayashm",
  initials: "SA",
  role: "AI Engineer",
  location: null as string | null,
  bio: "I hold a master's degree in Statistical Data Analysis and focus on data engineering, retrieval-augmented generation, and evidence-grounded AI systems. MythosGraph brings those interests together in a working pipeline with source provenance, evaluation, and a browsable frontend.",
  why: "I built MythosGraph to understand how vector retrieval, knowledge graphs, and hybrid RAG work in practice. Greek mythology makes the tradeoffs visible: names vary across editions, accounts can disagree, and a convincing answer still needs evidence. Building and evaluating the system taught me how to trace answers to passages, test retrieval quality, and show clearly when evidence is limited.",
  links: [
    { label: "GitHub", url: "https://github.com/sayashm" },
    { label: "LinkedIn", url: "https://www.linkedin.com/in/sajjad-ayashm/" },
    { label: "Email", url: null as string | null },
  ],
  skills: [
    "Python",
    "Retrieval-Augmented Generation",
    "Vector search (Qdrant)",
    "Knowledge graphs (Neo4j)",
    "LLM evaluation",
    "Data pipelines",
    "Testing & CI (pytest, Ruff)",
  ],
};
