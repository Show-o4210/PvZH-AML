"""Render supported 2D AnimationClips to keyed MP4 and optional transparent MOV.

This extractor targets PVZH's generic (non-humanoid) 2D clips.  It decodes
StreamedClip polynomial coefficients and ConstantClip values, applies them to
the prefab hierarchy, renders a fixed canvas, and encodes keyed MP4 and optional PNG/RGBA MOV.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import warnings
from pathlib import Path

import numpy as np
import UnityPy
from PIL import Image

from batch_rebuild_sprites import (
    collect_layers, evaluate_pose, scalar_values, evaluate_polynomial_curve,
    parse_streamed_clip, StreamKey, layer_corners, render_fixed, object_key,
    find_root,
    get_transform,
    hierarchy_by_hash,
    is_descendant,
    load_with_dependencies,
    safe_name,
)


MAX_OUTPUT_PPU = 100.0
MAX_OUTPUT_DIMENSION = 2048


def animator_root_and_clips(env):
    """Follow the sample prefab Animator and its override controller."""
    for obj in env.objects:
        if obj.type.name != "Animator":
            continue
        animator = obj.read()
        root = get_transform(animator.m_GameObject.read())
        if root is not None:
            return root, clips_for_root(env, root)
    raise RuntimeError("Bundle contains no Animator")


def clips_for_root(env, root):
    """Resolve clips only through an Animator belonging to this prefab."""
    root_assets_file = root.object_reader.assets_file
    for obj in env.objects:
        if obj.type.name != "Animator":
            continue
        if obj.assets_file is not root_assets_file:
            continue
        animator = obj.read()
        transform = get_transform(animator.m_GameObject.read())
        if transform is None or not is_descendant(transform, root):
            continue
        controller = animator.m_Controller.read() if animator.m_Controller else None
        clips = []
        if controller and hasattr(controller, "m_Clips"):
            for pair in controller.m_Clips:
                pointer = pair.m_OverrideClip or pair.m_OriginalClip
                if pointer:
                    try:
                        clip = pointer.read()
                    except FileNotFoundError as exc:
                        warnings.warn(f"unresolved clip dependency: {exc}", RuntimeWarning)
                        continue
                    if all(object_key(clip) != object_key(x) for x in clips):
                        clips.append(clip)
        if clips:
            return sorted(clips, key=lambda x: x.m_Name.lower())
    # Primary bundles normally contain only this prefab's clips. This fallback
    # is useful for simple effects without an override controller.
    return sorted(
        [obj.read() for obj in env.objects if obj.type.name == "AnimationClip" and obj.assets_file is root_assets_file],
        key=lambda x: x.m_Name.lower(),
    )


def load_targeted_dependencies(bundle: Path, bundle_dir: Path, cab_index: dict, uuid: str):
    """Load only CABs referenced by this indexed prefab and its local clips."""
    initial = UnityPy.load(str(bundle))
    root = find_root(initial, uuid)
    if root is None:
        raise RuntimeError(f"Prefab root not found: {uuid}")
    required_file_ids = set()
    source = root.object_reader.assets_file
    for obj in initial.objects:
        if obj.assets_file is not source:
            continue
        if obj.type.name == "SpriteRenderer":
            renderer = obj.read()
            transform = get_transform(renderer.m_GameObject.read())
            if transform is not None and is_descendant(transform, root) and renderer.m_Sprite:
                if renderer.m_Sprite.file_id > 0:
                    required_file_ids.add(int(renderer.m_Sprite.file_id))
        elif obj.type.name == "Animator":
            animator = obj.read()
            transform = get_transform(animator.m_GameObject.read())
            if transform is not None and is_descendant(transform, root) and animator.m_Controller:
                if animator.m_Controller.file_id > 0:
                    required_file_ids.add(int(animator.m_Controller.file_id))
        elif obj.type.name == "AnimationClip":
            clip = obj.read()
            for pointer in clip.m_ClipBindingConstant.pptrCurveMapping:
                if pointer.file_id > 0:
                    required_file_ids.add(int(pointer.file_id))

    dependency_paths = []
    seen = set()
    # A file ID indexes this particular serialized file's externals.
    externals = source.externals
    for file_id in sorted(required_file_ids):
        if not 1 <= file_id <= len(externals):
            raise ValueError(f"external file ID out of range: {file_id}")
        cab_name = Path(externals[file_id - 1].path).name.lower()
        dependency_name = cab_index.get(cab_name)
        if not dependency_name or dependency_name in seen:
            continue
        candidate = bundle_dir / dependency_name
        if candidate.is_file():
            dependency_paths.append(str(candidate))
            seen.add(dependency_name)
    if not dependency_paths:
        return initial, [], sorted(required_file_ids)
    return UnityPy.load(str(bundle), *dependency_paths), dependency_paths, sorted(required_file_ids)


def encode_mov(frame_dir: Path, fps: float, output: Path) -> None:
    """Encode lossless RGBA with the PNG video codec inside MOV."""
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", f"{fps:g}", "-i", str(frame_dir / "%04d.png"),
        "-c:v", "png", "-pred", "mixed", "-pix_fmt", "rgba", str(output),
    ]
    subprocess.run(command, check=True)


def choose_key_color(samples) -> tuple[int, int, int]:
    """Choose a saturated background farthest from this character's pixels."""
    candidates = np.array([
        (255, 0, 255), (0, 255, 0), (0, 255, 255),
        (0, 0, 255), (255, 0, 0), (255, 255, 0),
    ], dtype=np.float32)
    pixels = []
    seen = set()
    for layers in samples:
        for layer in layers:
            key = (layer["name"], layer["image"].size)
            if key in seen:
                continue
            seen.add(key)
            image = layer["image"].copy()
            image.thumbnail((128, 128), Image.Resampling.BILINEAR)
            rgba = np.asarray(image, dtype=np.uint8)
            pixels.append(rgba[:, :, :3][rgba[:, :, 3] >= 32])
    if not pixels:
        return 255, 0, 255
    colors = np.concatenate(pixels).astype(np.float32)
    # A low percentile is robust to isolated antialias pixels while still
    # avoiding colors used by a meaningful part of the artwork.
    distances = np.sqrt(((colors[:, None, :] - candidates[None, :, :]) ** 2).sum(axis=2))
    scores = np.percentile(distances, 2.0, axis=0)
    return tuple(int(x) for x in candidates[int(np.argmax(scores))])


