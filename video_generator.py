import os
import math
import random
from loguru import logger
from pexels_downloader import PexelsDownloader

try:
    # Pillow 10+ 移除了 ANTIALIAS，MoviePy 1.x 仍在使用它，在导入 moviepy 前打上兼容补丁
    import PIL.Image
    if not hasattr(PIL.Image, 'ANTIALIAS'):
        PIL.Image.ANTIALIAS = PIL.Image.LANCZOS

    from moviepy.editor import (
        VideoFileClip, AudioFileClip, TextClip,
        CompositeVideoClip, ColorClip, ImageClip,
        concatenate_videoclips
    )
    import numpy as np
    MOVIEPY_AVAILABLE = True
except ImportError as e:
    MOVIEPY_AVAILABLE = False
    logger.warning(f"moviepy未安装或导入失败：{e}，视频生成功能不可用")


# ── 常量 ──────────────────────────────────────────────
VIDEO_W, VIDEO_H = 1080, 1920
FONT = '/System/Library/Fonts/STHeiti Medium.ttc'

# 标题：黑字，纯白底，居上
TITLE_FONTSIZE   = 56
TITLE_COLOR      = 'black'
TITLE_STROKE_W   = 0
TITLE_Y_REL      = 0.08   # 距顶部 8%

# 字幕：黑字，纯白底，居下
SUB_FONTSIZE     = 46
SUB_COLOR        = 'black'
SUB_STROKE_W     = 0
SUB_Y_REL        = 0.80   # 距顶部 80%
SUB_MAX_WIDTH    = 960     # 字幕文字区域宽度


def _make_solid_white_bg(width, height):
    """生成纯白色矩形 numpy 数组 (RGB)"""
    arr = np.full((height, width, 3), 255, dtype=np.uint8)
    return arr


