# Audit of the FIRST 100 OpenAlex candidate titles (2026-11-25)

Source: \`reports/screening_queue_v0.1/screening_queue.csv\`, SHA-256
\`f815412a33ab2ccb56e3a66f9e8dd1856b1b1bc980188bb2eb82b08eeb85ea07\`.
Records are *unscreened*. This audit uses titles and identifiers as evidence for
search-quality assessment, NOT the full texts, verified effect estimates, or
human-study eligibility determinations.

## Key findings

1. **Heuristic ranking misprioritizes studies.** The 2023 systematic review
   "Teachers' pedagogical competences in higher education: A systematic
   literature review" (DOI 10.53761/1.20.01.07) is class C, even though its
   title directly matches the topic. This illustrates why class C must never
   be auto-excluded. "Advancing open learning through interactive open
   educational resources" (DOI 10.1007/s44217-026-01236-z) is class A,
   although its title does not directly identify faculty-development
   intervention outcomes.

2. **Multiple entries may refer to one work.** "From Utopia Through Dystopia:
   Charting a Course for Learning Analytics in Competency-Based Medical
   Education" appears in 2024 with repository DOI 10.32920/27926442 and in
   2021 with journal DOI 10.1097/ACM.0000000000004092. Check versions,
   publication history and whether these represent the same intellectual work.
   Do not silently deduplicate by identical titles without verification.

3. **Peer review reports are indexed as separate OpenAlex items.** Multiple
   entries titled "Peer Review Report For: YouTube Videos as a Tool for
   Faculty Development in Medical Education" (DOIs starting
   10.21956/mep.19538.r...) should not be mistakenly counted as independent
   faculty-development interventions.

4. **Candidate core sources, by title only (check actual texts):**
   - "University teaching induction programmes. A systematic literature
     review" (DOI 10.1080/19415257.2022.2147577)
   - "Peer review of teaching in higher education: A systematic review of its
     impact on the professional development of university teachers from the
     teaching expertise perspective" (DOI 10.1016/j.edurev.2020.100333)
   - "Does PhD qualification improve pedagogical competence? A study on
     teaching and training in higher education" (DOI 10.1108/JARHE-02-2019-0049)
   - "How is a professional development programme related to the development
     of university teachers’ self-efficacy beliefs and teaching conceptions?"
     (DOI 10.1016/j.stueduc.2020.100966)
   - "Coaching as a Professional Development Strategy for Adjunct Instructors
     in a Colombian University" (DOI 10.15446/profile.v21n1.71362)
   - "An ecological lens on the professional development of university
     teachers" (DOI 10.1080/13562517.2021.2021394)
   - "A vision of You-topia: Personalising professional development of
     teaching in a diverse academic workforce" (DOI 10.53761/1.13.4.5)
   - "The role of informal conversations in developing university teaching?"
     (DOI 10.1080/03075079.2016.1265498)

5. **Scope contamination.** Some records concern schoolteachers or medical
   trainee competency-based assessment rather than the direct university
   teaching staff development process. Title-based auto-inclusion would
   contaminate a quantitative calibration.

## Decision and next step

- Keep the complete 100-row queue as a provenance-preserving diagnostic corpus.
- Do NOT use A/B/C as scientific quality labels or eligible/not-eligible calls.
- Run a more scoped *title and abstract* OpenAlex retrieval using explicit
  Boolean concepts. Preserve search-query IDs, pagination limits and date range.
- Inspect relevance of new candidates; design two-reviewer manual screening
  before any extraction of experimental effects.
- Never report journal studies, peer-review reports and preprints as independent
  impact studies without verifying provenance.
- The full policy simulator is still synthetic and not calibrated to measured
  education impacts.

Reference: https://help.openalex.org/api/searching/
