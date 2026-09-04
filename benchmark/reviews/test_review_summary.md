# Held-out Test Pack — AI-assisted Source Review

This review checks whether each proposed held-out record is supported by the statutory evidence supplied in the review pack. It is not a legal opinion and is not human/legal-expert verification.

- Records reviewed: **65**
- APPROVE: **30**
- EDIT: **20**
- REJECT: **13**
- UNCERTAIN: **2**

## Records requiring action

### EDIT

- **c007** — What constitutes cruelty by husband under IPC?
  - Query is broader than the supplied excerpt. Suggested query: "What offence covers a husband or his relative subjecting a woman to cruelty under IPC?" Keep IPC §498A and offence_scope.
- **c008** — Punishment for harassment of wife by husband and in-laws
  - Use "cruelty" rather than generic "harassment" unless the omitted statutory explanation is included. Suggested query: "What is the punishment for cruelty to a wife by her husband or his relatives?" Keep IPC §498A.
- **c011** — What section covers an employee misusing funds entrusted by employer
  - Query asks what provision covers misuse of entrusted funds. IPC §405 directly answers that; §406 is only the punishment provision. Make §405 the sole expected target, or broaden the query to ask for both offence and punishment.
- **c019** — Definition of kidnapping under IPC
  - IPC §359 excerpt states the two kinds of kidnapping rather than defining each. Suggested query: "What are the two kinds of kidnapping under IPC?" Keep §359.
- **c045** — What is the minimum sentence for a sexual offence against a woman under IPC
  - The phrase "a sexual offence against a woman" is too broad for IPC §376. Suggested query: "What is the minimum sentence for rape under IPC §376?" Keep penalty_min.
- **c073** — What is the punishment for possession of drugs for personal consumption
  - NDPS §27 excerpt is about consumption, while the query says possession for personal consumption. Suggested query: "What is the punishment for consumption of a narcotic drug or psychotropic substance?" Keep §27.
- **c091** — Right to free education under the Constitution
  - The supplied evidence only states "Right to education" and does not support the stronger wording "free education." Suggested query: "Which constitutional provision addresses the right to education?" Keep Article 21A; statute_text would be a cleaner expected intent.
- **c094** — Who can invoke the right to constitutional remedies under Article 32
  - The excerpt supports the remedy guaranteed by Article 32 but does not establish "who" may invoke it. Suggested query: "What remedy does Article 32 guarantee for enforcement of fundamental rights?" Keep Article 32.
- **c110** — Powers of the Competition Commission to investigate anti-competitive agreements
  - Competition Act §19 directly supports the Commission inquiry power. §26 is procedure following §19 and its supplied evidence is only a heading. For this query, use §19 as the sole expected target; alternatively broaden the query to ask about both inquiry power and procedure.
- **c117** — When is secondary evidence admissible under the Evidence Act?
  - For "when is secondary evidence admissible," §65 directly answers the question. §63 merely defines secondary evidence and should not count as an alternative hit. Make §65 the sole expected target.
- **c118** — What is the time limit to file a civil suit for breach of contract in India
  - The actual time limit is supplied by Limitation Act entry §55. §3 is only the general bar of limitation and should not count as an alternative hit for this query. Make §55 the sole expected target.
- **c122** — When can a contract be specifically enforced by court?
  - The supplied evidence is only the heading "Specific performance in respect of contracts" and does not show the conditions implied by "when." Suggested query: "Which provision governs specific performance of contracts?" Keep §10; statute_text is a cleaner expected intent.
- **c124** — Appeals to High Court under the Code of Civil Procedure
  - CPC §96 supports appeals from original decrees, but the excerpt says appeal lies to the court authorized to hear appeals, not necessarily the High Court. Suggested query: "When does an appeal lie from an original decree under the CPC?"
- **c143** — What is the fair use exception in copyright law in India?
  - "Fair use" is broader/less precise than the supplied statutory wording. Suggested query: "Which acts are not considered copyright infringement under Indian law?" Keep Copyright Act §52.
- **c152** — What compensation can a consumer claim for defective goods?
  - Consumer Protection Act §38 supports complaint procedure, not the compensation/remedies asked for. Suggested query: "What procedure does the District Commission follow after admitting a complaint about defective goods?" Change expected_intent to procedure.
