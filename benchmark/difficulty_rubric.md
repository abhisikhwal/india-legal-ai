# Benchmark Difficulty Rubric

**Version:** Phase 3B  
**Applies to:** `benchmark/candidates.jsonl` field `difficulty`

---

## Rubric Summary

| Level  | Lexical overlap | Phrasing          | Targets | Distractor risk |
|--------|-----------------|-------------------|---------|-----------------|
| easy   | High (≥50%)     | Direct/legal      | 1       | Low             |
| medium | Moderate        | Paraphrase/legal  | 1–2     | Medium          |
| hard   | Low/none        | Colloquial/indirect/cross-ref | 1+ | High |

---

## EASY

A candidate is classified **easy** when ALL of the following hold:

1. **Lexical overlap**: The query shares ≥ 50% of content words with the target section heading or first sentence.
2. **Direct legal vocabulary**: The query uses the legal concept name from the section (e.g., "punishment for murder", "definition of robbery").
3. **Single unambiguous target**: There is exactly one expected_targets entry and no closely competing sections.
4. **Trigger-phrase coverage**: The query would likely trigger the intent router correctly (i.e., `expected_intent ≠ rag` for conceptually intent-specific queries).
5. **No colloquial language**: The query uses the same register as the statute.

### Examples of EASY

- `"Punishment for murder"` → IPC §302 (direct trigger, single target)
- `"Definition of robbery"` → IPC §390 (definition trigger, unambiguous)
- `"Right to education under the Constitution"` → Article 21A (direct concept name)

---

## MEDIUM

A candidate is classified **medium** when at least ONE of the following holds:

1. **Paraphrase**: The query meaningfully rephrases the concept with different vocabulary but the legal category is still recognisable.
2. **Legal vocabulary with ambiguity**: The query uses legal terms but could plausibly match a related section.
3. **Indirect legal phrasing**: The query describes the legal effect but names the category (e.g., "minimum sentence for rape" → §376 but phrasing differs).
4. **Two expected targets**: Multi-section answers (e.g., §101+§102) where both are needed.
5. **Routes to `rag` intent**: The query semantically matches a specific section but does not trigger the intent router's regex patterns.

### Examples of MEDIUM

- `"When can police arrest a person without a warrant?"` → CrPC §41 (paraphrase, routes to rag)
- `"What maternity leave is a woman worker entitled to?"` → Maternity Act §5 (paraphrase)
- `"Maximum punishment for robbery that includes murder"` → IPC §395 with aggravated clause

---

## HARD

A candidate is classified **hard** when at least ONE of the following holds:

1. **Colloquial/implicit language**: The query uses everyday language without legal vocabulary (e.g., "How long can someone be jailed for stealing?" → IPC §379).
2. **Cross-reference required**: The query explicitly asks about the relationship between two sections or Acts, or requires knowledge of both to answer.
3. **Spelling variation**: The query contains a deliberate spelling error in a key legal term (task_type=typo).
4. **Strong distractor sections**: Multiple sections in the corpus could plausibly answer the query; retrieval must rank the correct one at position 1.
5. **Indirect scenario**: The query describes a situation or outcome without naming the legal category (e.g., "If someone tries to kill but fails what section applies?" → §307).
6. **Ambiguity**: The query legitimately maps to two or more sections with equal plausibility.
7. **No-answer challenge**: A defensible no-answer case where plausible-sounding sections exist in the corpus but genuinely do not answer the question.
8. **Legislative transition**: The query asks about the relationship between superseded and current legislation (IPC vs BNS).

### Examples of HARD

- `"If someone tries to kill but fails what section applies"` → IPC §307 (indirect, colloquial)
- `"What happens legally when a bride dies within 7 years of marriage due to burns"` → §304B (indirect scenario)
- `"Difference between murder and culpable homicide"` → §299 + §300 (cross-reference)
- `"Defenition of robbery"` (typo) → §390 (typo in key term)
- `"What are the grounds for divorce under Muslim personal law?"` → no-answer (Muslim law not indexed)

---

## Classification Notes

- **Query length is NOT a proxy for difficulty.** A short colloquial query can be harder than a long precise one.
- **Expected intent routing does NOT determine difficulty.** A query that routes to `rag` is not automatically harder.
- **Difficulty reflects retrieval challenge**, not legal complexity.
- **Review reclassification**: All difficulty labels are marked `verification_status=candidate` until human-verified. Reviewers should reclassify using this rubric.

---

## Taxonomy Mapping

| task_type       | Typical difficulty |
|-----------------|--------------------|
| direct          | easy               |
| paraphrase      | medium             |
| colloquial      | hard               |
| indirect        | hard               |
| typo            | medium–hard        |
| cross_reference | hard               |
| ambiguous       | hard               |
| no_answer       | hard               |
