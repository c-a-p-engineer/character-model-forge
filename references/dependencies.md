# Dependencies and provenance

Audit snapshot 2026-11-28. The four-head run used the existing Codex Cloud system Python 3.13.5, Pillow 11.1.0, and FFmpeg/ffprobe 7.1.5 with libx264. The build and renderer use local files. The MP4 preview calls the local FFmpeg executable with an argument list. No model weights or network services are required at runtime.

| Dependency | License and source | Maintenance and usage evidence | Replacement |
| --- | --- | --- | --- |
| Pillow 11.1.0 | MIT-CMU, commercial use allowed subject to the copyright and permission notices on redistribution. Only the installed dependency is used. [Tagged license](https://github.com/python-pillow/Pillow/blob/11.1.0/LICENSE) | Established PIL fork and published Python releases. GitHub snapshot 14,026 stars, 2,661 forks, 396 listed contributors. Repository activity observed on the audit date. [Project](https://github.com/python-pillow/Pillow) | PNG, RGBA and JSON are open formats. Another image library can replace the small set of masks, crops, affine transforms and compositing calls. |
| FFmpeg 7.1.5 | FFmpeg core is LGPL-2.1-or-later. The tested Debian build with libx264 uses GPL-2.0-or-later terms. The CLI is invoked locally. [Upstream legal notes](https://ffmpeg.org/legal.html) · [Upstream release](https://github.com/FFmpeg/FFmpeg/tree/n7.1.5) | Established encoder/decoder with releases and distribution packages. GitHub mirror snapshot 68,293 stars, 14,769 forks, 312 listed contributors. Repository activity observed on the audit date. [Project mirror](https://github.com/FFmpeg/FFmpeg) | Model and PNG rendering have no FFmpeg dependency. Replace only demo encoding, decoding and stream probing if needed. |
| Four-head fixture | Owner-supplied experiment material. Original bytes and fixture provenance retained. Generated asset redistribution terms are separate from the code's MIT license. [Fixture provenance](../examples/fixtures/blonde-red-eyes/README.md) | Resolved from the project's public `master` and verified by the manifest blob ID. | Portable editable RGBA parts and local model artifacts. |

GitHub contributor counts reflect the public API listing, which may omit contributors or aggregate identities. No external Skill was imported. The local skill captures the tested methods and avoids runtime reliance on small external repositories. Standard binary distributions should be fetched from the official Python package or OS repository. Use the existing known fixture for the pinned first-mission reproduction and review current upstream advisories before processing untrusted inputs or choosing a production build.

## Optional experimental dependency (2026-12-03)

[Forma 0.4.0 evaluation](forma.md) is isolated from the baseline. Source revision and upstream MIT license are recorded; actual runtime, maintenance, transitive license and supply-chain review remain pending. No automatic installation or vendored code.
