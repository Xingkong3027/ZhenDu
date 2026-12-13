"""Build and validate a frame-accurate trim before any downstream split."""
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

from .language import UserError, t
from .media import probe
from .paths import media_binary
from .process import Cancelled


def packets(runner, path, video_index):
    command = [media_binary("ffprobe.exe"), "-v", "error", "-select_streams", str(video_index),
               "-show_packets", "-show_entries", "packet=pts_time,pos,size,flags",
               "-of", "compact=p=0:nk=0", str(path)]
    for line in runner.lines(command):
        values = dict(field.split("=", 1) for field in line.split("|") if "=" in field)
        try:
            yield float(values["pts_time"]), int(values["pos"]), int(values["size"]), "K" in values["flags"]
        except (KeyError, ValueError):
            continue


def is_idr(file, packet, nal_width):
    _, position, size, _ = packet
    if position < 0 or size < nal_width + 1:
        return False
    file.seek(position)
    while size >= nal_width + 1:
        length = int.from_bytes(file.read(nal_width), "big")
        first = file.read(1)
        if not first or not 0 < length <= size - nal_width:
            return False
        unit = first[0] & 31
        if 1 <= unit <= 5:
            return unit == 5
        file.seek(length - 1, 1)
        size -= nal_width + length
    return False


def prepare_trim(engine, source, config, info, stage, start, end, extension):
    if config.subtitles:
        raise UserError("精确截取暂不支持复制字幕，请关闭复制字幕。", "Precise trim does not support subtitle copying yet. Disable subtitle copy.")
    video = next(item for item in info.raw["streams"] if item["index"] == info.video_index)
    origin = info.start_time
    start += origin
    end = min(end, info.video_duration or info.duration) + origin
    selected, keys = [], []
    next_key = None
    with Path(source).open("rb") as file:
        nal_width = int(video.get("nal_length_size") or 0)
        for packet in packets(engine.runner, source, info.video_index):
            pts, _, _, key = packet
            if start - 0.000001 <= pts < end - 0.000001:
                selected.append(pts)
            if key and nal_width in (1, 2, 4) and is_idr(file, packet, nal_width):
                if start - 0.000001 <= pts < end - 0.000001:
                    keys.append(pts)
                elif pts >= end - 0.000001 and next_key is None:
                    next_key = pts
            if pts >= end + 2 and next_key is not None:
                # Stay past the final cut to account for packet reordering.
                break
    selected = sorted(set(selected))
    if not selected:
        raise UserError("这个范围内没有可输出的视频帧。", "The selected range contains no video frames.")
    first = selected[0]
    span = end - first
    scratch = stage / ".precise"
    scratch.mkdir()
    joined = scratch / "video.mp4"
    mode = "copy"
    codec = info.video_codec
    from .engine import encoder_for
    supported = codec == "h264" and video.get("pix_fmt") == "yuv420p" and video.get("field_order") in ("progressive", "unknown", None)
    supported = supported and video.get("color_transfer") not in ("smpte2084", "arib-std-b67")
    supported = supported and video.get("sample_aspect_ratio") in ("1:1", "0:1", "N/A", None)
    tb = Fraction(video.get("time_base", "1/90000"))
    rotation = any(item.get("rotation", 0) % 360 for item in video.get("side_data_list", []))
    supported = supported and not rotation and tb.numerator == 1 and bool(info.fps)
    frame_period = 1 / info.fps if info.fps else 0.0
    cfr = all(abs(b - a - frame_period) < 0.0001 for a, b in zip(selected, selected[1:]))
    boundaries = sorted(set(keys))

    def encode(output, at, count, encoder, force_mp4=False):
        args = engine.base() + ["-noautorotate", "-threads", "1", "-ss", f"{at-origin:.9f}", "-i", str(source),
                                "-map", f"0:{info.video_index}", "-an", "-sn", "-frames:v", str(count),
                                "-c:v", encoder, "-crf", "16", "-fps_mode", "passthrough"]
        if encoder in {"libx264", "libx265"}:
            args += ["-preset", "fast"]
        if encoder in {"libaom-av1", "libvpx-vp9"}:
            args += ["-b:v", "0", "-cpu-used", "5"]
        if force_mp4:
            args += ["-pix_fmt", "yuv420p", "-video_track_timescale", str(tb.denominator)]
        engine.run_ffmpeg(args + [str(output)], span, span=0.35, stage=t("精确截取", "Precise trim"))

    def copy(output, at, count):
        args = engine.base() + ["-ss", f"{at-origin:.9f}", "-i", str(source), "-map", f"0:{info.video_index}",
                                "-an", "-sn", "-frames:v", str(count), "-c:v", "copy",
                                "-video_track_timescale", str(tb.denominator)]
        engine.run_ffmpeg(args + [str(output)], span, span=0.35, stage=t("复制精确截取范围", "Copying precise range"))

    def verify(path, decode=False):
        stream = probe(path, engine.runner)
        pts = sorted(row[0] for row in packets(engine.runner, path, stream.video_index))
        tolerance = max(0.002, 2 * float(tb))
        if len(pts) != len(selected) or any(abs((p - pts[0]) - (s - first)) > tolerance for p, s in zip(pts, selected)):
            raise RuntimeError("Output frame count or timestamps do not match the selected range.")
        if decode:
            # Passthrough also catches duplicate timestamps from a failed splice.
            command = [media_binary("ffmpeg.exe"), "-v", "error", "-xerror", "-i", str(path), "-map", "0:v:0",
                       "-fps_mode", "passthrough", "-f", "null", "-"]
            for _ in engine.runner.lines(command):
                pass

    try:
        if not supported or not cfr or not boundaries or extension not in {".mp4", ".m4v", ".mov"}:
            raise RuntimeError("The stream is not a supported progressive H.264/4:2:0 MP4 stream with usable IDR frames.")
        if source.suffix.lower() not in {".mp4", ".m4v", ".mov"}:
            raise RuntimeError("Smart trim requires an MP4-family source.")
        at_head = boundaries[0]
        end_aligned = next_key is not None and abs(next_key - end) < 0.000001
        at_tail = end if end_aligned else boundaries[-1]
        source_end = origin + (info.video_duration or info.duration)
        if end >= source_end - 0.000001:
            at_tail = end
        parts = []
        head = sum(p < at_head - 0.000001 for p in selected)
        body = sum(at_head - 0.000001 <= p < at_tail - 0.000001 for p in selected)
        tail = len(selected) - head - body
        if body == 0:
            raise RuntimeError("There is no complete independently decodable GOP to copy.")
        if head:
            parts.append(scratch / "head.mp4")
            encode(parts[-1], first, head, "libx264", True)
        parts.append(scratch / "middle.mp4")
        copy(parts[-1], at_head, body)
        if tail:
            parts.append(scratch / "tail.mp4")
            encode(parts[-1], at_tail, tail, "libx264", True)
        if len(parts) > 1:
            mode = "smart"
            script = scratch / "concat.txt"
            script.write_text("ffconcat version 1.0\n" + "".join(f"file {p.name}\n" for p in parts), encoding="ascii")
            args = engine.base() + ["-f", "concat", "-safe", "1", "-i", str(script), "-c:v", "copy", "-tag:v", "avc3"]
            engine.run_ffmpeg(args + [str(joined)], span, span=0.35, stage=t("拼接边界与原码流", "Joining encoded boundaries and original stream"))
        else:
            joined = parts[0]
        verify(joined, decode=True)
    except Cancelled:
        raise
    except (RuntimeError, OSError, ValueError, UserError) as error:
        if not config.allow_trim_reencode:
            raise UserError("无法安全完成精确拼接。可允许整段重编码，或关闭精确截取。\n{detail}",
                            "Could not produce a safe precise splice. Allow full re-encoding or turn off precise trim.\n{detail}",
                            detail=str(error)) from error
        mode = "encode"
        codecs = {"h264": "h264", "hevc": "hevc", "vp9": "vp9", "av1": "av1"}
        if codec not in codecs:
            raise UserError("此源编码暂不支持精确截取重编码，请开启压缩并选择输出编码。",
                            "This source codec has no precise-trim fallback. Enable compression and select an output codec.") from error
        joined = scratch / "encoded.mkv"
        encode(joined, first, len(selected), encoder_for(replace(config, codec=codecs[codec], backend="cpu")))
        verify(joined, decode=True)
    return joined, first-origin, span, mode
