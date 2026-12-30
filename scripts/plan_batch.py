"""Validate explicit 3D job briefs and emit a deterministic, non-executing work plan."""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {
    "human": {
        "humanoid": ["neutral", "arm_raise", "walk", "run", "jump_land", "blink_and_speech"],
        "portrait": ["neutral", "blink", "gaze", "head_turn", "mouth_shapes"],
    },
    "object": {
        "hinged": ["closed", "open", "intermediate"],
        "sliding": ["retracted", "extended", "intermediate"],
        "rotating": ["rest", "rotate_cycle", "stop"],
        "wheeled": ["rest", "roll", "turn"],
        "assembly": ["attached", "detach", "reattach"],
    },
    "robot": {
        "biped": ["idle", "step", "turn", "arm_gesture"],
        "quadruped": ["stance", "step_cycle", "turn"],
        "wheeled": ["rest", "roll", "turn"],
        "tracked": ["rest", "belt_cycle", "turn"],
        "articulated": ["rest", "pose_extrema", "return"],
    },
    "animal": {
        "quadruped": ["idle", "walk", "turn"],
        "bird": ["rest", "wing_fold", "flap"],
        "aquatic": ["rest", "swim", "turn"],
        "crawler": ["rest", "crawl", "turn"],
        "biped": ["idle", "step", "turn"],
    },
}
COMMON_GATES = ["source_rights_and_provenance", "observed_vs_inferred",
                "finite_geometry_and_intended_surface", "matched_view_visual_review",
                "actual_export_reload", "reproducible_source", "unchanged_scope"]
SUBJECT_GATES = {
    "human": ["base_proportions", "face_hair_identity", "clothes_and_attachment_fit"],
    "object": ["dimensions_and_pivots", "surface_and_material", "intended_contact"],
    "robot": ["core_shell_and_joint_location", "rigid_modules_and_intended_gaps", "visual_contacts"],
    "animal": ["species_silhouette_and_joint_layout", "body_surface_and_appendages", "contact_or_support"],
}
MOTION_GATES = {
    "human": ["skin_weights_and_joint_deformation", "hair_cloth_and_skin_clearance", "relevant_face_controls"],
    "object": ["moving_part_pivots_and_allowed_travel", "interference_and_intended_contact"],
    "robot": ["rigid_part_hierarchy_and_pose_extrema", "visual_gap_and_clearance", "support_or_wheel_belt_contact"],
    "animal": ["species_specific_timing", "joint_volume_and_skin_weights", "appendage_clearance_and_contact"],
}
OPERATIONS = {"new", "adapt", "motion", "material"}
DELIVERY = {"static", "animated"}
FORMATS = {"glb", "blend", "vrm"}
JOB_KEYS = {"id", "subject", "brief", "operation", "delivery", "format", "motion_profile",
            "motion_cases", "source", "max_iterations"}
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}\Z")

def fail(message):
    raise ValueError(message)

def bounded_int(value, label, lo, hi):
    if type(value) is not int or not lo <= value <= hi:
        fail(f"{label} must be an integer in {lo}..{hi}")
    return value

