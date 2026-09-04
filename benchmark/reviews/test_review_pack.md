# Held-out Test Review Pack
Source/label review only for the **65 proposed held-out test records**.

- Do **not** use this pack to tune retrieval.
- Do **not** run the retriever against these queries for review.
- Leave `review_decision` / `review_notes` / `reviewed_by` blank until human review.
- Do **not** auto-set `human_verified`.

Counts: **60 answerable**, **5 no-answer** (total **65**).

---
## c007 — ANSWERABLE
**Query:** What constitutes cruelty by husband under IPC?

| Field | Value |
|---|---|
| expected_intent | `offence_scope` |
| router_prediction | `offence_scope` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__498A` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `498A`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Husband or relative of husband of a woman subjecting her to  
- **source_text_sha256:** `9e620f040f376ae5f55f8d7f4be2b9633854e47109173060fbeb18778e6f7a47`  
- **source_chunk_id:** `b92d454655e7570f954676d1fc7e450f`  

**Source excerpt:**

> Husband or relative of husband of a woman subjecting her to cruelty.--Whoever, being the husband or the relative of the husband of a woman, subjects such woman to cruelty shall be punished with imprisonment for a term which may extend to three years and shall also be liable to fine.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c008 — ANSWERABLE
**Query:** Punishment for harassment of wife by husband and in-laws

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `punishment` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__498A` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `498A`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Husband or relative of husband of a woman subjecting her to  
- **source_text_sha256:** `9e620f040f376ae5f55f8d7f4be2b9633854e47109173060fbeb18778e6f7a47`  
- **source_chunk_id:** `b92d454655e7570f954676d1fc7e450f`  

**Source excerpt:**

> Husband or relative of husband of a woman subjecting her to cruelty.--Whoever, being the husband or the relative of the husband of a woman, subjects such woman to cruelty shall be punished with imprisonment for a term which may extend to three years and shall also be liable to fine.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c009 — ANSWERABLE
**Query:** Define criminal breach of trust

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__405` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `405`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Criminal breach of trust.--Whoever, being in any manner  
- **source_text_sha256:** `3a657dd23209e65ccc663e968d42f5884dcfdd5242a3745df848e1b9d982180e`  
- **source_chunk_id:** `c421cd9597e539cb767d162de802d67e`  

**Source excerpt:**

> Criminal breach of trust.--Whoever, being in any manner entrusted with property, or with any dominion over property, dishonestly misappropriates or converts to his own use that property, or dishonestly uses or disposes of that property in violation of any direction of law prescribing the mode in which such trust is to be discharged, or of any legal contract, express or implied, which he has made touching the discharge of such trust, or wilfully suffers any other person so to do,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c010 — ANSWERABLE
**Query:** Punishment for criminal breach of trust

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `punishment` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__406` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `406`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Punishment for criminal breach of trust.--Whoever commits  
- **source_text_sha256:** `10b43034b7bcccae37362124df926e7a0cca4e72d7edde5e65dffdcec9500c75`  
- **source_chunk_id:** `b30bd537967b098e46d1d79af8e3c61a`  

**Source excerpt:**

> Punishment for criminal breach of trust.--Whoever commits criminal breach of trust shall be punished with imprisonment of either description for a term which may extend to three years, or with fine, or with both.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c011 — ANSWERABLE
**Query:** What section covers an employee misusing funds entrusted by employer

| Field | Value |
|---|---|
| expected_intent | `offence_scope` |
| router_prediction | `rag` |
| task_type | `indirect` |
| difficulty | `hard` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__405` |

### Target 1/2
- **Act:** `ipc_1860`  
- **Section:** `405`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Criminal breach of trust.--Whoever, being in any manner  
- **source_text_sha256:** `3a657dd23209e65ccc663e968d42f5884dcfdd5242a3745df848e1b9d982180e`  
- **source_chunk_id:** `c421cd9597e539cb767d162de802d67e`  

**Source excerpt:**

> Criminal breach of trust.--Whoever, being in any manner entrusted with property, or with any dominion over property, dishonestly misappropriates or converts to his own use that property, or dishonestly uses or disposes of that property in violation of any direction of law prescribing the mode in which such trust is to be discharged, or of any legal contract, express or implied, which he has made touching the discharge of such trust, or wilfully suffers any other person so to do,…

### Target 2/2
- **Act:** `ipc_1860`  
- **Section:** `406`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Punishment for criminal breach of trust.--Whoever commits  
- **source_text_sha256:** `10b43034b7bcccae37362124df926e7a0cca4e72d7edde5e65dffdcec9500c75`  
- **source_chunk_id:** `b30bd537967b098e46d1d79af8e3c61a`  

**Source excerpt:**

> Punishment for criminal breach of trust.--Whoever commits criminal breach of trust shall be punished with imprisonment of either description for a term which may extend to three years, or with fine, or with both.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c012 — ANSWERABLE
**Query:** What is the definition of grievous hurt?

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `definition` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__320` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `320`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Voluntarily causing hurt to extort confession or to compel  
- **source_text_sha256:** `a23998f346c2dd7c51127802826a785f789d4355de1cd6aa72680948a92670ae`  
- **source_chunk_id:** `82c18611230913d2e566714d85acc3d2`  

**Source excerpt:**

> Voluntarily causing hurt to extort confession or to compel restoration of property.--Whoever voluntarily causes hurt, for the purpose of extorting from the sufferer or from any person interested in the sufferer, any confession or any information which may lead to the detection of an offence or misconduct,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c013 — ANSWERABLE
**Query:** Punishment for causing grievous hurt

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `punishment` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__325` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `325`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Punishment for voluntarily causing grievous hurt.-Whoever,  
- **source_text_sha256:** `87b402de874490b9e6c974350b465e6793d407352a213420e2f54dfc55bd1a9d`  
- **source_chunk_id:** `d881d481e104ba56be2b9825275d1e9d`  

**Source excerpt:**

> Punishment for voluntarily causing grievous hurt.-Whoever, except in the case provided for by section 335, voluntarily causes grievous hurt, shall be punished with imprisonment of either description for a term which may extend to seven years, and shall also be liable to fine.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c019 — ANSWERABLE
**Query:** Definition of kidnapping under IPC

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `definition` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__359` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `359`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Kidnapping.--Kidnapping is of two kinds : kidnapping from  
- **source_text_sha256:** `07ebf73c9af79cb660d73041c51bfaaef62e54395ff05dd72b546ad4b04fa02c`  
- **source_chunk_id:** `f97b2bb315c65950aee51a8172e5b07f`  

**Source excerpt:**

> Kidnapping.--Kidnapping is of two kinds : kidnapping from 1*[India], and kidnapping from lawful guardianship.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c020 — ANSWERABLE
**Query:** Punishment for kidnapping from lawful guardianship

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `punishment` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__363` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `363`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Punishment for kidnapping.--Whoever kidnaps any person from  
- **source_text_sha256:** `a718a46eb6882609a0c0cb3f06079461763bc79999040cfdececd79837945257`  
- **source_chunk_id:** `1e05c79aac446f327aba9f2a5fde2eb3`  

**Source excerpt:**

> Punishment for kidnapping.--Whoever kidnaps any person from 1*[India] or from lawful guardianship, shall be punished with imprisonment of either description for a term which may extend to seven years, and shall also be liable to fine.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c024 — ANSWERABLE
**Query:** What is wrongful confinement?

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__340` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `340`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Wrongful confinement.--Whoever wrongfully restrains any  
- **source_text_sha256:** `a9fb3c3b6315ab8eb2093745e7de3894f17e00b1efd9686c860839664bb15ab7`  
- **source_chunk_id:** `5b5dc382069aa1bb48b5dfa2e12036d3`  

**Source excerpt:**

