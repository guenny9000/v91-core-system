# MAX-BEST Public Influence Transparency Record

**Status: PROPOSED DATA CONTRACT — NOT A LIVE REGISTER, INVESTIGATION, OR FINDING.**

This specification defines a privacy-minimized record format for examining how organizations interact with public decision-making. It covers lobbying disclosures, policy funding, public procurement, consultations, regulatory decisions, and documented revolving-door disclosures.

It does not establish that lobbying is improper, that a decision was bought, or that a person or organization committed misconduct. Lawful advocacy, documented influence, conflicts of interest, administrative errors, and proven legal violations are different categories and must remain distinct.

## 1. Purpose and scope

The record format is intended to help journalists, researchers, civil-society groups, auditors, public-interest organizations, and participating V91 nodes organize public evidence consistently.

Use it only for information that is lawfully public or explicitly authorized for this purpose. The schema is organization-level by design: it has no fields for private individuals, personal contact details, home addresses, credentials, or confidential source identities.

## 2. Evidence lifecycle

1. **Capture the exact public record.** Preserve publisher, title, source class, URL, publication timestamp, retrieval timestamp, and document or archive identifier where available.
2. **Describe the activity neutrally.** Record what the source documents, the relevant dates, the jurisdiction, and the decision process. Do not infer motive from access, donations, meetings, or contracts alone.
3. **Connect it to a decision only where supported.** If the relationship between the activity and a public decision is not established, use `not_established`.
4. **Include counter-evidence.** Record public responses, corrections, contrary official documents, court outcomes, and relevant context. A missing response is not proof.
5. **Classify cautiously.** `DOCUMENTED` means the cited record documents the described event. `CORROBORATED` is a human review conclusion requiring multiple genuinely independent sources, including primary evidence. `DISPUTED` means material evidence conflicts. `UNKNOWN` means the evidence is insufficient.
6. **Correct by append-only supersession.** Do not silently overwrite an earlier record. Create a new record and link it with `supersedes_record_id`.
7. **Publish with limitations.** Provide the evidence links and methodology. Remove personal data and confidential details; retain a correction channel.

The schema validates data shape only. It cannot authenticate a publisher, determine whether two sources are independent, check legal compliance, establish causation, or prove that a record is true.

## 3. Source hierarchy

Prefer primary records, for example:

- Official lobbying and transparency registers.
- Parliamentary agendas, committee records, questions, hearings, and published submissions.
- Government and regulator decisions, impact assessments, consultation responses, and published meeting records.
- Public procurement notices, award notices, contract registers, and audit reports.
- Court judgments and official enforcement decisions.
- Publicly disclosed organizational accounts, donations, grants, and annual reports.

Secondary journalism and independent research can provide leads, context, and corroboration. Trace material claims back to the underlying primary record wherever possible. Two articles repeating the same press release are not two independent sources.

## 4. What the record must not claim

Do not treat any of the following as proof of corruption or unlawful conduct by itself:

- A lobbying meeting or a registered contact.
- A political donation or disclosed grant.
- A public contract or procurement award.
- A former official taking a private-sector role.
- A policy outcome that benefits an industry.
- Similar wording across submissions or public statements.

These may justify further transparent examination, but a finding requires evidence of the relevant rule, conduct, causal link, and competent legal or independent assessment. Attribute allegations to their source and preserve denials and contrary findings.

## 5. Privacy, safety, and due process

- Do not publish private personal data, private contact details, credentials, protected whistleblower identities, or non-public documents.
- Do not infer private relationships or motives.
- Do not publish exploitable access details or security-sensitive information.
- Preserve lawful speech, association, advocacy, and the right to criticize government or business.
- Provide a visible correction path and retain the history of material corrections.
- Refer credible evidence of possible violations to competent independent oversight bodies; do not conduct private punishment or harassment.

## 6. Interoperability and use

File: `schemas/influence-transparency-record.schema.json`

Schema identifier: `v91.influence-record.v1`

The schema is a proposed exchange contract. It is not yet a running ingestion service, public database, crawler, or automatic allegation detector. It must not be used to scrape private systems or access third-party accounts.

Suggested interoperable workflow:

`PUBLIC_SOURCE -> RECORD -> HUMAN_REVIEW -> CORRECTION_WINDOW -> PUBLIC_SUMMARY`

Any future ingestion tool should be read-only by default, rate-limited, source-attributed, and independently reviewed before public release. A parser or successful schema check is not a finding.

## 7. Acceptance criteria for a future implementation

- Strictly reject unknown fields and non-HTTPS evidence URLs.
- Preserve publication time separately from retrieval and record-creation time.
- Require source metadata and at least one evidence reference.
- Require a primary source and recorded human review metadata before a record may be labelled `CORROBORATED`; human reviewers must separately confirm source independence.
- Preserve counter-evidence, limitations, and supersession history.
- Reject personal-data and credential fields by schema design; perform a separate privacy review of free-text fields.
- Never auto-label a subject corrupt, criminal, captured, or guilty.
- Keep ingestion read-only; no external system access, modification, or enforcement.
- Publish test evidence and the exact revision. Do not claim real-world impact until an independently reviewed pilot demonstrates it.

**Core rule:** Make influence visible through public evidence, not accusation. Transparency must apply equally to governments, companies, associations, contractors, unions, NGOs, and other organized interests.
