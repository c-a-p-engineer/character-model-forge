"""Orthographic clay preview of the exported GLBs (CPU painter renderer)."""
import argparse
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image, ImageDraw


def render(mesh, degrees, size=480):
    a = np.radians(degrees)
    eye = np.array([np.sin(a), -np.cos(a), 0.0])
    right = np.array([np.cos(a), np.sin(a), 0.0])
    v = mesh.vertices
    xy = np.stack((v @ right, 1.12-v[:, 2]), axis=1)* (size/2.65) + size/2
    depth = v @ eye
    f = mesh.faces
    normals = mesh.face_normals
    light = eye * 0.8 + np.array([-0.25, 0.0, 0.55])
    light /= np.linalg.norm(light)
    colors = np.clip((0.35+0.65*np.maximum(normals@light, 0))[:, None]*[218, 186, 155], 0, 255).astype(int)
    img = Image.new('RGB', (size, size), (32, 37, 44))
    draw = ImageDraw.Draw(img)
    for i in np.argsort(depth[f].mean(axis=1)):
        if normals[i] @ eye > 0:
            draw.polygon([tuple(p) for p in xy[f[i]]], fill=tuple(colors[i]))
    return img


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    sheet = Image.new('RGB', (3*480, 3*520), (32, 37, 44))
    draw = ImageDraw.Draw(sheet)
    for row, name in enumerate(('hard', 'coarse', 'smooth')):
        mesh = trimesh.load(args.output / (name+'.glb'), force='mesh', process=False)
        for col, angle in enumerate((0, 45, 90)):
            sheet.paste(render(mesh, angle), (col*480, row*520+35))
            draw.text((col*480+15, row*520+10), f'{name} / {angle} deg', fill='white')
    sheet.save(args.output / 'comparison.png')


if __name__ == '__main__':
    main()