> Wrongful confinement.--Whoever wrongfully restrains any person in such a manner as to prevent that person from proceeding beyond certain circumscribing limits, is said "wrongfully to confine" that person. Illustrations (a) A causes Z to go within a walled space, and locks Z. Z is thus prevented from proceeding in any direction beyond the circumscribing line of wall. A wrongfully confines z.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c025 — ANSWERABLE
**Query:** Punishment for wrongful confinement

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `punishment` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__342` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `342`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Punishment for wrongful confinement.--Whoever wrongfully  
- **source_text_sha256:** `4d5ae5d0672dc0ab821d466f2886eae4dc0cc9b560db93e5a6d299b32bc6dcf8`  
- **source_chunk_id:** `732d1cdaffa26bd7f9e9b4d62ca62207`  

**Source excerpt:**

> Punishment for wrongful confinement.--Whoever wrongfully confines any person shall be punished with simple imprisonment of either description for a term which may extend to one year, or with fine which may extend to one thousand rupees, or with both.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c036 — ANSWERABLE
**Query:** What makes cheating a criminal offence with imprisonment up to 7 years

| Field | Value |
|---|---|
| expected_intent | `offence_scope` |
| router_prediction | `rag` |
| task_type | `indirect` |
| difficulty | `hard` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__420` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `420`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Cheating and dishonestly inducing delivery of property.-­  
- **source_text_sha256:** `50f08590014433495523b8fdff9c7253782480ccd953ce42f4f91ac1f746cfb2`  
- **source_chunk_id:** `698b2d23b61d5c45160b34d189b5078e`  

**Source excerpt:**

> Cheating and dishonestly inducing delivery of property.-­ Whoever cheats and thereby dishonestly induces the person deceived to deliver any property to any person, or to make, alter or destroy the whole or any part of a valuable security, or anything which is signed or sealed, and which is capable of being converted into a valuable security, shall be punished with imprisonment of either description for a term which may extend to seven years, and shall also be liable to fine.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c044 — ANSWERABLE
**Query:** Punishment for rape

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `punishment` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__376` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `376`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Punishment for rape.--(1) Whoever, except  
- **source_text_sha256:** `6caf6126bd3cdcbf450dfbb4e3d4fe5d93e4b158bf0801aa0c8749c8187f4202`  
- **source_chunk_id:** `eb83e9a0075186f714bfe2b1aa81a1cd`  

**Source excerpt:**

> Punishment for rape.--(1) Whoever, except in the cases provided for by sub-section (2), commits rape shall be punished with imprisonment of either description for a term which shall not be less than seven years but which may be for life or for a term which may extend to ten years and shall also be liable to fine unless the woman raped is his own wife and is not under twelve years of age, in which case,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c045 — ANSWERABLE
**Query:** What is the minimum sentence for a sexual offence against a woman under IPC

| Field | Value |
|---|---|
| expected_intent | `penalty_min` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__376` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `376`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Punishment for rape.--(1) Whoever, except  
- **source_text_sha256:** `6caf6126bd3cdcbf450dfbb4e3d4fe5d93e4b158bf0801aa0c8749c8187f4202`  
- **source_chunk_id:** `eb83e9a0075186f714bfe2b1aa81a1cd`  

**Source excerpt:**

> Punishment for rape.--(1) Whoever, except in the cases provided for by sub-section (2), commits rape shall be punished with imprisonment of either description for a term which shall not be less than seven years but which may be for life or for a term which may extend to ten years and shall also be liable to fine unless the woman raped is his own wife and is not under twelve years of age, in which case,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c047 — ANSWERABLE
**Query:** What is defamation under Indian law?

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__499` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `499`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Defamation.--Whoever by words either spoken or intended to  
- **source_text_sha256:** `d2f15d46786b487536a201b58d01c5e5a8fb0b0325f4bde02513320faa77569f`  
- **source_chunk_id:** `5b9dd5d1729196fba9ca73619588be38`  

**Source excerpt:**

> Defamation.--Whoever by words either spoken or intended to be read, or by signs or by visible representations, makes or publishes any imputation concerning any person intending to harm, or knowing or having reason to believe that such imputation will harm, the reputation of such person, is said, except in the cases hereinafter excepted, to defame that person.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c051 — ANSWERABLE
**Query:** How to file an FIR for a cognizable offence

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `procedure` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `crpc_1973__154` |

### Target 1/1
- **Act:** `crpc_1973`  
- **Section:** `154`  
- **Source document:** `crpc_1973.pdf`  
- **Title:** Information in cognizable cases.—(1) Every information relating to the commission of a cognizable  
- **source_text_sha256:** `6b16f7cbb1047d4ada66a9ec6a81bfe25fe2863f61a688bd66ac5a15b9f8e1fa`  
- **source_chunk_id:** `6146d4ec692c4d8ecc56960fb84c2506`  

**Source excerpt:**

> Information in cognizable cases.—(1) Every information relating to the commission of a cognizable offence, if given orally to an officer in charge of a police station, shall be reduced to writing by him or under his direction, and be read over to the informant;…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c052 — ANSWERABLE
**Query:** What happens if police refuse to register an FIR

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `indirect` |
| difficulty | `hard` |
| legal_domain | `criminal` |
| group_id | `crpc_1973__154` |

### Target 1/1
- **Act:** `crpc_1973`  
- **Section:** `154`  
- **Source document:** `crpc_1973.pdf`  
- **Title:** Information in cognizable cases.—(1) Every information relating to the commission of a cognizable  
- **source_text_sha256:** `6b16f7cbb1047d4ada66a9ec6a81bfe25fe2863f61a688bd66ac5a15b9f8e1fa`  
- **source_chunk_id:** `6146d4ec692c4d8ecc56960fb84c2506`  

**Source excerpt:**

> Information in cognizable cases.—(1) Every information relating to the commission of a cognizable offence, if given orally to an officer in charge of a police station, shall be reduced to writing by him or under his direction, and be read over to the informant;…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c053 — ANSWERABLE
**Query:** When can police arrest a person without a warrant?

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `criminal` |
| group_id | `crpc_1973__41` |

### Target 1/1
- **Act:** `crpc_1973`  
- **Section:** `41`  
- **Source document:** `crpc_1973.pdf`  
- **Title:** When police may arrest without warrant.—(1) Any police officer may without an order from a  
- **source_text_sha256:** `c7d60ad00cebb14b20f3ea98e16724089d34c7c120ebe1096b5153decb5e68b4`  
- **source_chunk_id:** `df419020e7d8fa1fa1289f2570c97f95`  

**Source excerpt:**

> When police may arrest without warrant.—(1) Any police officer may without an order from a Magistrate and without a warrant, arrest any person— 1[(a) who commits, in the presence of a police officer, a cognizable offence; (b) against whom a reasonable complaint has been made, or credible information has been received,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c055 — ANSWERABLE
**Query:** What is anticipatory bail?

| Field | Value |
|---|---|
| expected_intent | `bail` |
| router_prediction | `bail` |
| task_type | `paraphrase` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `crpc_1973__438` |

### Target 1/1
- **Act:** `crpc_1973`  
- **Section:** `438`  
- **Source document:** `crpc_1973.pdf`  
- **Title:** Direction for grant of bail to person apprehending arrest.—(1) When any person has reason to believe  
- **source_text_sha256:** `64136171a5518fdb71b4ee94279627e4d143a92af4a45e9cb596c03d8e5c0188`  
- **source_chunk_id:** `7fe4fd6ddb5dab71f9305fcaadf69113`  

**Source excerpt:**

> Direction for grant of bail to person apprehending arrest.—(1) When any person has reason to believe that he may be arrested on an accusation of having committed a non-bailable offence, he may apply to the High Court or the Court of Session for a direction under this section; and that Court may, if it thinks fit, direct that in the event of such arrest, he shall be released on bail.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c056 — ANSWERABLE
**Query:** How to apply for anticipatory bail in India

| Field | Value |
|---|---|
| expected_intent | `bail` |
| router_prediction | `bail` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `crpc_1973__438` |

### Target 1/1
- **Act:** `crpc_1973`  
- **Section:** `438`  
- **Source document:** `crpc_1973.pdf`  
- **Title:** Direction for grant of bail to person apprehending arrest.—(1) When any person has reason to believe  
- **source_text_sha256:** `64136171a5518fdb71b4ee94279627e4d143a92af4a45e9cb596c03d8e5c0188`  
- **source_chunk_id:** `7fe4fd6ddb5dab71f9305fcaadf69113`  

**Source excerpt:**

> Direction for grant of bail to person apprehending arrest.—(1) When any person has reason to believe that he may be arrested on an accusation of having committed a non-bailable offence, he may apply to the High Court or the Court of Session for a direction under this section; and that Court may, if it thinks fit, direct that in the event of such arrest, he shall be released on bail.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c057 — ANSWERABLE
**Query:** Can anticipatory bail be cancelled?

| Field | Value |
|---|---|
| expected_intent | `bail` |
| router_prediction | `bail` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `criminal` |
| group_id | `crpc_1973__438` |

### Target 1/1
- **Act:** `crpc_1973`  
- **Section:** `438`  
- **Source document:** `crpc_1973.pdf`  
- **Title:** Direction for grant of bail to person apprehending arrest.—(1) When any person has reason to believe  
- **source_text_sha256:** `64136171a5518fdb71b4ee94279627e4d143a92af4a45e9cb596c03d8e5c0188`  
- **source_chunk_id:** `7fe4fd6ddb5dab71f9305fcaadf69113`  

**Source excerpt:**

> Direction for grant of bail to person apprehending arrest.—(1) When any person has reason to believe that he may be arrested on an accusation of having committed a non-bailable offence, he may apply to the High Court or the Court of Session for a direction under this section; and that Court may, if it thinks fit, direct that in the event of such arrest, he shall be released on bail.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c058 — ANSWERABLE
**Query:** When must bail be granted for a bailable offence

| Field | Value |
|---|---|
| expected_intent | `bail` |
| router_prediction | `bail` |
| task_type | `paraphrase` |
| difficulty | `easy` |
| legal_domain | `criminal` |
| group_id | `crpc_1973__436` |

### Target 1/1
- **Act:** `crpc_1973`  
- **Section:** `436`  
- **Source document:** `crpc_1973.pdf`  
- **Title:** In what cases bail to be taken.—(1) When any person other than a person accused of a non-bailable  
- **source_text_sha256:** `9671211aae20651f89b1e2f71a58460bfe9e1f2eb4f10a3cffcfac196650c7ba`  
- **source_chunk_id:** `61dd755c3d4860860ce37969688e971f`  

**Source excerpt:**

> In what cases bail to be taken.—(1) When any person other than a person accused of a non-bailable offence is arrested or detained without warrant by an officer in charge of a police station, or appears or is brought before a Court, and is prepared at any time while in the custody of such officer or at any stage of the proceeding before such Court to give bail, such person shall be released on bail: Provided that such officer or Court, if he or it thinks fit, 1[may, and shall,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c068 — ANSWERABLE
**Query:** What is petty organised crime under BNS?

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `criminal` |
| group_id | `bns_2023__112` |

### Target 1/1
- **Act:** `bns_2023`  
- **Section:** `112`  
- **Source document:** `bns_2023.pdf`  
- **Title:** (1) Whoever, being a member of a group or gang, either singly or jointly, commits  
- **source_text_sha256:** `6d0ba00fced23d24d3db22f2deb8a01c5f908a5fd0c1efc25888ebd870369a35`  
- **source_chunk_id:** `689ca2861579ce8b4cfb4d19d0136831`  

**Source excerpt:**

> (1) Whoever, being a member of a group or gang, either singly or jointly, commits any act of theft, snatching, cheating, unauthorised selling of tickets, unauthorised betting or gambling, selling of public examination question papers or any other similar criminal act, is said to commit petty organised crime.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c073 — ANSWERABLE
**Query:** What is the punishment for possession of drugs for personal consumption

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `punishment` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `criminal` |
| group_id | `ndps_act_1985__27` |

### Target 1/1
- **Act:** `ndps_act_1985`  
- **Section:** `27`  
- **Source document:** `ndps_act_1985.pdf`  
- **Title:** Punishment for consumption of any narcotic drug or psychotropic substance.  
- **source_text_sha256:** `0a353bf253077da06230efeae40df431f9a40b1dddb72fcbc8e4a9081623a253`  
- **source_chunk_id:** `38900fc538bcf04c1ad1c6e32ddea580`  

**Source excerpt:**

> Punishment for consumption of any narcotic drug or psychotropic substance.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c076 — ANSWERABLE
**Query:** What criminal liability attaches when a person abets someone who then commits suicide

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `rag` |
| task_type | `indirect` |
| difficulty | `hard` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__306` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `306`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Abetment of suicide.--If any person commits suicide, whoever  
- **source_text_sha256:** `9328b80a53342db35db4bdffcfc9a997e8040ee8e3d293b79ea961e4e3d3f9ce`  
- **source_chunk_id:** `a10afab300fd497a3b46f0d986c9bea6`  

