"""Use the pinned image2live2d layered path on CPU and save its reusable IRR."""
import argparse
from pathlib import Path
import shutil
from time import perf_counter

from image2live2d.api import convert_stack
from image2live2d.core.decompose import from_layer_dir
from image2live2d.irr.schema import Rig

from rig import read_json, write_json


def viewer_assets(out, shape):
    from image2live2d.backends.nijilive.puppet import _BODY_ROT, _HEAD_ROT, head_group_ids

    model, stack = load_rig(out)
    meshes = {mesh.part_id:mesh for mesh in model.meshes}
    drawn = [(layer,meshes[layer.id]) for layer in stack.layers if layer.id in meshes]
    head = head_group_ids(drawn)
    def group(parts, rotations):
        points=[point for key in sorted(parts) for point in meshes[key].vertices]
        bounds = ((min(p[0] for p in points)+max(p[0] for p in points))*.5,min(p[1] for p in points)) if points else (.5,0.)
        return {"parts":sorted(parts),"pivot":bounds,
                "rot":{key:[channel.rsplit(".",1)[-1],angle] for key,(channel,angle) in rotations.items()}}
    write_json(out/"groups.json",{"canvas":shape,"head":group(head,_HEAD_ROT),"body":group(meshes,_BODY_ROT)})
    for file in ("viewer.html","viewer.mjs"):
        shutil.copyfile(Path(__file__).with_name(file),out/file)


def generate(assets, out):
    started = perf_counter()
    out.mkdir(parents=True, exist_ok=False)
    texture_root = out / "textures"
    shutil.copytree(assets / "rig_inputs", texture_root)
    stack = from_layer_dir(texture_root)
    result = convert_stack(stack, out, name="avatar", asset_root=texture_root)
    model = result.rig
    (out/"rig.json").write_text(model.model_dump_json(indent=2)+"\n", encoding="utf-8")
    viewer_assets(out, read_json(assets/"character.json")["source"]["resolution"])
    info = {"engine":"image2live2d 0.2.0",
            "source_revision":"714e7cc9191f1ef6c9a1732c80e8b566ec127d6b",
            "bound_parts":len(model.parts),"mesh_vertices":sum(len(m.vertices) for m in model.meshes),
            "triangles":sum(len(m.triangles) for m in model.meshes),"deformers":len(model.deformers),
            "physics_channels":len(model.physics),"qa_passed":result.passed,"qa_reasons":result.qa.reasons,
            "parameters":[p.id for p in model.parameters],"inp_bytes":result.inp_path.stat().st_size,
            "generation_seconds":round(perf_counter()-started,3)}
    write_json(out/"rig-report.json",info)


def load_rig(root):
    from image2live2d.core.types import Layer, LayerStack

    model = Rig.model_validate_json((root/"rig.json").read_bytes())
    textures = {t.id:t for t in model.textures}
    layers = []
    for part in model.parts:
        tex = textures[part.texture_id]
        path = Path(tex.path)
        if path.name != tex.path or path.suffix.lower() != ".png":
            raise ValueError("Expected local PNG textures")
        layers.append(Layer(part.id,part.semantic_role,root/"textures"/path,part.draw_order,tex.width,tex.height))
    return model, LayerStack(layers)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("assets",type=Path)
    cli.add_argument("out",type=Path)
    generate(**vars(cli.parse_args()))
