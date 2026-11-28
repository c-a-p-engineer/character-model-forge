"""Verify the checkpoint reports and package only the generated deliverables."""
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile

import PIL


EXPECTED = ["idle", "blink", "gaze", "hair", "wave_left", "wave_right", "legs", "speech"]


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(root, font):
    included = sorted(file for file in (root / "voice").rglob("*") if file.is_file())
    summary = {}
    timelines = set()
    for proportion in (2, 4, 6):
        out = root / f"{proportion}heads"
        report = json.loads((out / "report.json").read_text(encoding="utf-8"))
        scenes = report["scenes"]
        if ([scene["id"] for scene in scenes] != EXPECTED or report["frames"] != 769 or report["fps"] != 24
                or not all(scene["passed"] and scene["narration"] and not scene["clipped_frames"] for scene in scenes)
                or report["neutral"] != {"silhouette_iou": 1.0, "rgb_mae_on_background": 0.0,
                                         "changed_alpha_pixels": 0}):
            raise RuntimeError(f"Baseline checks failed for {proportion}-head fixture: {out / 'report.json'}")
        timelines.add(digest(out / "audio-timeline.wav"))
        included.extend(out / file for file in ("motion-suite.mp4", "poses.png", "report.json"))
        included.append(out / "model/rig.json")
        included.extend(sorted((out / "model/parts").glob("*.png")))
        summary[str(proportion)] = {
            "frames": report["frames"],
            "max_joint_probe_loss": max(scene["max_joint_loss"] for scene in scenes),
            "max_extra_detached_pixels": max(scene["max_extra_detached_pixels"] for scene in scenes),
        }
    if len(timelines) != 1:
        raise RuntimeError("The three videos do not use the same PCM timeline")
    report_path = root / "checkpoint.json"
    report_path.write_text(json.dumps({
        "git_commit": command("git", "rev-parse", "HEAD"),
        "tracked_changes_present": bool(command("git", "status", "--porcelain", "--untracked-files=no")),
        "python": platform.python_version(), "pillow": PIL.__version__,
        "ffmpeg": command("ffmpeg", "-version").splitlines()[0],
        "font_sha256": digest(font),
        "voice_credit": "VOICEVOX:ずんだもん", "timeline_sha256": timelines.pop(),
        "fixtures": summary,
        "files": {file.relative_to(root).as_posix(): digest(file) for file in included},
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with ZipFile(root / "baseline.zip", "x", compression=ZIP_DEFLATED) as archive:
        for file in [report_path, *included]:
            archive.write(file, file.relative_to(root))
    with ZipFile(root / "baseline.zip") as archive:
        if archive.testzip() is not None:
            raise RuntimeError("Checkpoint archive integrity check failed")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
