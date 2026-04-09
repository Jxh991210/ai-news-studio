import requests
import os
import random
from loguru import logger
from urllib.parse import urlparse

class PexelsDownloader:
    def __init__(self, api_key=None, save_dir="./assets/backgrounds"):
        self.api_key = api_key or os.getenv("PEXELS_API_KEY", "YOUR_PEXELS_API_KEY")
        self.save_dir = save_dir
        os.makedirs(save_dir, exist_ok=True)
        self.base_url = "https://api.pexels.com/v1/videos/search"
        # 常用的通用背景关键词，当匹配不到的时候用
        self.default_keywords = ["abstract", "city", "nature", "technology", "gradient", "blur background"]
    
    def search_video(self, keyword, per_page=10, min_duration=10, max_duration=60):
        """搜索pexels视频，返回视频下载链接"""
        headers = {"Authorization": self.api_key}
        params = {
            "query": keyword,
            "per_page": per_page,
            "min_duration": min_duration,
            "max_duration": max_duration,
            "orientation": "portrait"  # 竖屏，直接适配短视频
        }
        
        try:
            response = requests.get(self.base_url, headers=headers, params=params, timeout=10)
            if response.status_code != 200:
                logger.warning(f"Pexels搜索失败，状态码：{response.status_code}，使用默认关键词")
                return self.search_video(random.choice(self.default_keywords))
            
            data = response.json()
            videos = data.get("videos", [])
            if not videos:
                logger.warning(f"关键词'{keyword}'未找到匹配视频，使用默认关键词")
                return self.search_video(random.choice(self.default_keywords))
            
            # 随机选一个视频
            selected = random.choice(videos)
            # 找最高清的文件
            video_files = [f for f in selected["video_files"] if f["height"] >= 1080]
            if not video_files:
                video_files = selected["video_files"]
            best_file = max(video_files, key=lambda x: x["height"])
            return best_file["link"]
        except Exception as e:
            logger.error(f"Pexels搜索失败：{str(e)}，使用默认关键词")
            return self.search_video(random.choice(self.default_keywords))
    
    def download_video(self, url, filename=None):
        """下载视频到本地，返回本地路径"""
        if not filename:
            filename = os.path.basename(urlparse(url).path)
        save_path = os.path.join(self.save_dir, filename)
        
        if os.path.exists(save_path):
            logger.info(f"视频已存在，跳过下载：{save_path}")
            return save_path
        
        try:
            response = requests.get(url, stream=True, timeout=30)
            with open(save_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=1024*1024):
                    if chunk:
                        f.write(chunk)
            logger.info(f"视频下载成功：{save_path}")
            return save_path
        except Exception as e:
            logger.error(f"视频下载失败：{str(e)}")
            return None
    
    def get_background_video(self, keyword):
        """一站式获取背景视频：搜索+下载，返回本地路径"""
        video_url = self.search_video(keyword)
        if not video_url:
            return None
        return self.download_video(video_url)

    def get_background_videos(self, keyword, count=5):
        """一次搜索，返回 count 条不重复视频的本地路径列表"""
        headers = {"Authorization": self.api_key}
        params = {
            "query": keyword,
            "per_page": max(count * 2, 10),  # 多搜一些保证去重后够用
            "min_duration": 10,
            "max_duration": 60,
            "orientation": "portrait",
        }
        try:
            response = requests.get(self.base_url, headers=headers, params=params, timeout=10)
            if response.status_code != 200:
                logger.warning(f"Pexels批量搜索失败，状态码：{response.status_code}")
                return []
            videos = response.json().get("videos", [])
            if not videos:
                logger.warning(f"关键词'{keyword}'未找到视频")
                return []
        except Exception as e:
            logger.error(f"Pexels批量搜索失败：{str(e)}")
            return []

        # 打乱后取前 count 条，下载并去重
        random.shuffle(videos)
        paths = []
        for v in videos[:count]:
            video_files = [f for f in v["video_files"] if f["height"] >= 1080]
            if not video_files:
                video_files = v["video_files"]
            best = max(video_files, key=lambda x: x["height"])
            path = self.download_video(best["link"])
            if path and path not in paths:
                paths.append(path)
            if len(paths) >= count:
                break
        return paths
