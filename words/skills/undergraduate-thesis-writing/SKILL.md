---
name: undergraduate-thesis-writing
description: Generate or revise a Chinese undergraduate thesis from a project repository, paper PDFs, and an existing thesis template. Use when Codex needs to turn research code and one or more papers into a school-style thesis draft, expand rough chapter outlines, replace placeholders, keep claims consistent with source materials, and clearly mark any facts that still require student confirmation.
---

# Undergraduate Thesis Writing

Use this skill to turn local project artifacts into a complete Chinese undergraduate thesis draft with clear evidence boundaries.

## Workflow

1. Inventory local sources first.
   - Check for thesis templates such as `.docx`, supporting papers such as `.pdf`, and project materials such as `README`, experiment scripts, source code, and comments.
   - Treat the local repository and bundled papers as the primary source of truth.
2. Build a thesis frame before writing.
   - Prefer a Chinese undergraduate structure: `Title` -> `Chinese Abstract` -> `Keywords` -> `Abstract` -> `Keywords` -> `Chapter 1 Introduction` -> `Chapter 2 Literature Review` -> `Chapter 3 System Design and Methods` -> `Chapter 4 Implementation and Evaluation` -> `Chapter 5 Conclusion and Future Work` -> `References`.
   - If an existing `.docx` already contains chapter styles or school formatting, reuse its hierarchy where practical.
3. Separate source-backed facts from inferred statements.
   - Use paper-backed facts for method names, datasets, hardware, software versions, numeric speedups, and claimed contributions.
   - Use repository-backed facts for implementation details, interfaces, module boundaries, and engineering workflow.
   - If something is not directly supported by the paper or repository, write conservatively and mark it as `[TO CONFIRM: ...]` instead of inventing details.
4. Rewrite for thesis style rather than translating the paper verbatim.
   - Explain key concepts in plain academic Chinese: `BVH`, `RT Core`, `OptiX`, `GAS`, `IAS`, `Ray Multicast`, `Instancing`.
   - Expand motivation, related work, and implementation rationale so the text reads like a thesis, not a conference-paper translation.
   - Keep claims measured and avoid exaggerated language.
5. Produce deliverables in an editable form.
   - Prefer a master draft in Markdown or plain text plus a `.docx` draft when document tooling is available.
   - Leave the final school-specific items clearly marked if they cannot be inferred locally, such as student ID, advisor name, exact formatting rules, or unreported reproduction numbers.

## Writing Rules

- Use formal Chinese academic prose.
- Keep paragraphs coherent and moderately short.
- Replace placeholders, `TODO`, and example-only language before delivery.
- Do not fabricate experimental numbers, hardware models, or citations.
- If the thesis is based on a single core paper, state that the design is "based on the method proposed in the paper and expanded with the local project implementation" instead of implying an entirely new algorithm.
- When discussing experiments, distinguish:
  - `paper-reported results`
  - `repository-provided reproducible setup`
  - `results not yet locally reproduced by the student`

## Chapter Guidance

### Introduction

- Explain the growth of spatial data and the limitations of traditional CPU or software-GPU traversal.
- Introduce RT cores as hardware accelerators for BVH traversal.
- State the thesis goal as building or analyzing a spatial indexing library based on RT cores.

### Literature Review

- Cover traditional spatial indexes, GPU-based spatial query methods, and RT-core repurposing work.
- Compare at least three lines of work: classical tree indexes, software-GPU methods, and RT-core methods.
- End with a gap analysis that motivates the thesis.

### System Design and Methods

- Describe the overall architecture, data flow, and query pipeline.
- Explain how point queries, range-contains queries, and range-intersects queries are transformed into ray-tracing problems.
- Explain load balancing and mutability separately.

### Implementation and Evaluation

- Use repository and paper facts for environment, dependencies, datasets, and interfaces.
- Prefer table-style summaries for datasets, baselines, and experiment settings.
- If only paper-reported numbers are available, attribute them as reported results instead of implying fresh reproduction.

### Conclusion and Future Work

- Summarize achievements, limitations, and practical significance.
- Suggest realistic next steps such as broader geometry support, stronger update strategies, or full local reproduction.

## Resources

- Read [references/librts-thesis-context.md](references/librts-thesis-context.md) when the thesis topic is RT-core-based spatial indexing or the `PPoPPAE` / `RTSpatial` repository.
