# Screen-space double contour check

When a shape morph replaces a static line, a double stroke can be invisible at the neutral and extreme poses, yet obvious in between. Render fixed-camera crops at multiple expression weights, including intermediate and near-closed weights, before and after changes. Use the same camera, pose, lighting, antialiasing settings and fixed region in both versions.

Create a boolean mask using a sample-appropriate dark-color and alpha test. `ink_band_overlap.overlapping_band_columns` returns the image columns where there are two dark runs, both of a minimum thickness and separated by an accepted gap. Smaller counts in paired images may indicate less overlap. Show the actual images too; normal whiskers, lashes, cast shadows or other intentional lines can also yield two runs. Count only in a region where a single line is expected; exclude accidental neighboring strokes. For steep contours, align the crop to the intended tangent or check other views too. This is not a mesh collision test or proof across all angles, lighting, or weights.

```sh
PYTHONPATH=scripts python -m unittest discover -s tests -p test_ink_band_overlap.py -v
```
