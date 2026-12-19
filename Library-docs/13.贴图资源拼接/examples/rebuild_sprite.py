"""Single prefab preview. Use --uuid when a bundle has multiple roots."""
import argparse
import json
from pathlib import Path

import UnityPy
from batch_rebuild_sprites import (
    choose_idle_clip, collect_layers, find_root, first_frame_pose,
    load_with_dependencies, local_matrix, render, world_matrix, world_z,
)

BUNDLE = Path("2ceeb890a69397041ba1fd559056c358_1")
OUTPUT = Path("guacodile_composite.png")
PADDING = 8


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, nargs="?", default=BUNDLE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--uuid", help="Exact prefab root name or UUID")
    parser.add_argument("--bundles", type=Path)
    parser.add_argument("--cab-index", type=Path, default=Path("cab_index.json"))
    parser.add_argument("--idle", action="store_true", help="Use idle instead of prefab defaults")
    args = parser.parse_args()
    if args.bundles:
        payload = json.loads(args.cab_index.read_text("utf-8-sig"))
        env, _ = load_with_dependencies(args.bundle, args.bundles, payload.get("cabs", payload))
    else:
        env = UnityPy.load(str(args.bundle))
    if args.uuid:
        root = find_root(env, args.uuid)
        if root is None:
            parser.error("prefab root not found")
    else:
        roots = [obj.read() for obj in env.objects if obj.type.name == "Transform"]
        roots = [t for t in roots if not t.m_Father]
        if len(roots) != 1:
            parser.error("specify --uuid for a bundle with multiple or missing roots")
        root = roots[0]
    overrides = ()
    if args.idle:
        clip = choose_idle_clip(env, root)
        if clip is None:
            parser.error("no idle clip")
        overrides = first_frame_pose(clip, root)
    layers = collect_layers(env, root, *overrides)
    if not layers:
        parser.error("no visible layers")
    width, height = render(layers, args.output, PADDING)
    print(f"saved {args.output} ({width}x{height})")


if __name__ == "__main__":
    main()