**Source excerpt:**

> Abetment of suicide.--If any person commits suicide, whoever abets the commission of such suicide, shall be punished with imprisonment of either description for a term which may extend to ten years, and shall also be liable to fine.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c081 — ANSWERABLE
**Query:** Right to constitutional remedies under the Constitution

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `easy` |
| legal_domain | `constitutional` |
| group_id | `constitution__32` |

### Target 1/1
- **Act:** `constitution`  
- **Section:** `32`  
- **Source document:** `Constitution.pdf`  
- **Title:** Remedies for enforcement of rights conferred by this Part.—(1)  
- **source_text_sha256:** `82f99e89f4640d057fd5af34b8b8225995801d427990f3ebee12078857cc95c7`  
- **source_chunk_id:** `102454e9ab926af60923e428819f1a37`  

**Source excerpt:**

> Remedies for enforcement of rights conferred by this Part.—(1) The right to move the Supreme Court by appropriate proceedings for the enforcement of the rights conferred by this Part is guaranteed. (2) The Supreme Court shall have power to issue directions or orders or writs, including writs in the nature of habeas corpus, mandamus, prohibition, quo warranto and certiorari, whichever may be appropriate, for the enforcement of any of the rights conferred by this Part.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c082 — ANSWERABLE
**Query:** What writs can the Supreme Court issue to enforce fundamental rights?

| Field | Value |
|---|---|
| expected_intent | `statute_text` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `constitutional` |
| group_id | `constitution__32` |

### Target 1/1
- **Act:** `constitution`  
- **Section:** `32`  
- **Source document:** `Constitution.pdf`  
- **Title:** Remedies for enforcement of rights conferred by this Part.—(1)  
- **source_text_sha256:** `82f99e89f4640d057fd5af34b8b8225995801d427990f3ebee12078857cc95c7`  
- **source_chunk_id:** `102454e9ab926af60923e428819f1a37`  

**Source excerpt:**

> Remedies for enforcement of rights conferred by this Part.—(1) The right to move the Supreme Court by appropriate proceedings for the enforcement of the rights conferred by this Part is guaranteed. (2) The Supreme Court shall have power to issue directions or orders or writs, including writs in the nature of habeas corpus, mandamus, prohibition, quo warranto and certiorari, whichever may be appropriate, for the enforcement of any of the rights conferred by this Part.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c084 — ANSWERABLE
**Query:** What does the right to equality mean under the Constitution?

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `easy` |
| legal_domain | `constitutional` |
| group_id | `constitution__14` |

### Target 1/1
- **Act:** `constitution`  
- **Section:** `14`  
- **Source document:** `Constitution.pdf`  
- **Title:** Administration of justice in autonomous districts and  
- **source_text_sha256:** `438f690617558b03b427b567e2010905e11989f3c76ae9b5674fbf38a2696d7b`  
- **source_chunk_id:** `c4b4e8f86b60712f464c39cdfff7024f`  

**Source excerpt:**

> Administration of justice in autonomous districts and autonomous regions.—(1) The Regional Council for an autonomous region in respect of areas within such region and the District Council for an autonomous district in respect of areas within the district other than those which are under the authority of the Regional Councils, if any,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c087 — ANSWERABLE
**Query:** Procedure for amendment of the Indian Constitution

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `procedure` |
| task_type | `direct` |
| difficulty | `medium` |
| legal_domain | `constitutional` |
| group_id | `constitution__368` |

### Target 1/1
- **Act:** `constitution`  
- **Section:** `368`  
- **Source document:** `Constitution.pdf`  
- **Title:** 1[Power of Parliament to amend the Constitution and procedure therefor].— 2[(1) Notwithstanding anything in this Constitution, Parliament may in exercise of its constituent power amend by way of addition, variation or repeal any provision of this Constitution in accordance with the procedure laid down in this article.] 3[(2)] An amendment of this Constitution may be initiated only by the introduction of a Bill for the purpose in either House of Parliament, and when the Bill is passed in each House by a majority of the total membership of that House and by a majority of not less than two-thirds of the members of that House present and voting, 4[it shall be presented to the President who shall give his assent to the Bill and thereupon] the Constitution shall stand amended in accordance with the terms of the Bill: Provided that if such amendment seeks to make any change in— (a) article 54, article 55, article 73, 5[ article 162, article 241 or article 279A]; or (b) Chapter IV of Part V, Chapter V of Part VI, or Chapter I of Part XI; or (c) any of the Lists in the Seventh Schedule; or (d) the representation of States in Parliament; or (e) the provisions of this article, ______________________________________________  
- **source_text_sha256:** `e7810f98f07fb071ee44cbb5401c8e00475aeffeac492f3f847288ca6d402fae`  
- **source_chunk_id:** `4ea9b911b0ae5172bda01c3853e7ac6e`  

