from openai import OpenAI
import yaml
from loguru import logger
import os

class Copywriter:
    def __init__(self, config_path="./config.yaml"):
        if not os.path.exists(config_path):
            config_path = "./config.example.yaml"
        with open(config_path, "r") as f:
            self.config = yaml.safe_load(f)
        
        # 初始化兼容OpenAI的客户端，直接调用豆包API，无需单独SDK
        self.client = OpenAI(
            api_key=self.config["llm"]["api_key"],
            base_url=self.config["llm"]["endpoint"]
        )
        self.model = self.config["llm"]["model"]
    
    def generate_script(self, hotspot_title, hotspot_content, length=60):
        """生成指定时长的口播文案"""
        prompt = f"""
        你是短视频口播文案专家，基于以下热点内容生成一段{length}秒左右的口播文案：
        热点标题：{hotspot_title}
        热点内容：{hotspot_content}
        
        要求：
        1. 开头3秒抓眼球，有冲击力
        2. 口语化，不要书面语，适合普通人朗读
        3. 逻辑清晰，重点突出
        4. 结尾引导点赞关注
        5. 总字数控制在{int(length * 3)}字左右
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7
            )
            script = response.choices[0].message.content.strip()
            # 清理markdown格式符号，避免TTS读出标记
            import re
            script = re.sub(r'[*#`>_~]', '', script) # 去掉markdown符号
            script = re.sub(r'\n+', ' ', script) # 换行换成空格
            script = re.sub(r'\s+', ' ', script) # 合并多余空格
            logger.info(f"成功生成文案：{hotspot_title}")
            return script
        except Exception as e:
            logger.error(f"生成文案失败：{str(e)}")
            return None
    
    def generate_title_tags(self, script):
        """生成短视频标题和标签"""
        prompt = f"""
        基于以下口播文案，生成3个适合短视频平台的爆款标题，以及10个相关标签：
        文案：{script}
        
        输出格式：
        标题：
        1. xxx
        2. xxx
        3. xxx
        
        标签：#xxx #xxx #xxx ...
        """
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.8
            )
            result = response.choices[0].message.content.strip()
            return result
        except Exception as e:
            logger.error(f"生成标题标签失败：{str(e)}")
            return None
