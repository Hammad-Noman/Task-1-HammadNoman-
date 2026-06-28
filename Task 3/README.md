# The Knowledge Analyst — Citation-Enforced RAG Workflow

A reference implementation and methodology for answering questions about legal contracts
**without hallucination** — every claim is grounded in retrieved source text and carries a
`[§Section · p.Page]` citation back to the document.

Built around a mock 47-page Master Service Agreement between **Meridian Software Inc.** (Customer)
and **Nexus Cloud Partners LLC** (Vendor).

---

## Why this exists

Retrieval-Augmented Generation (RAG) solves one specific problem: an AI model answering from memory
will sometimes invent plausible-sounding facts (hallucination). RAG fixes this by forcing the model
to answer **only from text it can point to**, retrieved fresh from the actual document at query
time — not from what it learned during training.

For a law firm, this distinction is the entire value proposition. A wrong fact in a contract summary
isn't a minor error — it's malpractice risk.

---

## Contents

| File | Description |
|---|---|
| `README.md` | This document — the complete workflow and methodology |
| `mock_contract_meridian_nexus.md` | The sample Master Service Agreement used throughout |
| `summary_dashboard.html` | Interactive dashboard auto-extracting Risks / Dates / Stakeholders (Stage 4) |

> **Quick start:** open `summary_dashboard.html` in any browser — no server or dependencies required.

---

## The Workflow — 4 Stages

```
[ 47-page contract PDF ]
        ↓
[ Stage 1: Chunking & Indexing ]
        ↓
[ Stage 2: Retrieval ]
        ↓
[ Stage 3: Citation-Enforced Generation ]
        ↓
[ Stage 4: Dashboard Extraction ]
```

---

## Stage 1 — Document Ingestion & Chunking

A 47-page contract is too long to search character-by-character. It gets split into overlapping
chunks so any single clause can be retrieved on its own, with its page number preserved as metadata.

### Chunking strategy

| Parameter | Value | Reason |
|---|---|---|
| Chunk size | ~400–600 tokens | Small enough to be precise, large enough to keep a clause intact |
| Overlap | 50–100 tokens | Prevents a clause from being split exactly at a chunk boundary |
| Split boundary | Section headers (§) | Legal documents are already structured by clause — split on that structure |
| Metadata per chunk | Page, Article, Section number | This metadata is what makes citation possible later |

### Example chunks from the mock contract

```json
[
  {
    "chunk_id": "c047",
    "text": "§12.3 Vendor's total aggregate liability arising out of or related to this Agreement, whether in contract, tort, or otherwise, shall not exceed the fees paid by Customer in the immediately preceding calendar month.",
    "metadata": { "article": "12", "section": "12.3", "page": 31, "title": "Limitation of Liability" }
  },
  {
    "chunk_id": "c048",
    "text": "§12.5 The limitation in §12.3 does not apply to: (a) breaches of confidentiality under Article 17; (b) indemnification obligations under Article 20.",
    "metadata": { "article": "12", "section": "12.5", "page": 32, "title": "Limitation of Liability" }
  },
  {
    "chunk_id": "c062",
    "text": "§15.2 Any enhancements, features, or modifications co-developed by the parties during the term of this Agreement shall be jointly owned by both parties...",
    "metadata": { "article": "15", "section": "15.2", "page": 35, "title": "Intellectual Property" }
  }
]
```

This is the structure a production system stores in a vector database (Chroma, Pinecone, FAISS).
Each chunk is embedded into a vector, and the metadata travels with it permanently — so when a chunk
is retrieved, the page number comes along automatically.

---

## Stage 2 — Retrieval

At query time:

1. The user asks: *"What is the liability cap if there's a data breach?"*
2. That question is embedded into the same vector space as the document chunks.
3. The system finds the chunks whose vectors are closest in meaning — typically the top 3–5 matches.
4. This retrieves chunks `c047` and `c048` (the two liability clauses) — even though the user never
   used the words "liability cap" verbatim.

This is what makes RAG more powerful than keyword search (Ctrl+F): it retrieves by *meaning*, not
exact word match. "Data breach liability" correctly surfaces a clause that only says "aggregate liability."

### Retrieval prompt template

```
RETRIEVED CONTEXT (do not use any information outside what is provided below):

[CHUNK c047 — §12.3, Page 31]
Vendor's total aggregate liability arising out of or related to this Agreement...
shall not exceed the fees paid by Customer in the immediately preceding calendar month.

[CHUNK c048 — §12.5, Page 32]
The limitation in §12.3 does not apply to: (a) breaches of confidentiality under
Article 17; (b) indemnification obligations under Article 20.

USER QUESTION: What is the liability cap if there's a data breach?
```

This retrieved-context-plus-question structure is the actual mechanism that prevents hallucination —
the model is denied access to its general training knowledge and restricted to only what's pasted
above the question.

---

## Stage 3 — Citation-Enforced Generation

The core prompt-engineering deliverable. This system prompt forces citations and prevents hallucination.

### Master System Prompt