**Source excerpt:**

> 1[Power of Parliament to amend the Constitution and procedure therefor].— 2[(1) Notwithstanding anything in this Constitution, Parliament may in exercise of its constituent power amend by way of addition, variation or repeal any provision of this Constitution in accordance with the procedure laid down in this article.] 3[(2)] An amendment of this Constitution may be initiated only by the introduction of a Bill for the purpose in either House of Parliament,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c091 — ANSWERABLE
**Query:** Right to free education under the Constitution

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `easy` |
| legal_domain | `constitutional` |
| group_id | `constitution__21A` |

### Target 1/1
- **Act:** `constitution`  
- **Section:** `21A`  
- **Source document:** `Constitution.pdf`  
- **Title:** Right to education.  
- **source_text_sha256:** `5473f063f6e947b3331d303597e73d6310bbfc0d7c3930d3f298dcd1f3773541`  
- **source_chunk_id:** `d234a54facb804fb4023abf602904ce3`  

**Source excerpt:**

> Right to education.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c094 — ANSWERABLE
**Query:** Who can invoke the right to constitutional remedies under Article 32

| Field | Value |
|---|---|
| expected_intent | `rag` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `constitutional` |
| group_id | `constitution__32` |

### Target 1/1
- **Act:** `constitution`  
- **Section:** `32`  
- **Source document:** `Constitution.pdf`  
- **Title:** Remedies for enforcement of rights conferred by this Part.—(1)  
- **source_text_sha256:** `82f99e89f4640d057fd5af34b8b8225995801d427990f3ebee12078857cc95c7`  
- **source_chunk_id:** `102454e9ab926af60923e428819f1a37`  

**Source excerpt:**

> Remedies for enforcement of rights conferred by this Part.—(1) The right to move the Supreme Court by appropriate proceedings for the enforcement of the rights conferred by this Part is guaranteed. (2) The Supreme Court shall have power to issue directions or orders or writs, including writs in the nature of habeas corpus, mandamus, prohibition, quo warranto and certiorari, whichever may be appropriate, for the enforcement of any of the rights conferred by this Part.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c097 — ANSWERABLE
**Query:** Punishment for publishing obscene material online

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `punishment` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `information_technology` |
| group_id | `it_act_2000__67` |

### Target 1/1
- **Act:** `it_act_2000`  
- **Section:** `67`  
- **Source document:** `it_act_2000.pdf`  
- **Title:** Punishment for publishing or transmitting obscene material in electronic form.–Whoever  
- **source_text_sha256:** `4c4c9e80889e86abd5bcaefddbedcbbd03d08448afa25e8c8ccaecaeb3dd638e`  
- **source_chunk_id:** `3b22352769e6baa52dc4268c35afe7a0`  

**Source excerpt:**

> Punishment for publishing or transmitting obscene material in electronic form.–Whoever publishes or transmits or causes to be published or transmitted in the electronic form, any material which is lascivious or appeals to the prurient interest or if its effect is such as to tend to deprave and corrupt persons who are likely, having regard to all relevant circumstances, to read, see or hear the matter contained or embodied in it,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c107 — ANSWERABLE
**Query:** Grounds for winding up a company in India

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `corporate` |
| group_id | `companies_act_2013__271` |

### Target 1/1
- **Act:** `companies_act_2013`  
- **Section:** `271`  
- **Source document:** `companies_act_2013.pdf`  
- **Title:** Circumstances in which company may be wound up by Tribunal.  
- **source_text_sha256:** `9c8056a5fda97c58c676f0436ea798ecd70ad779414cedac20aa138ce14fe383`  
- **source_chunk_id:** `59ef4e0c8c43bb81a9a589d7c44a8f3a`  

**Source excerpt:**

> Circumstances in which company may be wound up by Tribunal.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c110 — ANSWERABLE
**Query:** Powers of the Competition Commission to investigate anti-competitive agreements

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `hard` |
| legal_domain | `corporate` |
| group_id | `competition_act_2002__19` |

### Target 1/2
- **Act:** `competition_act_2002`  
- **Section:** `19`  
- **Source document:** `competition_act_2002.pdf`  
- **Title:** Inquiry into certain agreements and dominant position of enterprise.—(1) The Commission  
- **source_text_sha256:** `6b8a5d0fc03c74428c1d4898e0d9602f72cba07ac59947313662d4e837175c7d`  
- **source_chunk_id:** `7fe07d06b4f5e5e05d97345ad4f2454f`  

**Source excerpt:**

> Inquiry into certain agreements and dominant position of enterprise.—(1) The Commission may inquire into any alleged contravention of the provisions contained in sub-section (1) of section 3 or sub-section (1) of section 4 either on its own motion or on— (a) 3[receipt of any information, in such manner and] accompanied by such fee as may be determined by regulations, from any person, consumer or their association or trade association;…

### Target 2/2
- **Act:** `competition_act_2002`  
- **Section:** `26`  
- **Source document:** `competition_act_2002.pdf`  
- **Title:** Procedure for inquiry under section 19.  
- **source_text_sha256:** `60008584e0b3294d75577ef250ba85e6499b311a9af6347e0875780949c80c26`  
- **source_chunk_id:** `e8303dcdeee02761753594529eaf7c5a`  

**Source excerpt:**

> Procedure for inquiry under section 19.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c114 — ANSWERABLE
**Query:** What is the rule about burden of proof in Indian law?

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `civil_procedural` |
| group_id | `evidence_act_1860__101` |

### Target 1/2
- **Act:** `evidence_act_1860`  
- **Section:** `101`  
- **Source document:** `evidence_act_1860.pdf`  
- **Title:** Burden of proof. –– Whoever desires any Court to give judgment as to any legal right or  
- **source_text_sha256:** `01f7e84a3158b41fbf579d2418176152083b1cd44f786dee3cca228ef2d870d6`  
- **source_chunk_id:** `dc1431e317def907cd6c553635e94f09`  

**Source excerpt:**

> Burden of proof. –– Whoever desires any Court to give judgment as to any legal right or liability dependent on the existence of facts which he asserts, must prove that those facts exist. When a person is bound to prove the existence of any fact, it is said that the burden of proof lies on that person. Illustrations (a) A desires a Court to give judgment that B shall be punished for a crime which A says B has committed. A must prove that B has committed the crime.

### Target 2/2
- **Act:** `evidence_act_1860`  
- **Section:** `102`  
- **Source document:** `evidence_act_1860.pdf`  
- **Title:** On whom burden of proof lies. –– The burden of proof in a suit or proceeding lies on that  
- **source_text_sha256:** `6e2493d55857643d5ad173971ea887aa61122dece98bd5d0973354b12c15b27d`  
- **source_chunk_id:** `8426f4ff88defb89a439085c6179f882`  

**Source excerpt:**

> On whom burden of proof lies. –– The burden of proof in a suit or proceeding lies on that person who would fail if no evidence at all were given on either side. Illustrations (a) A sues B for land of which B is in possession, and which, as A asserts, was left to A by the will of C, B’s father. If no evidence were given on either side, B would be entitled to retain his possession. Therefore the burden of proof is on A. (b) A sues B for money due on a bond.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c117 — ANSWERABLE
**Query:** When is secondary evidence admissible under the Evidence Act?

| Field | Value |
|---|---|
| expected_intent | `rag` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `civil_procedural` |
| group_id | `evidence_act_1860__63` |

### Target 1/2
- **Act:** `evidence_act_1860`  
- **Section:** `63`  
- **Source document:** `evidence_act_1860.pdf`  
- **Title:** Secondary evidence. –– Secondary evidence means and includes ––  
- **source_text_sha256:** `a0b8da869d6e13d5761c372da03182e15514342e356d7dcbcec158a36f7ff9d8`  
- **source_chunk_id:** `dbe799095c4886a8a72b1a7dc1e0d1ce`  