def plan(batch):
    if not isinstance(batch, dict) or set(batch) != {"schema_version", "max_parallel", "jobs"}:
        fail("expected schema_version, max_parallel and jobs")
    if type(batch["schema_version"]) is not int or batch["schema_version"] != 1:
        fail("unsupported schema_version")
    workers = bounded_int(batch["max_parallel"], "max_parallel", 1, 16)
    jobs = batch["jobs"]
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 100:
        fail("jobs must contain 1..100 job objects")
    result, seen = [], set()
    for index, job in enumerate(jobs):
        if not isinstance(job, dict) or set(job) - JOB_KEYS:
            fail(f"job {index}: unknown fields or non-object")
        required = JOB_KEYS - {"motion_cases", "source"}
        if not required <= set(job):
            fail(f"job {index}: missing {sorted(required-set(job))}")
        jid = job["id"]
        if not isinstance(jid, str) or not ID.fullmatch(jid) or jid in seen:
            fail(f"job {index}: unsafe or duplicate id")
        seen.add(jid)
        subject, mode = job["subject"], job["operation"]
        delivery, fmt, profile = job["delivery"], job["format"], job["motion_profile"]
        if not all(isinstance(x, str) for x in (subject, mode, delivery, fmt, profile)):
            fail(f"{jid}: subject, operation, delivery, format and motion_profile must be strings")
        if subject not in PROFILES or mode not in OPERATIONS or delivery not in DELIVERY or fmt not in FORMATS:
            fail(f"{jid}: unsupported subject, operation, delivery or format")
        brief = job["brief"]
        if not isinstance(brief, str) or not brief.strip():
            fail(f"{jid}: brief required")
        if job.get("source") is not None and (not isinstance(job["source"], str) or not job["source"].strip()):
            fail(f"{jid}: source must be a nonempty reference or null")
        if mode != "new" and not job.get("source"):
            fail(f"{jid}: scoped edits need a source reference")
        budget = bounded_int(job["max_iterations"], f"{jid} max_iterations", 1, 20)
        custom = job.get("motion_cases")
        if delivery == "static":
            if profile != "none" or custom or mode == "motion":
                fail(f"{jid}: static jobs must use motion_profile=none; no motion-only edit")
            cases = []
        else:
            if profile not in PROFILES[subject]:
                fail(f"{jid}: {profile} is not a motion profile for {subject}")
            if custom is None:
                cases = PROFILES[subject][profile].copy()
            elif not isinstance(custom, list) or not custom or not all(isinstance(c, str) and c.strip() for c in custom):
                fail(f"{jid}: motion_cases must be a nonempty array of strings")
            else:
                cases = list(dict.fromkeys(custom))
        if fmt == "vrm" and (subject not in {"human", "robot"} or
                              (subject == "robot" and profile not in {"biped", "none"})):
            fail(f"{jid}: nonhumanoid route requires glb or blend; use separately verified VRM adaptation")
        # Build scope controls the phases; checks remain relevant to affected parts.
        stages = ["intake_and_rights", "reference_measurement"]
        if mode in {"new", "adapt"}:
            stages += ["model", "rig_and_motion" if delivery == "animated" else "static_geometry", "materials"]
        elif mode == "motion":
            stages += ["preserve_geometry_and_edit_motion"]
        else:
            stages += ["preserve_geometry_and_edit_materials"]
        stages += ["export_reload", "visual_review", "repair_and_recheck", "register_best_candidate"]
        gates = COMMON_GATES + SUBJECT_GATES[subject]
        if delivery == "animated":
            gates += MOTION_GATES[subject] + ["representative_motion_and_intermediate_frames"]
        if fmt == "vrm":
            gates += ["actual_vrm_validation_and_target_mapping"]
        outputs = ["editable_source", f"asset.{fmt}", "matched_view_sheet", "detail_views", "qa_report", "regeneration_steps"]
        if delivery == "animated":
            outputs += ["motion_preview", "motion_clip_manifest"]
        skill = f"skills/forge-{subject}/SKILL.md"
        if not (ROOT / skill).is_file():
            fail(f"{jid}: specialist not found")
        result.append({
            "id": jid, "subject": subject, "brief": brief, "source": job.get("source"),
            "operation": mode, "delivery": delivery, "format": fmt,
            "motion_profile": profile, "motion_cases": cases,
            "skill": skill, "work_directory": f"jobs/{jid}",
            "max_iterations": budget, "stages": stages, "review_gates": gates, "expected_artifacts": outputs,
            "status": "planned_only",
        })
    return {"schema_version": 1, "status": "plan_only_no_models_generated",
            "max_parallel": workers, "job_count": len(result), "jobs": result}

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch", type=Path)
    parser.add_argument("--output", type=Path, help="new JSON file; never overwrite an existing plan")
    args = parser.parse_args(argv)
    try:
        result = plan(json.loads(args.batch.read_text(encoding="utf-8")))
        payload = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(payload)
        else:
            print(payload, end="")
    except (ValueError, OSError) as exc:
        print(f"batch plan rejected: {exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    sys.exit(main())