def encode_mp4(frame_dir: Path, fps: float, size, key_color, output: Path) -> None:
    width, height = size
    color = "0x" + "".join(f"{channel:02X}" for channel in key_color)
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-framerate", f"{fps:g}", "-i", str(frame_dir / "%04d.png"),
        "-f", "lavfi", "-i", f"color=c={color}:s={width}x{height}:r={fps:g}",
        "-filter_complex", "[1:v][0:v]overlay=shortest=1:format=auto,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-movflags", "+faststart",
        str(output),
    ]
    subprocess.run(command, check=True)


def open_raw_mp4_encoder(fps: float, size, key_color, output: Path):
    """Accept raw RGBA frames on stdin and encode the keyed MP4 directly."""
    width, height = size
    color = "0x" + "".join(f"{channel:02X}" for channel in key_color)
    command = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{width}x{height}",
        "-r", f"{fps:g}", "-i", "pipe:0",
        "-f", "lavfi", "-i", f"color=c={color}:s={width}x{height}:r={fps:g}",
        "-filter_complex", "[1:v][0:v]overlay=shortest=1:format=auto,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "12", "-movflags", "+faststart",
        str(output),
    ]
    return subprocess.Popen(command, stdin=subprocess.PIPE)


def render_clip(
    env, root, clip, output_root: Path, keep_frames: bool,
    card_key_color=None, output_name=None, include_mov: bool = False,
) -> dict:
    name = safe_name(output_name or clip.m_Name)
    clip_dir = output_root / name
    frame_dir = clip_dir / "frames"
    clip_dir.mkdir(parents=True, exist_ok=False)
    if include_mov or keep_frames:
        frame_dir.mkdir(parents=True, exist_ok=True)
    fps = float(clip.m_SampleRate or 30.0)
    duration = max(float(clip.m_MuscleClip.m_StopTime), 0.0)
    frame_count = max(1, int(round(duration * fps)) + 1)
    samples = []
    cache = {}
    all_corners = []
    ppu = 1.0
    unmatched = set()
    empty_frames = []

    for frame in range(frame_count):
        time = min(frame / fps, duration)
        pose, sprites, visibility, missing = evaluate_pose(clip, root, time)
        layers = collect_layers(env, root, pose, sprites, visibility, cache=cache)
        if not layers:
            # Death/exit clips may intentionally end with every node inactive.
            empty_frames.append(frame)
        samples.append(layers)
        all_corners.extend(layer_corners(layers))
        if layers:
            ppu = max(ppu, *(float(layer["ppu"]) for layer in layers))
        unmatched.update(missing)

    if not all_corners:
        raise RuntimeError(f"{clip.m_Name} has no visible frame")
    corners = np.asarray(all_corners)
    min_x, min_y = corners.min(axis=0)
    max_x, max_y = corners.max(axis=0)
    bounds = (float(min_x), float(min_y), float(max_x), float(max_y))
    # External A packages often contain 400-PPU source art. Using the maximum
    # source PPU for the entire canvas inflates videos to 4x width/height and
    # 16x pixel work. Sprite PPU has already established correct world size;
    # cap only the final raster density at Unity's conventional 100 PPU.
    ppu = min(ppu, MAX_OUTPUT_PPU)
    world_width = max_x - min_x
    world_height = max_y - min_y
    usable_dimension = MAX_OUTPUT_DIMENSION - 24
    if world_width > 0 and world_height > 0:
        ppu = min(ppu, usable_dimension / max(world_width, world_height))
    size = None
    key_color = card_key_color or choose_key_color(samples)
    mp4 = clip_dir / f"{name}.mp4"
    encoder = None
    for frame, layers in enumerate(samples):
        image = render_fixed(layers, bounds, ppu, padding=12)
        size = image.size
        if encoder is None and not include_mov:
            encoder = open_raw_mp4_encoder(fps, size, key_color, mp4)
        if encoder is not None:
            encoder.stdin.write(image.tobytes())
        if include_mov or keep_frames:
            image.save(frame_dir / f"{frame:04d}.png")

    mov = None
    if encoder is not None:
        encoder.stdin.close()
        return_code = encoder.wait()
        if return_code:
            raise subprocess.CalledProcessError(return_code, encoder.args)
    if include_mov:
        mov = clip_dir / f"{name}.mov"
        encode_mov(frame_dir, fps, mov)
        encode_mp4(frame_dir, fps, size, key_color, mp4)
    info = {
        "clip": clip.m_Name,
        "output_name": name,
        "fps": fps,
        "duration": duration,
        "frames": frame_count,
        "size": list(size),
        "output_ppu": ppu,
        "max_output_dimension": MAX_OUTPUT_DIMENSION,
        "mp4": str(mp4),
        "key_color_rgb": list(key_color),
        "key_color_hex": "#" + "".join(f"{channel:02X}" for channel in key_color),
        "empty_frames": empty_frames,
        "unmatched_path_hashes": sorted(unmatched),
    }
    if mov is not None:
        info["mov"] = str(mov)
    (clip_dir / "clip.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    if (include_mov or keep_frames) and not keep_frames:
        shutil.rmtree(frame_dir)
    return info


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", nargs="?", type=Path, default=Path("2ceeb890a69397041ba1fd559056c358_1"))
    parser.add_argument("--output", type=Path, default=Path("动画输出") / "Guacodile")
    parser.add_argument("--clip", help="Only render clips containing this text")
    parser.add_argument("--uuid", help="Select the indexed prefab root by UUID")
    parser.add_argument("--name-cn", help="Chinese card name used for shared output filenames")
    parser.add_argument("--bundles", type=Path, help="Bundle directory used to resolve CAB dependencies")
    parser.add_argument("--cab-index", type=Path, default=Path("cab_index.json"))
    parser.add_argument("--keep-frames", action="store_true", help="Keep intermediate PNG sequences")
    parser.add_argument("--include-mov", action="store_true", help="Also create a lossless transparent MOV")
    args = parser.parse_args()

    dependencies = []
    if args.bundles:
        cab_payload = json.loads(args.cab_index.read_text(encoding="utf-8"))
        cab_index = cab_payload.get("cabs", cab_payload)
        if args.uuid:
            env, dependencies, required_file_ids = load_targeted_dependencies(
                args.bundle, args.bundles, cab_index, args.uuid
            )
        else:
            env, dependencies = load_with_dependencies(args.bundle, args.bundles, cab_index)
            required_file_ids = []
    else:
        env = UnityPy.load(str(args.bundle))
    if args.uuid:
        root = find_root(env, args.uuid)
        if root is None:
            raise RuntimeError(f"Prefab root not found: {args.uuid}")
        clips = clips_for_root(env, root)
    else:
        root, clips = animator_root_and_clips(env)
    if args.clip:
        clips = [clip for clip in clips if args.clip.lower() in clip.m_Name.lower()]
    if not clips:
        parser.error("no matching clips")
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("choose a fresh output directory")
    args.output.mkdir(parents=True, exist_ok=True)
    # Pick one chroma-key color for the whole card, sampling the beginning and
    # midpoint of every selected action.
    key_samples = []
    cache = {}
    for clip in clips:
        duration = max(float(clip.m_MuscleClip.m_StopTime), 0.0)
        for time in {0.0, duration * 0.5}:
            pose, sprites, visibility, _missing = evaluate_pose(clip, root, time)
            layers = collect_layers(env, root, pose, sprites, visibility, cache=cache)
            if layers:
                key_samples.append(layers)
    card_key_color = choose_key_color(key_samples)
    def action_name_cn(clip_name: str) -> str:
        lower = clip_name.lower().replace(" ", "_")
        rules = [
            (("special_down", "power_down"), "向下特殊技能"),
            (("special_up", "power_up"), "向上特殊技能"),
            (("attack_down",), "向下攻击"),
            (("attack_up",), "向上攻击"),
            (("power_activated",), "能力激活"),
            (("special", "ability", "power"), "特殊技能"),
            (("damage", "hurt"), "受伤"),
            (("inhand", "in_hand"), "手牌"),
            (("enter", "spawn"), "登场"),
            (("ko_idle",), "击倒待机"),
            (("idle",), "待机"),
            (("attack",), "攻击"),
            (("die", "death", "lose"), "死亡"),
            (("win",), "胜利"),
            (("celebrate",), "庆祝"),
            (("block",), "格挡"),
            (("take",), "获得增益"),
            (("think",), "思考"),
            (("tense",), "警戒"),
            (("nod",), "点头"),
        ]
        for needles, label in rules:
            if any(needle in lower for needle in needles):
                suffix = ""
                match = re.search(r"(?:_|\s)(\d+)$", clip_name)
                if match:
                    suffix = match.group(1)
                return label + suffix
        return "动作_" + safe_name(clip_name)

    output_names = []
    used_names = set()
    for clip in clips:
        base = action_name_cn(clip.m_Name)
        if args.name_cn:
            base = f"{safe_name(args.name_cn)}_{base}"
        candidate = base
        serial = 2
        while candidate in used_names:
            candidate = f"{base}_{serial}"
            serial += 1
        used_names.add(candidate)
        output_names.append(candidate)
    results = []
    for clip, output_name in zip(clips, output_names):
        print(f"rendering {clip.m_Name} ...", flush=True)
        results.append(render_clip(
            env, root, clip, args.output, args.keep_frames, card_key_color, output_name
            , args.include_mov
        ))
    report = {
        "bundle": str(args.bundle),
        "root": root.m_GameObject.read().m_Name,
        "dependency_bundles": [Path(path).name for path in dependencies],
        "required_external_file_ids": required_file_ids if args.bundles else [],
        "key_color_rgb": list(card_key_color),
        "key_color_hex": "#" + "".join(f"{channel:02X}" for channel in card_key_color),
        "clips": results,
    }
    (args.output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"done: {len(results)} clips -> {args.output}")


if __name__ == "__main__":
    main()
