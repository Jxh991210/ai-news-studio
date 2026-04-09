import edge_tts
import asyncio
from loguru import logger
import os

class FreeTTS:
    def __init__(self, voice="zh-CN-XiaoxiaoNeural"):
        """
        免费微软TTS，无需API密钥，无需付费
        可选中文音色：
        - zh-CN-XiaoxiaoNeural: 温柔女声（默认）
        - zh-CN-YunyangNeural: 沉稳男声
        - zh-CN-liaoning-XiaobeiNeural: 东北女声
        - zh-CN-shaanxi-XiaoniNeural: 陕西女声
        - zh-HK-HiuGaaiNeural: 粤语女声
        """
        self.voice = voice
    
    async def _synthesize(self, text, output_path):
        communicate = edge_tts.Communicate(text, self.voice)
        with open(output_path, "wb") as f:
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
        return output_path
    
    def generate_audio(self, text, output_path="./output/audio.mp3"):
        """生成语音文件，同步调用"""
        try:
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            asyncio.run(self._synthesize(text, output_path))
            logger.info(f"语音生成成功，保存到：{output_path}")
            return output_path
        except Exception as e:
            logger.error(f"语音生成失败：{str(e)}")
            return None

if __name__ == "__main__":
    # 测试
    tts = FreeTTS()
    tts.generate_audio("大家好，欢迎来到AI热点内容生产线，这是免费的TTS测试")
