# Sarathi dataset candidate register

Last reviewed: 2026-12-13

This register is a research shortlist, **not an approval to download, ingest, train on, redistribute, or publish any dataset**. A public download link or a dataset-level license statement does not by itself prove that every underlying document is cleared for every intended use.

## Current decision

- No real training corpus has been accepted into Sarathi.
- Do not create train/validation/test manifests or mark a dataset approved until the exact release, files, license evidence, source provenance, privacy review, and fluent-language review have been recorded.
- Keep raw data out of Git. Store only manifests, hashes, review records, and non-sensitive aggregate reports in the repository.

## Candidates for a Hindi/English pilot

| Candidate | Publicly documented information | Initial decision | Required checks before any use |
|---|---|---|---|
| HPLT Monolingual Datasets 3.0 | Official release page states the packaging is CC0, while explicitly saying HPLT does not own the extracted text and users remain responsible for legal compliance. Hindi (hin_Deva) is listed at about 59.97 GB; English (eng_Latn) at about 32.58 TB. | **Research candidate only; not approved.** Full English release is far beyond a small pilot. | Use only a deliberately small, documented sample if the project owner can lawfully use it. Inspect source URLs/domains, robots/opt-out and PII metadata, language quality, and applicable rights for sampled documents. Preserve original document IDs and source references. |
| AI4Bharat IndicCorpV2 | AI4Bharat's IndicBERT repository says datasets created as part of the work are CC0 and links to IndicCorpV2. The Hugging Face dataset card is public, but its visible metadata does not show an explicit license tag. | **Promising research candidate; not approved.** | Preserve the official README as license evidence; confirm that the specific downloaded release is the described corpus; inspect available per-document provenance and source rights. If provenance cannot be traced sufficiently for the project's review policy, reject it for training. |
| AI4Bharat Sangraha | Dataset card declares CC-BY-4.0 and separates verified, unverified, and synthetic components. | **Candidate requiring component-level review; not approved.** | Record the exact revision and selected language/component files. Review attribution obligations and source provenance. Do not silently mix verified, unverified, and synthetic subsets. Keep any excluded subset out of manifests. |
| Original AI4Bharat IndicCorp | Official IndicNLP page declares CC-BY-NC-4.0 and describes data collected from web sources including news, magazines, and books. | **Do not use for the current pilot.** Non-commercial terms and source-level rights require a separate explicit decision. | Reconsider only if the intended use is confirmed to fit the license and every source-level concern is resolved. |

## Primary source records

1. HPLT 3.0 release and terms: https://hplt-project.org/datasets/v3.0
2. AI4Bharat IndicBERT README (IndicCorpV2 link and CC0 dataset statement): https://raw.githubusercontent.com/AI4Bharat/IndicBERT/main/README.md
3. AI4Bharat IndicCorpV2 dataset card: https://huggingface.co/datasets/ai4bharat/IndicCorpV2
4. AI4Bharat Sangraha dataset card: https://huggingface.co/datasets/ai4bharat/sangraha
5. Original IndicCorp official catalog and CC-BY-NC-4.0 notice: https://indicnlp.ai4bharat.org/corpora/

## Pilot acceptance checklist

A human reviewer must complete these items for each exact dataset release and each selected component:

- [ ] Exact dataset revision, retrieval date, and file list recorded.
- [ ] License text/version and permitted intended uses recorded.
- [ ] Source/rightsholder and source-level restrictions reviewed.
- [ ] Privacy/PII review completed; rejected material excluded.
- [ ] Language identification and sample quality checked by a fluent Hindi or English reviewer.
- [ ] Document IDs, source URLs, hashes, transformations, and exclusions traceable.
- [ ] Train/validation/test splits are document-disjoint and independently hashed.
- [ ] Training and evaluation approval scopes are separate.
- [ ] `validate_dataset_bundle.py --require-ready` passes on the actual files.
- [ ] Reviewer identity, date, evidence, and unresolved limitations recorded.

A passing automated audit only checks the supplied metadata and files. It does not independently prove copyright permission, privacy compliance, reviewer identity, or model quality. Do not train until the human review and all technical gates are complete.
