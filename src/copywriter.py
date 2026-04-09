#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import json
from doubao import DoubaoClient
from openai import OpenAI
from loguru import logger

class Copywriter:
    def __init__(self, config):
        self.config = config
        self.copy_config = config['copywriter']
        self.llm_config = config['llm']
        self.default_model = self.llm_config.get('default_model', 'doubao')
        
        if self.default_model == 'doubao':
            self.client = DoubaoClient(api_key=self.llm_config['doubao_api_key'])
        else:
            self.client = OpenAI(api_key=self.llm_config['openai_api_key'])
    
    def generate_script(self, hotspot):
        """生成口播文案"""
        prompt = f"""
        你是一个{self.copy_config['persona']}，现在根据以下热点内容，生成一段{self.copy_config['duration']}秒的口播文案。
        
        热点标题：{hotspot['title']}
        热点内容：{hotspot['content']}
        热点关键词：{hotspot['keyword']}
        
        要求：
        1. 风格：{self.copy_config['style']}
        2. 开场白固定：{self.copy_config['opening']}
        3. 结束语固定：{self.copy_config['closing']}
        4. 语速按每秒3-4个字计算，总字数控制在{self.copy_config['duration'] * 3}到{self.copy_config['duration'] * 4}字之间
        5. 口语化，不要书面语，适合口播
        6. 要有自己的观点，不要只是复述新闻
        7. 自动断句，每句不要太长，方便加字幕
        
        输出JSON格式：
        {{
            "title": "吸引人的短视频标题，不超过20字",
            "script": "完整的口播文案",
            "subtitle": ["逐句字幕列表", "每句对应一行字幕"],
            "description": "视频简介，不超过100字",
            "tags": ["标签1", "标签2", "标签3", "标签4", "标签5"],
            "keyword": "{hotspot['keyword']}"
        }}
        """
        
        try:
            if self.default_model == 'doubao':
                resp = self.client.chat.completions.create(
                    model="ep-20240801182215-85bzv",
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"},
                    temperature=0.7
                )
            else:
                resp = self.client.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": prompt}],
                    response_format={"type": "json_object"},
                    temperature=0.7
                )
            
            result = json.loads(resp.choices[0].message.content)
            return result
        except Exception as e:
            logger.error(f"生成文案失败: {e}")
            raise