**Source excerpt:**

> Secondary evidence. –– Secondary evidence means and includes –– (1) certified copies given under the provisions hereinafter contained; (2) copies made from the original by mechanical processes which in themselves insure the accuracy of the copy, and copies compared with such copies; (3) copies made from or compared with the original; (4) counterparts of documents as against the parties who did not execute them;…

### Target 2/2
- **Act:** `evidence_act_1860`  
- **Section:** `65`  
- **Source document:** `evidence_act_1860.pdf`  
- **Title:** Cases in which secondary evidence relating to documents may be given.––Secondary  
- **source_text_sha256:** `dbec1e00eddb2cdc03c660bf47ed528cbbd7d6c12af42be1a688b284824c0112`  
- **source_chunk_id:** `61c9a45c1606e55c8e154bc3070eb0a2`  

**Source excerpt:**

> Cases in which secondary evidence relating to documents may be given.––Secondary evidence may be given of the existence, condition, or contents of a document in the following cases: –– (a) when the original is shown or appears to be in the possession or power ––…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c118 — ANSWERABLE
**Query:** What is the time limit to file a civil suit for breach of contract in India

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `civil_procedural` |
| group_id | `limitation_act_1963__3` |

### Target 1/2
- **Act:** `limitation_act_1963`  
- **Section:** `3`  
- **Source document:** `limitation_act_1963.pdf`  
- **Title:** Bar of limitation.—(1) Subject to the provisions contained in sections 4 to 24 (inclusive), every  
- **source_text_sha256:** `4af9bdcc987bfc3ef4b338cfea3d91255ce893dff108f15cbb03637b0893e15a`  
- **source_chunk_id:** `1b30bfd9d10e74b3708489842a2d1705`  

**Source excerpt:**

> Bar of limitation.—(1) Subject to the provisions contained in sections 4 to 24 (inclusive), every suit instituted, appeal preferred, and application made after the prescribed period shall be dismissed, although limitation has not been set up as a defence.…

### Target 2/2
- **Act:** `limitation_act_1963`  
- **Section:** `55`  
- **Source document:** `limitation_act_1963.pdf`  
- **Title:** For compensation for the breach of  
- **source_text_sha256:** `383417983378ef76d62bd709ddecb94de68162c8fce3de1d545f125760eb39ac`  
- **source_chunk_id:** `45637626a0d1e3d1889f9e7934a02716`  

**Source excerpt:**

> For compensation for the breach of any contract, express or implied not herein specially provided for. Three years. When the contract is broken or (where there are successive breaches) when the breach in respect of which the suit is instituted occurs or (where the breach is continuing) when it ceases. 16 Description of suit Period of limitation Time from which period begins to run PART III.—SUITS RELATING TO DECLARATIONS

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c122 — ANSWERABLE
**Query:** When can a contract be specifically enforced by court?

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `civil_procedural` |
| group_id | `spl_relief_act_1963__10` |

### Target 1/1
- **Act:** `spl_relief_act_1963`  
- **Section:** `10`  
- **Source document:** `spl_relief_act_1963.pdf`  
- **Title:** Specific performance in respect of contracts.  
- **source_text_sha256:** `53d3b879aa7548f88be4d077ec41082af87ef1e34d179971b62b55abd7c9bd02`  
- **source_chunk_id:** `ab144be6360a96c2687a0430828d3cd8`  

**Source excerpt:**

> Specific performance in respect of contracts.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c124 — ANSWERABLE
**Query:** Appeals to High Court under the Code of Civil Procedure

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `civil_procedural` |
| group_id | `cpc_1908__96` |

### Target 1/1
- **Act:** `cpc_1908`  
- **Section:** `96`  
- **Source document:** `cpc_1908.pdf`  
- **Title:** Appeal from original decree.—(1)Save where otherwise expressly provided in the body of this  
- **source_text_sha256:** `1f71014c834bf17437c1028a2b85353db687e77eac6ef15f77589cdf036ef4d7`  
- **source_chunk_id:** `b02085c5b14531131e9462257245b937`  

**Source excerpt:**

> Appeal from original decree.—(1)Save where otherwise expressly provided in the body of this Code or by any other law for the time being in force, an appeal shall lie from every decree passed by any Court exercising original jurisdiction to the Court authorized to hear appeals from the decisions of such Court. (2) An appeal may lie from an original decree passed ex parte. (3) No appeal shall lie from a decree passed by the Court with the consent of parties.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c125 — ANSWERABLE
**Query:** What is the legal notice period for retrenching a worker?

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `labour` |
| group_id | `industrial_disputes_act_1947__25F` |

### Target 1/1
- **Act:** `industrial_disputes_act_1947`  
- **Section:** `25F`  
- **Source document:** `industrial_disputes_act_1947.pdf`  
- **Title:** —In clause (b), for "fifteen days", substitute "thirty days"  
- **source_text_sha256:** `f908f226531449d19f479520ea4da62da9222f85a00d5e4eb07c1307a3df32ea`  
- **source_chunk_id:** `7cc039e6bb550c3f209b2c3f732bc747`  

**Source excerpt:**