class VideoGenerator:
    def __init__(self, pexels_api_key=None,
                 bg_video_dir="./assets/backgrounds",
                 output_dir="./output/videos"):
        self.bg_video_dir = bg_video_dir
        self.output_dir = output_dir
        os.makedirs(bg_video_dir, exist_ok=True)

        self.pexels = PexelsDownloader(api_key=pexels_api_key, save_dir=bg_video_dir)
        self.local_bg_videos = [
            f for f in os.listdir(bg_video_dir) if f.endswith(('.mp4', '.mov'))
        ]
        if not self.local_bg_videos:
            logger.info("本地无背景视频，将自动从Pexels下载")

    # ── 背景视频拼接 ────────────────────────────────────
    def _build_background(self, audio_duration, keyword):
        """拼接背景视频，总时长 = audio_duration，每段用不同视频"""
        segment_min = 8
        num_seg = max(1, math.ceil(audio_duration / segment_min))
        remaining = audio_duration
        segments = []

        # 一次搜够所需数量，每段对应一条不同视频
        fetched_paths = self.pexels.get_background_videos(keyword, count=num_seg)
        if not fetched_paths:
            fetched_paths = [os.path.join(self.bg_video_dir, f) for f in self.local_bg_videos]

        for i in range(num_seg):
            # 不够就轮转，但优先保证不同
            bg_path = fetched_paths[i % len(fetched_paths)] if fetched_paths else None
            seg_dur = min(segment_min, remaining)

            if not bg_path and self.local_bg_videos:
                bg_path = os.path.join(self.bg_video_dir, random.choice(self.local_bg_videos))

            if not bg_path:
                color = random.choice([(20, 20, 60), (0, 30, 60), (10, 50, 30)])
                seg = ColorClip(size=(VIDEO_W, VIDEO_H), color=color, duration=seg_dur)
            else:
                raw = VideoFileClip(bg_path)
                seg = raw.subclip(0, min(seg_dur, raw.duration))
                seg = self._fit_portrait(seg)

            segments.append(seg)
            remaining -= seg_dur
            if remaining <= 0:
                break

        video = (concatenate_videoclips(segments, method="compose")
                 if len(segments) > 1 else segments[0])
        return video.set_duration(audio_duration)

    def _fit_portrait(self, clip):
        """将视频裁剪/缩放到 1080×1920"""
        # 先按高度缩放到 1920
        if clip.size[1] != VIDEO_H:
            clip = clip.resize(height=VIDEO_H)
        w = clip.size[0]
        if w > VIDEO_W:
            xc = w / 2
            clip = clip.crop(x1=xc - VIDEO_W / 2, x2=xc + VIDEO_W / 2, y1=0, y2=VIDEO_H)
        elif w < VIDEO_W:
            clip = clip.resize(width=VIDEO_W)
            h = clip.size[1]
            yc = h / 2
            clip = clip.crop(y1=yc - VIDEO_H / 2, y2=yc + VIDEO_H / 2, x1=0, x2=VIDEO_W)
        return clip

    # ── 标题 clip ──────────────────────────────────────
    def _make_title_clip(self, title, duration):
        """标题：黑字纯白底，固定在顶部。"""
        txt = TextClip(
            title,
            fontsize=TITLE_FONTSIZE,
            color=TITLE_COLOR,
            font=FONT,
            method='caption',
            size=(VIDEO_W - 80, None),
            align='center',
        ).set_duration(duration)

        pad = 20
        bg_w = VIDEO_W
        bg_h = txt.size[1] + pad * 2
        bg = ImageClip(_make_solid_white_bg(bg_w, bg_h), ismask=False).set_duration(duration)

        title_y = int(VIDEO_H * TITLE_Y_REL)
        bg = bg.set_position((0, title_y - pad))
        txt = txt.set_position(('center', title_y))
        return [bg, txt]

    # ── 逐句字幕 clips ─────────────────────────────────
    def _make_subtitle_clips(self, subtitles):
        """
        subtitles: [{"text", "start", "end"}, ...]
        每条字幕在对应时间段内显示，白字+黑描边+半透明底。
        """
        clips = []
        for sub in subtitles:
            text = sub["text"].strip()
            if not text:
                continue
            start = sub["start"]
            end = sub["end"]
            dur = max(end - start, 0.3)  # 至少显示 0.3s

            txt = TextClip(
                text,
                fontsize=SUB_FONTSIZE,
                color=SUB_COLOR,
                font=FONT,
                method='caption',
                size=(SUB_MAX_WIDTH, None),
                align='center',
            ).set_start(start).set_duration(dur)

            # 纯白底
            pad = 16
            bg_w = SUB_MAX_WIDTH + 40
            bg_h = txt.size[1] + pad * 2
            bg = (ImageClip(_make_solid_white_bg(bg_w, bg_h), ismask=False)
                  .set_start(start)
                  .set_duration(dur))

            sub_y = int(VIDEO_H * SUB_Y_REL)
            bg = bg.set_position(((VIDEO_W - bg_w) // 2, sub_y - pad))
            txt = txt.set_position(('center', sub_y))

            clips.extend([bg, txt])
        return clips

    # ── 主入口 ─────────────────────────────────────────
    def generate(self, audio_path, script, title, keyword, filename,
                 subtitles=None):
        """
        合成短视频。
        subtitles: TTSGenerator 返回的 [{"text","start","end"}] 列表。
                   若为 None，则退化为整段文字字幕（旧行为）。
        """
        if not MOVIEPY_AVAILABLE:
            logger.error("moviepy未安装，无法生成视频")
            return None

        output_path = os.path.join(self.output_dir, f"{filename}.mp4")
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        try:
            audio = AudioFileClip(audio_path)
            duration = audio.duration

            # 背景
            video = self._build_background(duration, keyword)

            # 标题
            title_clips = self._make_title_clip(title, duration)

            # 字幕
            if subtitles:
                sub_clips = self._make_subtitle_clips(subtitles)
            else:
                # 旧接口兜底：整段字幕
                sub_clips = self._make_subtitle_clips([
                    {"text": script, "start": 0, "end": duration}
                ])

            # 合成
            final = CompositeVideoClip(
                [video] + title_clips + sub_clips,
                size=(VIDEO_W, VIDEO_H)
            ).set_audio(audio)

            final.write_videofile(
                output_path,
                fps=30,
                codec='libx264',
                audio_codec='aac',
                bitrate='5000k',
                threads=4,
                logger=None,
            )
            logger.info(f"视频合成成功：{output_path}")
            return output_path

        except Exception as e:
            logger.error(f"视频合成失败：{str(e)}")
            return None
