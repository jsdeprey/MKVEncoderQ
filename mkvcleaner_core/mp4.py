"""Opt-in MP4 descriptive metadata removal using verified stream copy."""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from video_optimizer.tools import resolve_program
from .config import CleanerConfig
from .models import MediaFile
from .process import run_tool
from .verifier import replace_original

FORMAT_TECHNICAL = {'major_brand', 'minor_version', 'compatible_brands'}
STREAM_TECHNICAL = {'language', 'handler_name', 'vendor_id'}
# Written by the muxer/codec rather than descriptive Windows properties.
GENERATED = {'encoder'}


def programs() -> tuple[str, str]:
    ffmpeg, ffprobe = resolve_program('ffmpeg'), resolve_program('ffprobe')
    if not ffmpeg or not ffprobe:
        raise RuntimeError('MP4 cleanup requires ffmpeg and ffprobe beside the app or on PATH')
    return ffmpeg, ffprobe


def probe(path: Path, ffprobe: str) -> dict:
    result = run_tool([ffprobe, '-v', 'error', '-count_packets', '-show_format',
                       '-show_streams', '-show_chapters', '-of', 'json', str(path)])
    if result.returncode or result.stderr.strip():
        raise RuntimeError(result.stderr.strip() or 'MP4 inspection failed')
    return json.loads(result.stdout)


def descriptive_tags(data: dict) -> list[str]:
    found = []
    scopes = [('file', data.get('format', {}), FORMAT_TECHNICAL | GENERATED)]
    scopes += [(f'track {i + 1}', stream, STREAM_TECHNICAL | GENERATED)
               for i, stream in enumerate(data.get('streams', []))]
    scopes += [('chapter', chapter, set()) for chapter in data.get('chapters', [])]
    for scope, obj, allowed in scopes:
        found += [f'{scope}: {key}' for key, value in obj.get('tags', {}).items()
                  if key.lower() not in allowed and str(value).strip()]
    return found


def inspect_mp4(media: MediaFile, config: CleanerConfig) -> MediaFile:
    if not config.include_mp4:
        raise RuntimeError('Enable Include MP4 files in Cleaner before cleaning MP4s')
    _, ffprobe = programs()
    before = media.path.stat()
    media.metadata = probe(media.path, ffprobe)
    after = media.path.stat()
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
        raise RuntimeError('MP4 changed during inspection; retry after copying finishes')
    media.metadata['_source_signature'] = (after.st_size, after.st_mtime_ns)
    media.original_size = after.st_size
    media.clean_reasons = descriptive_tags(media.metadata)
    media.status = 'Ready' if media.clean_reasons else 'Skipped'
    return media


def build_command(media: MediaFile, ffmpeg: str) -> list[str]:
    command = [ffmpeg, '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
               '-i', str(media.path), '-map', '0', '-c', 'copy',
               '-map_metadata', '-1', '-map_metadata:s', '-1',
               '-map_metadata:c', '-1', '-map_chapters', '0', '-metadata', 'encoder=']
    # Language, selection flags and display/HDR side data are playback metadata.
    # Copy the flags explicitly: FFmpeg otherwise assigns a default track.
    for i, stream in enumerate(media.metadata.get('streams', [])):
        for key, value in stream.get('tags', {}).items():
            if key.lower() in STREAM_TECHNICAL:
                command += [f'-metadata:s:{i}', f'{key}={value}']
        flags = '+'.join(k for k, v in stream.get('disposition', {}).items() if v)
        command += [f'-disposition:{i}', flags or '0']
    command += ['-f', 'mp4', str(media.temp_path)]
    return command


def verify(original: dict, cleaned: dict) -> None:
    before, after = original.get('streams', []), cleaned.get('streams', [])
    if len(before) != len(after) or not before:
        raise RuntimeError('MP4 verification failed: stream count changed or no streams')
    keys = ('codec_type', 'codec_name', 'profile', 'width', 'height', 'pix_fmt',
            'sample_rate', 'channels', 'channel_layout', 'nb_read_packets',
            'color_range', 'color_space', 'color_transfer', 'color_primaries',
            'sample_aspect_ratio', 'side_data_list', 'disposition')
    for a, b in zip(before, after):
        for key in keys:
            if a.get(key) != b.get(key):
                raise RuntimeError(f'MP4 verification failed: {key} changed')
        if a.get('tags', {}).get('language', 'und') != b.get('tags', {}).get('language', 'und'):
            raise RuntimeError('MP4 verification failed: track language changed')
        for key in ('duration', 'start_time'):
            if key in a and key in b and abs(float(a[key]) - float(b[key])) > 0.1:
                raise RuntimeError(f'MP4 verification failed: track {key} changed')
    a, b = original.get('chapters', []), cleaned.get('chapters', [])
    if len(a) != len(b):
        raise RuntimeError('MP4 verification failed: chapter count changed')
    for left, right in zip(a, b):
        if any(abs(float(left[k]) - float(right[k])) > 0.01 for k in ('start_time', 'end_time')):
            raise RuntimeError('MP4 verification failed: chapter timing changed')
    if descriptive_tags(cleaned):
        raise RuntimeError('MP4 verification failed: descriptive tags remain')


def clean_mp4(media: MediaFile, config: CleanerConfig, phase_callback=None) -> None:
    ffmpeg, ffprobe = programs()
    stat = media.path.stat()
    if media.metadata.get('_source_signature') != (stat.st_size, stat.st_mtime_ns):
        raise RuntimeError('MP4 changed since inspection; inspect it again before cleaning')
    media.temp_path = media.path.with_name(f'.mkvclean-temp.{uuid.uuid4().hex}.mp4')
    if phase_callback:
        phase_callback('Copying MP4 streams — no re-encoding')
    result = run_tool(build_command(media, ffmpeg))
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'MP4 stream copy failed')
    if phase_callback:
        phase_callback('Verifying MP4')
    # Always verify MP4 even if the existing optional MKV check is disabled.
    verify(media.metadata, probe(media.temp_path, ffprobe))
    current = media.path.stat()
    if (stat.st_size, stat.st_mtime_ns) != (current.st_size, current.st_mtime_ns):
        raise RuntimeError('Original MP4 changed during cleanup; replacement cancelled')
    media.verified = True
    if phase_callback:
        phase_callback('Replacing original')
    replace_original(media, config)
    media.cleaning_method = 'ffmpeg'