> —In clause (b), for "fifteen days", substitute "thirty days" [Vide Union Territory of Jammu and Kashmir Reorganisation (Adaptation of Central Laws) Second Order, 2020, Notification No. S.O. 3465(E), dated (5-10-2020) and Vide Union Territory of Ladakh Reorganisation (Adaptation of Central Laws) Order, 2020, Notification No. S.O. 3774(E), dated (23-10-2020).] 4[25FF.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c128 — ANSWERABLE
**Query:** What are the provident fund contribution obligations for employers?

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `labour` |
| group_id | `epf_act_1952__6` |

### Target 1/1
- **Act:** `epf_act_1952`  
- **Section:** `6`  
- **Source document:** `epf_act_1952.pdf`  
- **Title:** Subs. by Act 33 of 1988, s. 23, for sub-section (IA) (w.e.f. 1-10-1988).  
- **source_text_sha256:** `1f258b22659967a07742843af37f4d7ed9ab8822277c74c19b6eb5b4b3635ac6`  
- **source_chunk_id:** `e2496571a79a55cab25989e1e7af1787`  

**Source excerpt:**

> Subs. by Act 33 of 1988, s. 23, for sub-section (IA) (w.e.f. 1-10-1988). 28 (d) the Board of Trustees constituted under clause (b) shall— (i) maintain detailed accounts to show the contributions credited, withdrawals made and interest accrued in respect of each employee; (ii) submit such returns to the Regional Provident Fund Commissioner or any other officer as the Central Government may direct from time to time;…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c129 — ANSWERABLE
**Query:** Definition of workman under the Industrial Disputes Act

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `definition` |
| task_type | `direct` |
| difficulty | `easy` |
| legal_domain | `labour` |
| group_id | `industrial_disputes_act_1947__2` |

### Target 1/1
- **Act:** `industrial_disputes_act_1947`  
- **Section:** `2`  
- **Source document:** `industrial_disputes_act_1947.pdf`  
- **Title:** Subs. by Act 49 of 1984, s. 4, for sub-sections (2) to (5) (w.e.f. 18-8-1984).  
- **source_text_sha256:** `247dfb2807239054393b4b77547974601414fb32db2c62e369a8d887e22c5d43`  
- **source_chunk_id:** `51fc54cfd346409e3e71020bbd57ea9d`  

**Source excerpt:**

> Subs. by Act 49 of 1984, s. 4, for sub-sections (2) to (5) (w.e.f. 18-8-1984). 44 workmen had been laid-off and the workmen shall be entitled to all the benefits under any law for the time being in force as if they had not been laid-off. (9) Notwithstanding anything contained in the foregoing provisions of this section, the appropriate Government may, if it is satisfied that owing to such exceptional circumstances as accident in the establishment or death of the employer or the like,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c130 — ANSWERABLE
**Query:** Compensation for injury at workplace under Indian law

| Field | Value |
|---|---|
| expected_intent | `rag` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `labour` |
| group_id | `code_social_security_2020__57` |

### Target 1/1
- **Act:** `code_social_security_2020`  
- **Section:** `57`  
- **Source document:** `code_social_security_2020.pdf`  
- **Title:** Compulsory insurance.—(1) With effect from such date as may be notified by the appropriate  
- **source_text_sha256:** `b34e611863053e9ea5cb40ed3b47653031cdf19365a579b555f6652fa776c2f0`  
- **source_chunk_id:** `f90614b2a843502fbc8e4952d33e9d9d`  

**Source excerpt:**

> Compulsory insurance.—(1) With effect from such date as may be notified by the appropriate Government in this behalf, every employer, other than an employer or an establishment belonging to, or under the control of, the Central Government or a State Government, shall, subject to the provisions of sub- section (2), obtain an insurance in the manner prescribed by the Central Government, for his liability for payment towards the gratuity under this Chapter,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c133 — ANSWERABLE
**Query:** Can a worker claim compensation for an occupational disease?

| Field | Value |
|---|---|
| expected_intent | `rag` |
| router_prediction | `rag` |
| task_type | `indirect` |
| difficulty | `hard` |
| legal_domain | `labour` |
| group_id | `code_social_security_2020__57` |

### Target 1/2
- **Act:** `code_social_security_2020`  
- **Section:** `57`  
- **Source document:** `code_social_security_2020.pdf`  
- **Title:** Compulsory insurance.—(1) With effect from such date as may be notified by the appropriate  
- **source_text_sha256:** `b34e611863053e9ea5cb40ed3b47653031cdf19365a579b555f6652fa776c2f0`  
- **source_chunk_id:** `f90614b2a843502fbc8e4952d33e9d9d`  

**Source excerpt:**

> Compulsory insurance.—(1) With effect from such date as may be notified by the appropriate Government in this behalf, every employer, other than an employer or an establishment belonging to, or under the control of, the Central Government or a State Government, shall, subject to the provisions of sub- section (2), obtain an insurance in the manner prescribed by the Central Government, for his liability for payment towards the gratuity under this Chapter,…

### Target 2/2
- **Act:** `code_social_security_2020`  
- **Section:** `61`  
- **Source document:** `code_social_security_2020.pdf`  
- **Title:** Continuance of payment of maternity benefit in certain cases.— Every woman entitled to the  
- **source_text_sha256:** `b081eb9e9f894a774af5b98b80d8c327d4ec9afd918d36707b65e62a09cb79ca`  
- **source_chunk_id:** `aab7c5602d35a2fe7bf349ae5cf420a9`  

**Source excerpt:**

> Continuance of payment of maternity benefit in certain cases.— Every woman entitled to the payment of maternity benefit under this Chapter, shall, notwithstanding the application of Chapter IV to the factory or other establishment in which she is employed, continue to be so entitled until she becomes qualified to claim maternity benefit under section 32. 48

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c134 — ANSWERABLE
**Query:** What is the jurisdiction of the National Green Tribunal?

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `environment` |
| group_id | `ngt_act_2010__14` |

### Target 1/1
- **Act:** `ngt_act_2010`  
- **Section:** `14`  
- **Source document:** `ngt_act_2010.pdf`  
- **Title:** Tribunal to settle disputes.—(1) The Tribunal shall have the jurisdiction over all civil cases  
- **source_text_sha256:** `f94cf47669d35a0ae78337d6948c8964134d050dab060200a2eb3a4e786ecc7e`  
- **source_chunk_id:** `04fa2d22454cdd596cd174f1c3156ba2`  

**Source excerpt:**

> Tribunal to settle disputes.—(1) The Tribunal shall have the jurisdiction over all civil cases where a substantial question relating to environment (including enforcement of any legal right relating to

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c136 — ANSWERABLE
**Query:** What activities are prohibited under the Wildlife Protection Act?

| Field | Value |
|---|---|
| expected_intent | `offence_scope` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `environment` |
| group_id | `wildlife_protection_1972__9` |

### Target 1/1
- **Act:** `wildlife_protection_1972`  
- **Section:** `9`  
- **Source document:** `wildlife_protection_1972.pdf`  
- **Title:** The words and figures “Schedule III, or Schedule IV” omitted by Act 18 of 2022, s. 7 (w.e.f. 1-4-2023).  
- **source_text_sha256:** `866eb7505a592ce79d1004e6fc2fee536e562a9c168bf5fe71886273914f2d83`  
- **source_chunk_id:** `64564be742d2ffbf0ecbc4bda337ff4d`  

**Source excerpt:**

> The words and figures “Schedule III, or Schedule IV” omitted by Act 18 of 2022, s. 7 (w.e.f. 1-4-2023). 14 and stating the reasons therefor, permit any person to hunt 1[such animal or group of animals in a specified area or cause such animal or group of animals in that specified area to be hunted].…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c141 — ANSWERABLE
**Query:** What constitutes trademark infringement under Indian law?

| Field | Value |
|---|---|
| expected_intent | `offence_scope` |
| router_prediction | `offence_scope` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `intellectual_property` |
| group_id | `the_trade_marks_act,_1999__29` |

### Target 1/1
- **Act:** `the_trade_marks_act,_1999`  
- **Section:** `29`  
- **Source document:** `the_trade_marks_act,_1999.pdf`  
- **Title:** Infringement of registered trade marks.—(1) A registered trade mark is infringed by a person  
- **source_text_sha256:** `09a0ef663d9e64dec03eb01cce4fb2f35d74c7d59fd4b744709b6dda5d638b26`  
- **source_chunk_id:** `e47209f8a6e2974dd056323158079046`  

**Source excerpt:**

> Infringement of registered trade marks.—(1) A registered trade mark is infringed by a person who, not being a registered proprietor or a person using by way of permitted use, uses in the course of trade, a mark which is identical with, or deceptively similar to, the trade mark in relation to goods or services in respect of which the trade mark is registered and in such manner as to render the use of the mark likely to be taken as being used as a trade mark.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c143 — ANSWERABLE
**Query:** What is the fair use exception in copyright law in India?

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `intellectual_property` |
| group_id | `copyright_act_1957__52` |

### Target 1/1
- **Act:** `copyright_act_1957`  
- **Section:** `52`  
- **Source document:** `copyright_act_1957.pdf`  
- **Title:** Certain acts not to be infringement of copyright.—(1) The following acts shall not constitute  
- **source_text_sha256:** `3c7324e1389803b660b9239684bf719281783541bd73bebbd3faad3b9efa732a`  
- **source_chunk_id:** `37d8627a38d10c5200cb73bc95562833`  

**Source excerpt:**

> Certain acts not to be infringement of copyright.—(1) The following acts shall not constitute an infringement of copyright, namely,—

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c145 — ANSWERABLE
**Query:** Requirements for filing a patent application in India

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `intellectual_property` |
| group_id | `patents_act_1970__6` |

### Target 1/2
- **Act:** `patents_act_1970`  
- **Section:** `6`  
- **Source document:** `patents_act_1970.pdf`  
- **Title:** The proviso omitted by Act 38 of 2002, s. 31 (w.e.f. 20-5-2003).  
- **source_text_sha256:** `6c8ae0b0383e7327691130550b43013066d05b2503c439ba9cad74bc537ba4c6`  
- **source_chunk_id:** `43e4903b04d6f4279dd8e2c1a51932a0`  

**Source excerpt:**

> The proviso omitted by Act 38 of 2002, s. 31 (w.e.f. 20-5-2003). 35 (h) that the complete specification does not sufficiently and fairly describe the invention and the method by which it is to be performed, that is to say, that the description of the method or the instructions for the working of the invention as contained in the complete specification are not by themselves sufficient to enable a person in India possessing average skill in, and average knowledge of,…

### Target 2/2
- **Act:** `patents_act_1970`  
- **Section:** `7`  
- **Source document:** `patents_act_1970.pdf`  
- **Title:** Subs. by s. 2, ibid., for clauses (l) and (m) (w.e.f. 1-1-2005).  
- **source_text_sha256:** `4d4e8e155eea7d4be87bc5ba9aa6ad3b37d54f612cc0efe58c771fee6068932a`  
- **source_chunk_id:** `c3c2cd929e247451f94daf478f8dfe1e`  

**Source excerpt:**

> Subs. by s. 2, ibid., for clauses (l) and (m) (w.e.f. 1-1-2005). 9 (t) “person interested” includes a person engaged in, or in promoting, research in the same field as that to which the invention relates; 1[(ta) “pharmaceutical substance" means any new entity involving one or more inventive steps;] 2[(u) “prescribed” means,— (A) in relation to proceedings before a High Court, prescribed by rules made by the High Court;…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c152 — ANSWERABLE
**Query:** What compensation can a consumer claim for defective goods?

| Field | Value |
|---|---|
| expected_intent | `rag` |
| router_prediction | `rag` |
| task_type | `indirect` |
| difficulty | `medium` |
| legal_domain | `consumer` |
| group_id | `consumer_pro_act_2019__38` |

### Target 1/1
- **Act:** `consumer_pro_act_2019`  
- **Section:** `38`  
- **Source document:** `consumer_pro_Act_2019.pdf`  
- **Title:** Procedure on admission of complaint.—(1) The District Commission shall, on admission of a  
- **source_text_sha256:** `4a791f7e4c6b3f002f235892f9e78825f2a3e57cead86073dc7d535d7b2f6006`  
- **source_chunk_id:** `6229b5d6f33260495ecd2c3f61d0236c`  

**Source excerpt:**

> Procedure on admission of complaint.—(1) The District Commission shall, on admission of a complaint, or in respect of cases referred for mediation on failure of settlement by mediation, proceed with such complaint. (2) Where the complaint relates to any goods, the District Commission shall,—…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c153 — ANSWERABLE
**Query:** Punishment for dishonour of a cheque under Indian law

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `punishment` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `financial_regulatory` |
| group_id | `negotiable_instruments_act,_1881__138` |

### Target 1/1
- **Act:** `negotiable_instruments_act,_1881`  
- **Section:** `138`  
- **Source document:** `negotiable_instruments_act,_1881.pdf`  
- **Title:** Dishonour of cheque for insufficiency, etc., of funds in the account.—Where any cheque  
- **source_text_sha256:** `0a8f817706e55c651b5124dbff0fbad4e5d7f2ab095778eff4e446c1f9491554`  
- **source_chunk_id:** `db0edaf1de4d855d1c962d82289d50e8`  

**Source excerpt:**

> Dishonour of cheque for insufficiency, etc., of funds in the account.—Where any cheque drawn by a person on an account maintained by him with a banker for payment of any amount of money to another person from out of that account for the discharge, in whole or in part, of any debt or other liability, is returned by the bank unpaid,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c154 — ANSWERABLE
**Query:** What constitutes a dishonoured cheque offence under the Negotiable Instruments Act?

| Field | Value |
|---|---|
| expected_intent | `offence_scope` |
| router_prediction | `offence_scope` |
| task_type | `direct` |
| difficulty | `medium` |
| legal_domain | `financial_regulatory` |
| group_id | `negotiable_instruments_act,_1881__138` |

### Target 1/2
- **Act:** `negotiable_instruments_act,_1881`  
- **Section:** `138`  
- **Source document:** `negotiable_instruments_act,_1881.pdf`  
- **Title:** Dishonour of cheque for insufficiency, etc., of funds in the account.—Where any cheque  
- **source_text_sha256:** `0a8f817706e55c651b5124dbff0fbad4e5d7f2ab095778eff4e446c1f9491554`  
- **source_chunk_id:** `db0edaf1de4d855d1c962d82289d50e8`  

**Source excerpt:**

> Dishonour of cheque for insufficiency, etc., of funds in the account.—Where any cheque drawn by a person on an account maintained by him with a banker for payment of any amount of money to another person from out of that account for the discharge, in whole or in part, of any debt or other liability, is returned by the bank unpaid,…

### Target 2/2
- **Act:** `negotiable_instruments_act,_1881`  
- **Section:** `141`  
- **Source document:** `negotiable_instruments_act,_1881.pdf`  
- **Title:** Offences by companies.—(1) If the person committing an offence under section 138 is a  
- **source_text_sha256:** `de3da00075e2238022dbdcf172561202aef8e699b4b3ab85c9a3510eddc12410`  
- **source_chunk_id:** `759e6868bd88017cccab4b0be0b371fa`  

**Source excerpt:**

> Offences by companies.—(1) If the person committing an offence under section 138 is a company, every person who, at the time the offence was committed, was in charge of, and was responsible to, the company for the conduct of the business of the company, as well as the company,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c155 — ANSWERABLE
**Query:** My tenant wrote me a cheque that bounced — what can I do legally

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `colloquial` |
| difficulty | `hard` |
| legal_domain | `financial_regulatory` |
| group_id | `negotiable_instruments_act,_1881__138` |

### Target 1/1
- **Act:** `negotiable_instruments_act,_1881`  
- **Section:** `138`  
- **Source document:** `negotiable_instruments_act,_1881.pdf`  
- **Title:** Dishonour of cheque for insufficiency, etc., of funds in the account.—Where any cheque  
- **source_text_sha256:** `0a8f817706e55c651b5124dbff0fbad4e5d7f2ab095778eff4e446c1f9491554`  
- **source_chunk_id:** `db0edaf1de4d855d1c962d82289d50e8`  

**Source excerpt:**

> Dishonour of cheque for insufficiency, etc., of funds in the account.—Where any cheque drawn by a person on an account maintained by him with a banker for payment of any amount of money to another person from out of that account for the discharge, in whole or in part, of any debt or other liability, is returned by the bank unpaid,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c157 — ANSWERABLE
**Query:** Can the government attach property suspected of being proceeds of money laundering?

| Field | Value |
|---|---|
| expected_intent | `procedure` |
| router_prediction | `rag` |
| task_type | `indirect` |
| difficulty | `hard` |
| legal_domain | `financial_regulatory` |
| group_id | `preven_moneylau_act_2002__5` |

### Target 1/1
- **Act:** `preven_moneylau_act_2002`  
- **Section:** `5`  
- **Source document:** `preven_moneylau_act_2002.pdf`  
- **Title:** Ins. by Act 23 of 2019, s. 202 (w.e.f. 1-8-2019).  
- **source_text_sha256:** `92134a8640a6804168104d41354b9d13c15c303bc1aa9572a859dc7f4b6b7876`  
- **source_chunk_id:** `db56df15bfd4f71073da69b6cf4a1543`  

**Source excerpt:**

> Ins. by Act 23 of 2019, s. 202 (w.e.f. 1-8-2019). 36 (jjc) additional steps to record the purpose behind conducting the specified transaction and the intended nature of the relationship between the transaction parties under clause (c) of sub-section (1) of section 12AA;…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c158 — ANSWERABLE
**Query:** Capital account transaction restrictions under FEMA

| Field | Value |
|---|---|
| expected_intent | `rag` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `financial_regulatory` |
| group_id | `fema_act_1999__6` |

### Target 1/1
- **Act:** `fema_act_1999`  
- **Section:** `6`  
- **Source document:** `fema_act_1999.pdf`  
- **Title:** Capital account transactions.—(1) Subject to the provisions of sub-section (2), any person may  
- **source_text_sha256:** `c7c7e2722b72e7ddcff396b3a58db6c23cd9704035e5a4b5f74a49385d632665`  
- **source_chunk_id:** `93d27e0afc4dedf8a0986b8e5f8b74c5`  

**Source excerpt:**

> Capital account transactions.—(1) Subject to the provisions of sub-section (2), any person may sell or draw foreign exchange to or from an authorised person for a capital account transaction. (2) The Reserve Bank may, in consultation with the Central Government, specify—…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c163 — ANSWERABLE
**Query:** Penalty for concealment of income under Income Tax Act

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `tax` |
| group_id | `income_tax_act_1961__271` |

### Target 1/1
- **Act:** `income_tax_act_1961`  
- **Section:** `271`  
- **Source document:** `income_tax_act_1961.pdf`  
- **Title:** Failure to furnish returns, comply with notices, concealment of income, etc.  
- **source_text_sha256:** `45d33776d53e01419013dab7932224e54e514903e2c58d57706b3f7847d16aa7`  
- **source_chunk_id:** `656dccd59be44c6e512aa9d977a029a0`  

**Source excerpt:**

> Failure to furnish returns, comply with notices, concealment of income, etc.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c165 — ANSWERABLE
**Query:** What are the conditions for a valid Hindu marriage?

| Field | Value |
|---|---|
| expected_intent | `definition` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `easy` |
| legal_domain | `family` |
| group_id | `hindu_marriage_act_1955__5` |

### Target 1/1
- **Act:** `hindu_marriage_act_1955`  
- **Section:** `5`  
- **Source document:** `hindu_marriage_act_1955.pdf`  
- **Title:** Subs. by Act 50 of 2003, s. 5, for “period of thirty days” (w.e.f. 23-12-2003).  
- **source_text_sha256:** `0a21d22078702f5668cc6239476c379c890665f35573e851494d0054d125adbb`  
- **source_chunk_id:** `1100752e9162b64cb733598ac092184e`  

**Source excerpt:**

> Subs. by Act 50 of 2003, s. 5, for “period of thirty days” (w.e.f. 23-12-2003). 14 the fact that the parties thereto belonged to the same gotra or pravara or belonged to different religions, castes or sub-divisions of the same caste. (2) Nothing contained in this Act shall be deemed to affect any right recognised by custom or conferred by any special enactment to obtain the dissolution of a Hindu marriage, whether solemnized before or after the commencement of this Act.…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c168 — ANSWERABLE
**Query:** Grounds for divorce under Hindu Marriage Act

| Field | Value |
|---|---|
| expected_intent | `rag` |
| router_prediction | `rag` |
| task_type | `paraphrase` |
| difficulty | `medium` |
| legal_domain | `family` |
| group_id | `hindu_marriage_act_1955__13` |

### Target 1/1
- **Act:** `hindu_marriage_act_1955`  
- **Section:** `13`  
- **Source document:** `hindu_marriage_act_1955.pdf`  
- **Title:** Divorce.—(1) Any marriage solemnized, whether before or after the commencement of this Act,  
- **source_text_sha256:** `3061d6651f0675722162b46a2fa92b114a62d9e6c7e11ab439a6eec7bfc8e475`  
- **source_chunk_id:** `7ef58e489af079213cc2df7e61c9fc19`  

**Source excerpt:**

> Divorce.—(1) Any marriage solemnized, whether before or after the commencement of this Act, may, on a petition presented by either the husband or the wife, be dissolved by a decree of divorce on the ground that the other party— 1[(i) has, after the solemnization of the marriage, had voluntary sexual intercourse with any person other than his or her spouse; or (ia) has, after the solemnization of the marriage, treated the petitioner with cruelty;…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c179 — ANSWERABLE
**Query:** What criminal law covers someone who spreads false information about a product to harm a competitor

| Field | Value |
|---|---|
| expected_intent | `offence_scope` |
| router_prediction | `rag` |
| task_type | `indirect` |
| difficulty | `hard` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__499` |

### Target 1/2
- **Act:** `ipc_1860`  
- **Section:** `499`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Defamation.--Whoever by words either spoken or intended to  
- **source_text_sha256:** `d2f15d46786b487536a201b58d01c5e5a8fb0b0325f4bde02513320faa77569f`  
- **source_chunk_id:** `5b9dd5d1729196fba9ca73619588be38`  

**Source excerpt:**

> Defamation.--Whoever by words either spoken or intended to be read, or by signs or by visible representations, makes or publishes any imputation concerning any person intending to harm, or knowing or having reason to believe that such imputation will harm, the reputation of such person, is said, except in the cases hereinafter excepted, to defame that person.…

### Target 2/2
- **Act:** `ipc_1860`  
- **Section:** `500`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Punishment for defamation.--Whoever defames another shall be  
- **source_text_sha256:** `9b9f48b3e7f1f1b49ec11d736f9bf12cde5dff7bd50df65d2f600be5945f8291`  
- **source_chunk_id:** `0a4de42dae19e05876d4f1cb8e972d25`  

**Source excerpt:**

> Punishment for defamation.--Whoever defames another shall be punished with simple imprisonment for a term which may extend to two years, or with fine, or with both.

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c180 — ANSWERABLE
**Query:** How long can someone be locked up for forcing another person into marriage

| Field | Value |
|---|---|
| expected_intent | `punishment` |
| router_prediction | `rag` |
| task_type | `colloquial` |
| difficulty | `hard` |
| legal_domain | `criminal` |
| group_id | `ipc_1860__366` |

### Target 1/1
- **Act:** `ipc_1860`  
- **Section:** `366`  
- **Source document:** `ipc_1860.pdf`  
- **Title:** Kidnapping, abducting  
- **source_text_sha256:** `8d022e24d2955cef905a310467c0253e6bd99be8ea09257da6e48d9cadb0bc6f`  
- **source_chunk_id:** `4b6480262986a630b44ffc5151c88708`  

**Source excerpt:**

> Kidnapping, abducting or inducing woman to compel her marriage, etc.--Whoever kidnaps or abducts any woman with intent that she may be compelled, or knowing it to be likely that she will be compelled, to marry any person against her will, or in order that she may be forced or seduced to illicit intercourse, or knowing it to be likely that she will be forced or seduced to illicit intercourse, shall be punished with imprisonment of either description for a term which may extend to ten years,…

**Reviewer fields:** `review_decision` | `review_notes` | `reviewed_by` → leave blank in CSV until review.

---
## c182 — NO-ANSWER
**Query:** What are the inheritance rights of a Hindu daughter in ancestral property?

| Field | Value |
|---|---|
| task_type | `no_answer` |
| difficulty | `hard` |
| legal_domain | `family` |
| group_id | `noanswer__hindu_succession_act` |

**Reason believed unanswerable:** Hindu Succession Act 1956 not in indexed corpus

**Corpus-presence evidence:** Named instrument 'Hindu Succession Act 1956' — no matching entry found in corpus_manifest (central corpus scope). | Named instrument 'Hindu Succession Act' — no matching entry found in corpus_manifest (central corpus scope).

**Reviewer fields:** leave blank in CSV until review.

---
## c183 — NO-ANSWER
**Query:** What is the legal framework for surrogacy in India?

| Field | Value |
|---|---|
| task_type | `no_answer` |
| difficulty | `hard` |
| legal_domain | `family` |
| group_id | `noanswer__surrogacy_regulation_act` |

**Reason believed unanswerable:** Surrogacy (Regulation) Act 2021 not in indexed corpus

**Corpus-presence evidence:** Named instrument 'Surrogacy (Regulation) Act 2021' — no matching entry found in corpus_manifest (central corpus scope). | Notes indicate regulatory instrument outside corpus scope.

**Reviewer fields:** leave blank in CSV until review.

---
## c184 — NO-ANSWER
**Query:** How does a Lok Adalat resolve disputes under Indian law?

| Field | Value |
|---|---|
| task_type | `no_answer` |
| difficulty | `hard` |
| legal_domain | `civil_procedural` |
| group_id | `noanswer__legal_services_authorities_lok_adalat` |

**Reason believed unanswerable:** Legal Services Authorities Act 1987 not in indexed corpus

**Corpus-presence evidence:** Named instrument 'Legal Services Authorities Act 1987' — no matching entry found in corpus_manifest (central corpus scope).

**Reviewer fields:** leave blank in CSV until review.

---
## c189 — NO-ANSWER
**Query:** What rights does a transgender person have under Indian law?

| Field | Value |
|---|---|
| task_type | `no_answer` |
| difficulty | `hard` |
| legal_domain | `constitutional` |
| group_id | `noanswer__transgender_persons_protection_act` |

**Reason believed unanswerable:** Transgender Persons (Protection of Rights) Act 2019 not in indexed corpus

**Corpus-presence evidence:** Named instrument 'Transgender Persons (Protection of Rights) Act 2019' — no matching entry found in corpus_manifest (central corpus scope).

**Reviewer fields:** leave blank in CSV until review.

---
## c190 — NO-ANSWER
**Query:** What benefits does the Employees State Insurance Act provide?

| Field | Value |
|---|---|
| task_type | `no_answer` |
| difficulty | `medium` |
| legal_domain | `labour` |
| group_id | `noanswer__esi_act` |

**Reason believed unanswerable:** Employees State Insurance Act 1948 not in indexed corpus (EPF Act IS indexed but ESI Act is not)

**Corpus-presence evidence:** Named instrument 'Employees State Insurance Act 1948' — no matching entry found in corpus_manifest (central corpus scope). | Named instrument 'EPF Act IS indexed but ESI Act' — no matching entry found in corpus_manifest (central corpus scope). | Notes indicate state-law / outside central corpus scope.

**Reviewer fields:** leave blank in CSV until review.

---
