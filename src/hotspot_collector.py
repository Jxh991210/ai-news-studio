#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import requests
import json
from loguru import logger
from urllib.parse import urlencode

class HotspotCollector:
    def __init__(self, config):
        self.config = config
        self.searxng_config = config['searxng']
        self.hotspot_config = config['hotspot']
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
        }
    
    def search_searxng(self, keyword):
        """调用本地SearXNG搜索"""
        params = {
            'q': keyword,
            'format': 'json',
            'time_range': self.searxng_config['time_range'],
            'engines': ','.join(self.searxng_config['engines']),
            'language': 'zh-CN'
        }
        url = f"{self.searxng_config['base_url']}/search?{urlencode(params)}"
        
        try:
            resp = requests.get(url, timeout=self.searxng_config['timeout'])
            data = resp.json()
            results = []
            for item in data['results']:
                results.append({
                    'title': item['title'],
                    'content': item.get('content', ''),
                    'url': item['url'],
                    'source': item.get('engine', 'searxng'),
                    'hot_value': item.get('score', 0),
                    'keyword': keyword
                })
            return results
        except Exception as e:
            logger.error(f"SearXNG搜索失败 [{keyword}]: {e}")
            return []
    
    def get_toutiao_hot(self):
        """获取今日头条热榜（官方公开API，和你SearXNG里的接口一致）"""
        try:
            url = 'https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc'
            resp = requests.get(url, headers=self.headers, timeout=10)
            data = resp.json()
            results = []
            for item in data['data']:
                results.append({
                    'title': item['Title'],
                    'content': item.get('Description', ''),
                    'url': item['Url'],
                    'source': 'toutiao_hot',
                    'hot_value': item['HotValue'],
                    'keyword': item['Title']
                })
            return results
        except Exception as e:
            logger.error(f"获取头条热榜失败: {e}")
            return []
    
    def filter_hotspot(self, hotspot):
        """过滤无效热点"""
        # 过滤低于热度阈值的
        if hotspot['hot_value'] < self.hotspot_config['min_hot_value']:
            return False
        
        # 过滤包含排除关键词的
        for kw in self.hotspot_config['exclude_keywords']:
            if kw in hotspot['title'] or kw in hotspot['content']:
                return False
        
        # 过滤不包含订阅关键词的
        has_kw = False
        for kw in self.hotspot_config['subscribe_keywords']:
            if kw in hotspot['title'] or kw in hotspot['content']:
                has_kw = True
                break
        if not has_kw:
            return False
        
        return True
    
    def deduplicate(self, hotspots):
        """热点去重"""
        seen = set()
        unique = []
        for h in hotspots:
            if h['title'] not in seen:
                seen.add(h['title'])
                unique.append(h)
        return unique
    
    def get_hotspots(self, limit=20):
        """获取所有有效热点"""
        all_hotspots = []
        
        # 1. 从SearXNG搜索订阅关键词
        for kw in self.hotspot_config['subscribe_keywords']:
            results = self.search_searxng(kw)
            all_hotspots.extend(results)
        
        # 2. 获取头条热榜
        toutiao_hot = self.get_toutiao_hot()
        all_hotspots.extend(toutiao_hot)
        
        # 3. 过滤
        filtered = [h for h in all_hotspots if self.filter_hotspot(h)]
        
        # 4. 去重
        unique = self.deduplicate(filtered)
        
        # 5. 按热度排序
        sorted_hotspots = sorted(unique, key=lambda x: x['hot_value'], reverse=True)
        
        return sorted_hotspots[:limit]
