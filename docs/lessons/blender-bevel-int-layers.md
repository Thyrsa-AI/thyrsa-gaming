# Blender bmesh: bevel scrambles custom int vertex layers

## Problem

A headless Blender script tags vertices with a custom int layer (for example `part`: 0 = wall, 1 = trim, 2 = roof) and later uses the tags to set vertex colours. After a `bmesh.ops.bevel` step, trim colour appeared on random wall patches.

The bevel creates new vertices, and the int layer values on those new vertices are not reliable: they can be copied from the wrong neighbour or left at a default. Any step after the bevel that reads the layer gets wrong answers.

## What we ruled out

- **The tagging code.** A histogram of tag values before the bevel was correct.
- **Vertex colour export.** The colours in Blender itself were already wrong before export.
- **Index order.** Reading by index after `ensure_lookup_table()` did not help; the values themselves were wrong.

## Fix

Read the tags into plain Python arrays **before** the bevel, and make decisions from those arrays, not from the layer afterwards:

```python
import bmesh

lay = bm.verts.layers.int.get("part")
bm.verts.ensure_lookup_table()
part_of_vert = [v[lay] for v in bm.verts]            # read BEFORE bevel
trim_edges = [e for e in bm.edges if part_of_vert[e.verts[0].index] == 1 and part_of_vert[e.verts[1].index] == 1]

face_part = {f: max(part_of_vert[v.index] for v in f.verts) for f in bm.faces}   # per-face tag, from the array
res = bmesh.ops.bevel(bm, geom=trim_edges, offset=0.02, segments=2, affect='EDGES')

# new faces from the bevel are trim; faces that existed before keep the tag worked out from the array
new_faces = set(res["faces"])
bm.faces.ensure_lookup_table()
final_part = [1 if f in new_faces else face_part.get(f, 0) for f in bm.faces]   # index = face index after bevel
```

Then colour per face (or per loop) from `final_part`. Any face that falls back to 0 shows up in the histogram below. If the int layer must survive for a later step, rewrite it after the bevel from that data instead of trusting what the bevel left.

## How to prove it

- Print a histogram of tags before and after in the headless run (`blender -b -P script.py`). The counts should make sense for the geometry added.
- Render the same view of the asset before and after the bevel step with vertex colours shown. Trim colour must appear only on trim.
