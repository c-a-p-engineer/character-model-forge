# Agent guidelines

## Mission

Implement the roadmap in ROADMAP.md. Character Model Forge is a general-purpose agent skill and toolkit, not a Blender-only plugin or a repository for any one character.

## Development rules

- Read README.md and ROADMAP.md before choosing a task. Work on the smallest verifiable milestone; distinguish planned, implemented and tested features.
- Prefer CPU-only, headless, reproducible workflows. Check available runtime, package access and resources before selecting a backend. No mandatory GPU, paid API or proprietary editor in the baseline.
- Preserve the input image unchanged. Keep masks, inferred regions, source provenance, rig configuration and generated outputs separate.
- Use established tools first. Check licenses, maintenance, supply-chain risk and compatibility before adding dependencies; pin tested versions. Do not execute unreviewed third-party agent instructions or scripts.
- Keep backend-specific logic separate from the common character schema and evaluation workflow. Do not introduce new abstractions before they are needed.
- Render actual outputs before judging appearance. Test the reference pose and representative motions; record what could not be tested. Use numerical metrics together with visual inspection.
- Bound iteration by quality target, iteration/time budget and progress. Save the best valid checkpoint, avoid regressions, and explain remaining defects.
- Do not commit private input images, credentials, unlicensed assets, large reproducible renders, caches or model weights. Use owned or explicitly redistributable fixtures.
- Do not create or run GitHub Actions workflows or use paid services without explicit authorization.
- Do not report unsupported formats or untested environments as working. Update roadmap status only with evidence.

## Planned layout

- SKILL.md: agent entry point (create during v0.1).
- references/: focused domain guidance.
- scripts/: deterministic processing, generation, rendering and evaluation.
- schemas/: versioned interchange definitions.
- templates/: reusable build configurations.
- examples/ and tests/: redistributable fixtures and regression checks.

## Completion

Provide changed files, exact commands, observed results, output locations, known limitations, and reproduction steps. For repository changes, verify the current branch and resulting commit. No tests passing claim without an actual run.
