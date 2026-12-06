# User-authored cobble and masonry materials

The user supplied `cobble1.png`: opaque 128x128, SHA-256
`0378756d73dc1db1351cf08f474e58d4ac17cbf612ffb3185c7c8056d28cb215`.
The existing importer was tested on the actual PNG in a temporary registry:
all 16,384 RGB pixels survived the 128x128 color TGA exactly, and the receipt
validated. The user later supplied an updated opaque 128x128
`masonry_dark_v1.png`, SHA-256
`f2544cd6e5215dc39fbf4045e9cd0dad2fd9782bcf35a6db6ce933fb3e0bbc7c`, and
reported updating that texture. Their editor screenshot shows both material
names in the browser; it does not verify runtime files or visual acceptance.

No user art or generated textures are committed. These are user-authored images,
not generated or third-party substitutes. Keep originals and editable graphs.
A `.ptex` graph is not required to use an exported PNG. To discuss graph-specific
baked bevel/crevice changes, inspect the actual graph first: if `.ptex` cannot be
uploaded, use complete graph screenshots and node close-ups, or a readable
text copy if supported. Don't overwrite or rename the original graph.

## Import for TrenchBroom

The existing importer already exists on main; no separate test map or engine
change is required. Only if `cobble1` has not already been registered, run:

```bat
cd /d "C:\game projects\heathen"
python "C:\game projects\heathen\tools\import_texture.py" "C:\game projects\heathen-art\textures\cobble\cobble1.png" --name cobble1 --size 128 --source-note "Original user-authored cobble1; editable source retained locally"
```

Expected: `IMPORTED: imported/cobble1 128x128`. If an export exists, stop;
do not add `--replace` unless deliberately updating a verified prior import.
The original PNG stays unchanged. The exporter creates a grayscale WAL for the
editor, color TGA for the game and a receipt in
`C:\game projects\heathen\mygame\textures\imported`. Keep `mygame` enabled
and use **File > Reload Material Collections** (F5), then choose `imported/cobble1` on a separate
face of `tpp_sandbox`. Grayscale editor preview is normal. Save the map.

The reported masonry update used the existing importer with `--replace` for
`masonry_dark_v1`; that option permits replacement only of a complete registered
prior export whose WAL/TGA still match its receipt. It does not change the
original PNG. Do not reimport it again just because this guide mentions it.

The source export does not automatically update a separate runtime or map BSP.
Use the [sandbox preflight and encounter guide](sandbox-surface-and-encounter.md)
before deploying: check the runtime, material files and lighting instead of
replacing accepted sky, dirt, local configs or saves. A newly assigned face or
changed material dimensions requires a successful map compilation. The separate
UV-based anti-repetition preview is default-off and requires the updated engine;
it can soften masonry joints and needs an in-game comparison.
