import asyncio
import edge_tts
import os
import json
from loguru import logger

class TTSGenerator:
    def __init__(self, output_dir="./output/audio"):
        self.output_dir = output_dir
        # 中文女生语音，自然流畅
        self.voice = "zh-CN-XiaoxiaoNeural"

    async def _generate_audio_with_timing(self, text, output_path):
        """生成音频，同时收集 WordBoundary 时间戳"""
        communicate = edge_tts.Communicate(text, self.voice)
        word_boundaries = []
        with open(output_path, "wb") as f:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                    word_boundaries.append({
                        "text": chunk["text"],
                        "offset": chunk["offset"] / 1e7,      # 100ns → 秒
                        "duration": chunk["duration"] / 1e7,  # 100ns → 秒
                    })
        return word_boundaries

    def _group_into_sentences(self, boundaries):
        """
        将 SentenceBoundary 列表转成字幕格式，end = 下一句的 start。
        返回: [{"text": str, "start": float, "end": float}, ...]
        """
        sentences = []
        for i, b in enumerate(boundaries):
            start = b["offset"]
            # end 取下一句的 start，最后一句用 start+duration
            if i + 1 < len(boundaries):
                end = boundaries[i + 1]["offset"]
            else:
                end = start + b["duration"]
            sentences.append({"text": b["text"].strip(), "start": start, "end": end})
        return sentences

    def generate(self, text, filename):
        """
        生成语音文件，返回 (audio_path, subtitles)。
        subtitles: [{"text", "start", "end"}, ...]，可直接用于视频字幕渲染。
        兼容旧接口：只取第一个返回值即可。
        """
        if filename.endswith('.mp3'):
            output_path = filename
        else:
            output_path = f"{filename}.mp3"
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            word_boundaries = asyncio.run(
                self._generate_audio_with_timing(text, output_path)
            )
            subtitles = self._group_into_sentences(word_boundaries)

            # 顺便保存一份 json，方便调试
            sub_path = output_path.replace(".mp3", "_subtitles.json")
            with open(sub_path, "w", encoding="utf-8") as f:
                json.dump(subtitles, f, ensure_ascii=False, indent=2)

            logger.info(f"语音生成成功：{output_path}，共 {len(subtitles)} 条字幕")
            return output_path, subtitles
        except Exception as e:
            logger.error(f"语音生成失败：{str(e)}")
            return None, []