- **c154** — What constitutes a dishonoured cheque offence under the Negotiable Instruments Act?
  - For the general dishonoured-cheque offence, §138 is the direct target. §141 is limited to offences by companies and should not count as an alternative hit unless the query mentions a company. Keep §138 only.
- **c155** — My tenant wrote me a cheque that bounced — what can I do legally
  - The query asks what the person can do procedurally, but the supplied §138 evidence defines the offence. Suggested query: "When does a bounced cheque amount to an offence under the Negotiable Instruments Act?" Keep §138 and change expected_intent to offence_scope.
- **c163** — Penalty for concealment of income under Income Tax Act
  - The supplied evidence is only the §271 heading and does not state the actual penalty. Suggested query: "Which provision addresses concealment of income under the Income Tax Act?" Keep §271; statute_text is a cleaner expected intent.
- **c180** — How long can someone be locked up for forcing another person into marriage
  - IPC §366 specifically concerns kidnapping/abducting a woman to compel marriage. Suggested query: "How long can someone be imprisoned for kidnapping or abducting a woman to compel her marriage?" Keep §366.
- **c189** — What rights does a transgender person have under Indian law?
  - The broad query "What rights does a transgender person have under Indian law?" could be partly answered from general constitutional provisions even if the specific Act is absent. Suggested no-answer query: "What rights are provided by the Transgender Persons (Protection of Rights) Act 2019?" Keep it no-answer only if that Act remains absent from the corpus.

### REJECT

- **c012** — What is the definition of grievous hurt?
  - Supplied source for IPC §320 is mismatched: the title/excerpt concerns hurt used to extort a confession/restoration of property, not the definition of grievous hurt. Do not use until the source chunk is corrected.
- **c057** — Can anticipatory bail be cancelled?
  - The supplied §438 excerpt concerns grant of anticipatory bail, not cancellation. The query is not supported by the proposed target/evidence.
- **c084** — What does the right to equality mean under the Constitution?
  - The proposed Constitution §14 source chunk is wrong: the supplied title/excerpt concerns administration of justice in autonomous districts, not equality before law.
- **c125** — What is the legal notice period for retrenching a worker?
  - The §25F source chunk is corrupted/misaligned and contains an amendment note leading into §25FF rather than the retrenchment notice requirement.
- **c128** — What are the provident fund contribution obligations for employers?
  - The EPF §6 source chunk is misaligned: the excerpt concerns Board of Trustees accounting duties, not employer contribution obligations.
- **c129** — Definition of workman under the Industrial Disputes Act
  - The Industrial Disputes Act §2 source chunk is misaligned and does not contain the definition of workman.
- **c130** — Compensation for injury at workplace under Indian law
  - Code on Social Security §57 excerpt concerns compulsory insurance for gratuity liability, not compensation for workplace injury.
- **c133** — Can a worker claim compensation for an occupational disease?
  - Proposed §§57 and 61 concern gratuity insurance and maternity benefit, not compensation for occupational disease.
- **c136** — What activities are prohibited under the Wildlife Protection Act?
  - Wildlife Act §9 source chunk is dominated by amendment/permit text and does not reliably support the broad query about prohibited activities.
- **c145** — Requirements for filing a patent application in India
  - Patent Act §§6-7 source chunks are misaligned amendment/definition text and do not support requirements for filing a patent application.
- **c157** — Can the government attach property suspected of being proceeds of money laundering?
  - PMLA §5 source chunk is misaligned and shows an amendment note/§12AA material rather than attachment of proceeds of crime.
- **c165** — What are the conditions for a valid Hindu marriage?
  - Hindu Marriage Act §5 source chunk is misaligned and does not set out the conditions for a Hindu marriage.
- **c179** — What criminal law covers someone who spreads false information about a product to harm a competitor
  - IPC §499 evidence concerns imputations about a person/reputation. The query is framed around false information about a product, and §500 is a punishment provision. The proposed targets do not cleanly support this query as written.

### UNCERTAIN

- **c052** — What happens if police refuse to register an FIR
  - CrPC §154 is plausible, but the supplied excerpt shows only subsection (1) and does not show the remedy when police refuse to register/record the information. Need the relevant later subsection in the evidence before approving.
- **c153** — Punishment for dishonour of a cheque under Indian law
  - NI Act §138 is clearly the dishonoured-cheque provision, but the supplied excerpt does not include the punishment language. Need an excerpt containing the penalty before approving this punishment query.
