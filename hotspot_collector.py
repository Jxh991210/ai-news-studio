import requests
import json
import subprocess
from typing import List, Dict
from loguru import logger
import time

SEARXNG_ENDPOINT = "http://localhost:8080/search"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

class HotspotCollector:
    def __init__(self):
        pass
    
    def get_toutiao_hotlist(self) -> List[Dict]:
        """获取今日头条热榜"""
        try:
            url = "https://www.toutiao.com/hot-event/hot-board/?origin=toutiao_pc"
            response = requests.get(url, headers=HEADERS, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            hotspots = []
            for item in data.get("data", []):
                title = item.get("Title") or item.get("QueryWord")
                if not title:
                    continue
                hotspots.append({
                    "title": title,
                    "hot_value": item.get("HotValue"),
                    "url": item.get("Url"),
                    "content": "",
                    "source": "今日头条热榜"
                })
            logger.info(f"获取今日头条热榜成功，共{len(hotspots)}条")
            return hotspots
        except Exception as e:
            logger.error(f"获取头条热榜失败：{str(e)}")
            return []

    def search_searxng(self, query: str, count: int = 20) -> List[Dict]:
        """从SearXNG搜索相关内容，直接调用本地POST接口"""
        SEARXNG_ENDPOINT = "http://localhost:8080/search"
        try:
            # 检测查询是否为英文
            is_english = all(ord(c) < 128 for c in query)

            # 直接调用本地SearXNG POST接口，比调用外部脚本更快更稳定
            params = {
                "q": query,
                "format": "json",
                "time_range": "week",
                "safesearch": 0
            }

            # 英文查询不限制语言和分类，中文查询使用原配置
            if not is_english:
                params["language"] = "zh-CN"
                params["category"] = "news"

            response = requests.post(
                SEARXNG_ENDPOINT,
                data=params,
                timeout=15
            )
            response.raise_for_status()
            data = response.json()

            results = []
            # 过滤无效内容关键词
            blacklist = ["官网", "官方网站", "下载", "登录", "register", "login", "download", "优酷", "爱奇艺", "bilibili", "抖音", "快手"]
            for item in data.get("results", []):
                title = item.get("title", "")
                content = item.get("content", "")

                # 过滤无效内容
                if any(keyword.lower() in title.lower() or keyword.lower() in content.lower() for keyword in blacklist):
                    continue

                # 只保留有标题和内容的结果
                if not title or not content:
                    continue

                results.append({
                    "title": title,
                    "content": content,
                    "url": item.get("url"),
                    "source": item.get("engine", "SearXNG")
                })

            # 按要求限制返回数量
            final_results = results[:count]
            logger.info(f"SearXNG搜索[{query}]成功，共{len(final_results)}条")
            return final_results
        except Exception as e:
            logger.debug(f"SearXNG搜索失败：{str(e)}")
            return []

    def search_by_keywords(self, keywords: List[str], count: int = 10) -> List[Dict]:
        """用自定义关键词从SearXNG搜索新闻，关键词直接作为Pexels搜索词（适合英文/国际新闻）"""
        hotspots = []
        per_kw = max(3, count // len(keywords)) if keywords else count
        # 为每个关键词搜索更多结果，确保总结果足够
        search_count_per_keyword = per_kw * 2  # 每个关键词搜索翻倍数量，以便去重后仍有足够结果
        for kw in keywords:
            results = self.search_searxng(kw, count=search_count_per_keyword)
            for r in results:
                r.setdefault("hot_value", 0)
                r.setdefault("keyword", kw)  # 保留原始关键词，供Pexels搜索用
            hotspots.extend(results)
        # 去重
        seen = set()
        unique = []
        for h in hotspots:
            t = h.get("title", "")
            if t and t not in seen:
                seen.add(t)
                unique.append(h)
        return unique[:count]

    def get_all_hotspots(self, limit: int = 10) -> List[Dict]:
        """获取所有热点，优先用头条热榜，SearXNG作为补充"""
        hotspots = []

        # 优先获取头条热榜
        toutiao_hot = self.get_toutiao_hotlist()
        hotspots.extend(toutiao_hot)
        
        # 去重
        seen_titles = set()
        unique_hotspots = []
        for hot in hotspots:
            title = hot.get("title", "")
            if title and title not in seen_titles:
                seen_titles.add(title)
                unique_hotspots.append(hot)
        
        # 按热度排序
        unique_hotspots.sort(key=lambda x: int(x.get("hot_value", 0)), reverse=True)
        
        # 限制数量
        result = unique_hotspots[:limit]
        logger.info(f"共获取去重后热点{len(result)}条")
        return result

if __name__ == "__main__":
    # 测试
    collector = HotspotCollector()
    hotspots = collector.get_all_hotspots(5)
    for i, hot in enumerate(hotspots):
        print(f"{i+1}. {hot['title']} ({hot['hot_value']})")
