"""Build and render the layered PNG backend. Coordinates are source pixels."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def git_blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def local_png(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or path.suffix.lower() != ".png":
        raise ValueError(f"Expected a PNG inside the asset directory: {relative}")
    return path


def asset_id(name):
    return isinstance(name, str) and name.isascii() and name.replace("_", "").isalnum()


def validate_poses(poses, names):
    if len(poses) < 2 or poses[0] != {"id": "neutral"}:
        raise ValueError("Start the pose list with an unmodified neutral and add at least one motion pose")
    known = set()
    for pose in poses:
        name = pose["id"]
        if not asset_id(name) or name in known:
            raise ValueError(f"Invalid or duplicated pose ID: {name}")
        if set(pose.get("angles", {})) - names:
            raise ValueError(f"Unknown part in pose {name}")
        known.add(name)


def rgba(path):
    with Image.open(path) as source:
        if source.mode != "RGBA" or source.width * source.height > 16_000_000:
            raise ValueError(f"Expected an RGBA image no larger than 16 megapixels: {path}")
        return source.copy()


def tile(image, path, root):
    bounds = image.getchannel("A").getbbox()
    if bounds is None:
        raise ValueError(f"Empty part: {path.name}")
    image.crop(bounds).save(path)
    return {"file": path.relative_to(root).as_posix(), "origin": list(bounds[:2])}


def validate_parts(parts, base):
    known = set()
    for part in parts:
        name, parent = part["id"], part["parent"]
        if name in known or (parent is not None and parent not in known):
            raise ValueError(f"Invalid or out-of-order hierarchy at {name}")
        if (parent is None) != (name == base):
            raise ValueError(f"Only the base part may have no parent: {name}")
        if name != base and not part.get("polygon"):
            raise ValueError(f"Missing guide polygon: {name}")
        if not asset_id(name):
            raise ValueError(f"Unsafe part ID: {name}")
        known.add(name)
    if base not in known:
        raise ValueError("Base part is missing")
    return known


def polygon_mask(size, points):
    mask = Image.new("L", size)
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask


def color_at(source, point):
    color = source.getpixel(point)
    if color[3] < 240:
        raise ValueError(f"Inferred texture was sampled outside opaque artwork: {point}")
    return (*color[:3], 255)


def face_tiles(source, guide, point, target, root):
    overlays = {}
    for state, entries in (("blink", guide["blink"]), ("mouth", [guide["mouth"]])):
        layer = Image.new("RGBA", source.size)
        for entry in entries:
            local = Image.new("RGBA", source.size)
            draw = ImageDraw.Draw(local)
            boundary = [point(p) for p in entry["mask"]]
            mask = polygon_mask(source.size, boundary).filter(ImageFilter.GaussianBlur(1.7))
            skin = Image.new("RGBA", source.size, color_at(source, point(entry["sample"])))
            skin.putalpha(mask)
            local.alpha_composite(skin)
            if state == "blink":
                draw.line([point(p) for p in entry["stroke"]], fill="#4a2b2c",
                          width=max(1, point((2, 0))[0]), joint="curve")
            else:
                x0, y0, x1, y1 = entry["oval"]
                draw.ellipse((*point((x0, y0)), *point((x1, y1))), fill="#49242a")
                draw.ellipse((*point((x0 + 4, y0 + 5)), *point((x1 - 4, y1 - 1))), fill="#da777c")
            layer.alpha_composite(local)
        overlays[state] = tile(layer, target / f"{state}.png", root)
    return {"part": guide["part"], "overlays": overlays, "provenance": "inferred expression paint"}


def gaze_tiles(source, guide, point, target, root):
    eyes = []
    for index, boundary in enumerate(guide["apertures"], start=1):
        mask = polygon_mask(source.size, [point(p) for p in boundary])
        layer = source.copy()
        layer.putalpha(mask)
        eyes.append(tile(layer, target / f"gaze-{index}.png", root))
    return {"shift": point((guide["shift"], 0))[0], "eyes": eyes}


def gaze_image(tile_image, offset):
    """Move each pupil while holding the aperture corners fixed."""
    alpha = tile_image.getchannel("A")
    mesh = []
    for y in range(tile_image.height):
        bounds = alpha.crop((0, y, alpha.width, y + 1)).getbbox()
        if not bounds or bounds[2] - bounds[0] < 4:
            continue
        left, _, right, _ = bounds
        center = (left + right) / 2
        moved = round(center + max(-.24 * (right - left), min(offset, .24 * (right - left))))
        for x0, x1, s0, s1 in ((left, moved, left, center), (moved, right, center, right)):
            mesh.append(((x0, y, x1, y + 1), (s0, y, s0, y + 1, s1, y + 1, s1, y)))
    return tile_image.transform(tile_image.size, Image.Transform.MESH, mesh, Image.Resampling.BILINEAR)


def build(guide_path, output, variant):
    guide = read_json(guide_path)
    if guide["schema_version"] != 1:
        raise ValueError("Expected guide schema version 1")
    source_path = local_png(guide_path.parent, guide["source"])
    encoded = source_path.read_bytes()
    blob = git_blob(encoded)
    if blob != guide["git_blob_sha1"]:
        raise ValueError("Source image does not match its recorded Git blob")
    source = rgba(source_path)
    width, height = source.size
    guide_w, guide_h = guide["coordinates"]
    sx, sy = width / guide_w, height / guide_h

    def point(xy):
        return round(xy[0] * sx), round(xy[1] * sy)

    parts = guide["parts"]
    names = validate_parts(parts, guide["base"])
    validate_poses(guide["poses"], names)

    output.mkdir(parents=True, exist_ok=False)
    assets = output / "parts"
    assets.mkdir()
    source_alpha = source.getchannel("A")
    remaining = source_alpha.copy()
    manifest_parts = {}
    for part in reversed(parts):
        name = part["id"]
        if name == guide["base"]:
            alpha = remaining
        else:
            mask = polygon_mask(source.size, [point(p) for p in part["polygon"]])
            alpha = ImageChops.multiply(remaining, mask)
            remaining = ImageChops.subtract(remaining, alpha)
        region = source.copy()
        region.putalpha(alpha)
        piece = tile(region, assets / f"{name}.png", output)
        record = {key: part[key] for key in ("id", "parent", "z")}
        record.update(piece, pivot=point(part["pivot"]), provenance="visible reference pixels")
        joint = part.get("joint")
        if joint:
            record["probe"] = round(joint["probe"] * sx)
            if variant != "cutouts":
                center = point(part["pivot"])
                dx, dy = point(joint["radius"])
                oversampled = Image.new("RGBA", (4 * dx + 2, 4 * dy + 2))
                pen = ImageDraw.Draw(oversampled)
                pen.ellipse((1, 1, 4 * dx, 4 * dy),
                            fill=color_at(source, point(joint["sample"])),
                            outline="#68453f", width=max(2, round(sx)))
                fill = oversampled.resize((2 * dx + 1, 2 * dy + 1), Image.Resampling.LANCZOS)
                cap_path = assets / f"{name}-cap.png"
                fill.save(cap_path)
                record["underpaint"] = {
                    "file": cap_path.relative_to(output).as_posix(),
                    "origin": [center[0] - dx, center[1] - dy],
                    "provenance": "inferred from adjacent texture color",
                }
        manifest_parts[name] = record
    model = {
        "schema_version": 1, "backend": "layered-png", "id": guide["id"], "variant": variant,
        "canvas": list(source.size),
        "source": {"file": source_path.name, "git_blob_sha1": blob,
                   "sha256": hashlib.sha256(encoded).hexdigest()},
        "parts": [manifest_parts[part["id"]] for part in parts],
        "face": face_tiles(source, guide["face"], point, assets, output),
        "poses": guide["poses"],
    }
    if "gaze" in guide["face"]:
        model["face"]["gaze"] = gaze_tiles(source, guide["face"]["gaze"], point, assets, output)
    write_json(output / "rig.json", model)
    return model, source


# A transform maps source-canvas pixels into the rendered canvas.
IDENTITY = 1., 0., 0., 0., 1., 0.


def transform_point(transform, point):
    a, b, c, d, e, f = transform
    x, y = point
    return a * x + b * y + c, d * x + e * y + f


def compose(parent, angle, pivot):
    if angle == 0:
        return parent
    a, b, c, d, e, f = parent
    cosine, sine = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    x, y = pivot
    tx = x - cosine * x + sine * y
    ty = y - sine * x - cosine * y
    return (a * cosine + b * sine, -a * sine + b * cosine, a * tx + b * ty + c,
            d * cosine + e * sine, -d * sine + e * cosine, d * tx + e * ty + f)


def paste(canvas, image, origin, transform, strength=1):
    if strength == 0:
        return
    if strength != 1:
        image = image.copy()
        image.putalpha(image.getchannel("A").point([round(i * strength) for i in range(256)]))
    if transform == IDENTITY:
        canvas.alpha_composite(image, tuple(origin))
        return
    a, b, _, d, e, _ = transform
    tx, ty = transform_point(transform, origin)
    edges = [transform_point(transform, (origin[0] + x, origin[1] + y))
             for x in (0, image.width) for y in (0, image.height)]
    x0, y0 = map(math.floor, map(min, zip(*edges)))
    x1, y1 = map(math.ceil, map(max, zip(*edges)))
    dx, dy = x0 - tx, y0 - ty
    warped = image.transform((x1 - x0, y1 - y0), Image.Transform.AFFINE,
                             (a, d, a * dx + d * dy, b, e, b * dx + e * dy),
                             resample=Image.Resampling.BICUBIC)
    canvas.alpha_composite(warped, (x0, y0))


class Renderer:
    def __init__(self, root):
        self.root = root
        self.rig = read_json(root / "rig.json")
        self.parts = self.rig["parts"]
        known = validate_parts([dict(part, polygon=True) for part in self.parts], self.parts[0]["id"])
        validate_poses(self.rig["poses"], known)
        if self.rig["schema_version"] != 1 or self.rig["backend"] != "layered-png":
            raise ValueError("Expected a version 1 layered PNG model")
        records = [*self.parts, *self.rig["face"]["overlays"].values(),
                   *(part["underpaint"] for part in self.parts if "underpaint" in part)]
        records.extend(self.rig["face"].get("gaze", {}).get("eyes", []))
        self.tiles = {record["file"]: rgba(local_png(root, record["file"])) for record in records}

    def draw(self, canvas, record, transform, strength=1):
        paste(canvas, self.tiles[record["file"]], record["origin"], transform, strength)

    def render(self, pose):
        angles = pose.get("angles", {})
        known = {part["id"] for part in self.parts}
        if set(angles) - known or any(not math.isfinite(a) for a in angles.values()):
            raise ValueError("Pose contains unknown parts or invalid angles")
        transforms = {}
        canvas = Image.new("RGBA", tuple(self.rig["canvas"]))
        for part in self.parts:
            parent = transforms.get(part["parent"], IDENTITY)
            transforms[part["id"]] = compose(parent, angles.get(part["id"], 0), part["pivot"])
        face = self.rig["face"]
        ordered = sorted(self.parts, key=lambda item: item["z"])
        for part in ordered:
            name = part["id"]
            cap = part.get("underpaint")
            if cap and angles.get(name, 0):
                self.draw(canvas, cap, transforms[part["parent"]],
                          min(1, abs(angles[name]) / 4))
        gaze = pose.get("gaze", 0)
        if not -1 <= gaze <= 1:
            raise ValueError("gaze must lie between -1 and 1")
        if gaze and "gaze" not in face:
            raise ValueError("This rig has no gaze control")
        for part in ordered:
            name = part["id"]
            if gaze and name == face["part"]:
                original = self.tiles[part["file"]]
                face_rgb = original.convert("RGB")
                for eye in face["gaze"]["eyes"]:
                    shifted = gaze_image(self.tiles[eye["file"]], gaze * face["gaze"]["shift"])
                    origin = tuple(a - b for a, b in zip(eye["origin"], part["origin"], strict=True))
                    face_rgb.paste(shifted.convert("RGB"), origin, shifted.getchannel("A"))
                face_rgb.putalpha(original.getchannel("A"))
                paste(canvas, face_rgb, part["origin"], transforms[name])
            else:
                self.draw(canvas, part, transforms[name])
            if name == face["part"]:
                for state, overlay in face["overlays"].items():
                    strength = pose.get(state, 0)
                    if not 0 <= strength <= 1:
                        raise ValueError(f"{state} must lie between 0 and 1")
                    self.draw(canvas, overlay, transforms[name], strength)
        return canvas, transforms