```
You are a legal document analysis assistant. You answer questions about contracts
using ONLY the retrieved context provided to you. You never use outside knowledge,
training data, or assumptions about standard contract language.

MANDATORY RULES:

1. CITATION REQUIREMENT: Every factual claim you make must be followed by a citation
   in this exact format: [§SECTION · p. PAGE]. If a sentence contains 3 facts from
   3 different sections, cite all 3.

2. NO-HALLUCINATION RULE: If the retrieved context does not contain the answer,
   you must respond: "The provided document sections do not contain information
   to answer this question." Do NOT guess, infer beyond what is stated, or fill
   gaps with general legal knowledge.

3. NO PARAPHRASE DRIFT: When citing a number, date, or defined term, use the exact
   figure from the source text. Do not round, approximate, or "clean up" numbers.

4. CONFLICTING CLAUSES: If two retrieved chunks appear to conflict, state the
   conflict explicitly rather than resolving it silently. Example: "§9.1 states
   X, however §9.4 qualifies this by stating Y [§9.1 · p.22, §9.4 · p.23]."

5. CALCULATIONS: If asked to calculate something (e.g. total contract value,
   penalty amounts), show your arithmetic step by step and cite the source
   number for every input to the calculation.

6. SCOPE LIMIT: If asked a question unrelated to the contract (e.g. general legal
   advice not grounded in this document), decline and clarify that you only
   answer questions about the provided document.
```

### Example: correctly-cited answer

**Query:** "What is the liability cap if there is a data breach?"

> The contract limits Vendor's total aggregate liability to the fees paid by Customer in the
> immediately preceding calendar month [§12.3 · p.31]. Based on the annual fee of $770,000 stated
> elsewhere in the contract [§7.1 · p.17], the monthly fee is approximately $64,166, making that the
> effective liability cap. Note that this limitation does not apply to breaches of confidentiality or
> indemnification obligations [§12.5 · p.32], but the exclusion does not explicitly carve out data
> breaches caused by gross negligence — this is a gap worth flagging to the client.

Every fact has a citation, the calculation is shown, and the model flags an ambiguity rather than
resolving it confidently on its own.

### Example: correct refusal (testing the no-hallucination rule)

**Query:** "What is the penalty if Meridian misses a payment by 6 months?"

> The provided document sections specify that late payments accrue interest at 1.5% per month
> [§7.4 · p.19], but do not contain a specific penalty provision for a payment that is 6 months late
> beyond this ongoing interest accrual. If a different penalty exists elsewhere in the contract, it
> was not present in the retrieved sections — please confirm by searching Article 7 in full.

The model says what it knows, cites it, and is explicit about what it does *not* know rather than
inventing a plausible-sounding penalty clause.

---

## Stage 4 — Summary Dashboard Extraction

Three extraction prompts auto-populate the **Risks / Dates / Stakeholders** dashboard
(see `summary_dashboard.html` for the live, interactive version).

### Risk Extraction Prompt

```
Read the full contract context provided. Extract every clause that represents a
business risk to Meridian Software Inc. (the Customer). For each risk found:

1. State the risk in one sentence, in plain English (not legal jargon)
2. Cite the exact section and page [§X.X · p.XX]
3. Rate severity: HIGH (financial/legal exposure with no cap or remedy),
   MEDIUM (exposure exists but is capped or has a remedy), LOW (standard/expected term)
4. Recommend one concrete negotiation point

Look specifically for: uncapped liability, unilateral rights granted to only one
party, automatic renewals, broad indemnification, vague defined terms that could
be interpreted multiple ways, and one-sided termination rights.
```

### Date Extraction Prompt

```
Read the full contract context provided. Extract every date, deadline, or
time-bound obligation. For each one found:

1. State what happens on or by that date
2. Cite the exact section and page
3. Calculate how many days from today's date that deadline falls (flag anything
   under 60 days as urgent)
4. Note if the deadline is calculated FROM another date in the contract (e.g.
   "90 days before renewal") — show the calculation explicitly

Output in chronological order, earliest date first.
```

### Stakeholder Extraction Prompt

```
Read the full contract context provided. Extract every named organization and
individual mentioned. For each one:

1. Full name
2. Role/relationship to the contract (party, signatory, guarantor, notice
   recipient, escrow agent, etc.)
3. Cite the exact section and page where they are named
4. Note any obligations specifically tied to that person/entity

Separate the output into two groups: Organizations, and Individuals.
```

---

## Why this architecture prevents hallucination

| Hallucination Risk | How This Workflow Prevents It |
|---|---|
| Model invents a clause that doesn't exist | Retrieval restricts the model to only retrieved chunks — it has nothing else to draw from |
| Model misremembers a number | "No paraphrase drift" rule forces exact figures from source text |
| Model fills a gap with generic legal knowledge | "No-hallucination rule" forces an explicit "not found" response |
| Model resolves a contradiction silently | "Conflicting clauses" rule forces explicit flagging instead of silent resolution |
| User can't verify any claim | Every sentence carries a `[§ · page]` citation back to source |

---

## From simulation to production

This methodology is proven in a chat/artifact simulation. A deployable version would add:

1. **Real PDF parsing** — `pdfplumber` or `unstructured` to extract text and preserve true page
   boundaries (scanned PDFs need OCR via Tesseract first).
2. **A real vector database** — ChromaDB (free, local) or Pinecone (hosted) to store embeddings at
   scale across hundreds of contracts.
3. **An embedding model** — OpenAI `text-embedding-3-small` or a local model like `all-MiniLM-L6-v2`.
4. **A retrieval API** — a small FastAPI service that embeds a question, queries the vector DB, and
   forwards the top chunks to the model with the citation-enforcing system prompt above.
5. **A real frontend** — the dashboard rendered as a web app (React) with file-upload support, rather
   than a static artifact.

Estimated build: roughly 2–3.5 hours, mostly bottlenecked by local embedding speed on CPU.
