# Sarathi AI

Sarathi AI is a Hindi-first assistant project with a web interface, a Cloudflare Worker backend, and an Android WebView application.

> **Status:** The app and its CI workflows are under active development. Passing builds and synthetic tests do not establish production readiness, model quality, or complete security.

## Project components

- Web client: `index.html`, `app.js`, `style.css`, and `voice.js`.
- Backend: `worker.js`, configured through `wrangler.toml`.
- Android wrapper: `android-app/`.
- Automated checks: `.github/workflows/` and `tests/`.
- From-scratch model research: `docs/sarathi-from-scratch/`.

## Development checks

Run the repository's validation workflow and the relevant local tests before proposing changes. The from-scratch research track documents its current test commands and prerequisites in [docs/sarathi-from-scratch/README.md](docs/sarathi-from-scratch/README.md).

The research-track smoke tests use tiny synthetic fixtures. They test code paths such as tokenization, checkpoint save/resume, and inference plumbing; they are **not** a real training corpus and do not demonstrate model capability.

## Model research status

The from-scratch track is a small decoder-only Transformer research baseline, separate from the provider-backed app. The repository documentation currently reports no reviewed training corpus, versioned approved dataset bundle, or real trained checkpoint.

Do not add or train on a dataset until its exact source, license, collection rights, privacy implications, language quality, and evaluation split have received the required human review. Template fields or automated manifest checks do not independently establish legal permission or reviewer identity.

## Safety and release boundaries

- Do not commit credentials, secrets, private prompts, or personal data.
- Do not treat a successful APK build as a tested or approved app release.
- Do not treat a successful deployment workflow as proof of security or service reliability.
- Keep the local research inference server loopback-only; it is not a public production API.
- Do not describe Sarathi as a trained, production-ready, or fully secure general-purpose model without independent evidence.

See [docs/sarathi-from-scratch/README.md](docs/sarathi-from-scratch/README.md) for the research design, dataset gates, evaluation requirements, and explicit limitations.
