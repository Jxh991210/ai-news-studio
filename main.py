import click
from loguru import logger
import os
from dotenv import load_dotenv
# 加载.env环境变量
load_dotenv()
import schedule
import time
from hotspot_collector import HotspotCollector
from copywriter import Copywriter
from tts_generator import TTSGenerator
from video_generator import VideoGenerator
from datetime import datetime

@click.group()
def cli():
    """AI热点内容生产线 - 全自动生成+发布短视频"""
    os.makedirs("./output", exist_ok=True)

@cli.command()
@click.option("--count", default=1, help="生成内容数量")
@click.option("--no-video", is_flag=True, default=False, help="跳过视频生成")
@click.option(
    "--source",
    default="toutiao",
    type=click.Choice(["toutiao", "searxng", "keywords"], case_sensitive=False),
    help="新闻来源：toutiao=头条热榜（中文，Pexels用英文翻译搜）；searxng=SearXNG搜索（国际新闻，Pexels直接用原关键词）；keywords=自定义关键词（需配合--keywords）",
)
@click.option(
    "--keywords",
    default=None,
    help="自定义关键词，逗号分隔，例如：AI,stocks,climate（--source=keywords 时生效）",
)
def generate(count, no_video, source, keywords):
    """只生成内容，不发布"""
    logger.info(f"开始生成{count}条内容，来源：{source}")
    collector = HotspotCollector()
    copywriter = Copywriter()
    tts = TTSGenerator()
    video_gen = VideoGenerator()

    if source == "toutiao":
        hotspots = collector.get_all_hotspots()[:count]
    elif source == "searxng":
        # 用 config.yaml 里的 subscribe.keywords 去 SearXNG 搜国际新闻
        import yaml
        with open("config.yaml") as f:
            cfg = yaml.safe_load(f)
        kws = cfg.get("subscribe", {}).get("keywords", ["technology", "economy"])
        hotspots = collector.search_by_keywords(kws, count=count)
    else:  # keywords
        if not keywords:
            logger.error("--source=keywords 时必须提供 --keywords 参数，例如：--keywords=AI,stocks")
            return
        kws = [k.strip() for k in keywords.split(",") if k.strip()]
        hotspots = collector.search_by_keywords(kws, count=count)
    for idx, hs in enumerate(hotspots):
        logger.info(f"正在处理第{idx+1}条热点：{hs['title']}")
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        save_dir = f"./output/{timestamp}_{hs['title'][:15].replace('/', '_')}"
        os.makedirs(save_dir, exist_ok=True)
        
        # 生成文案
        script = copywriter.generate_script(hs["title"], hs["content"])
        if not script:
            # 降级方案，避免模型权限问题卡住
            script = f"家人们注意了！刚刚突发消息：{hs['title']}，目前事件还在进一步发展中，赶紧点赞关注，我会第一时间给大家带来后续最新报道！"
            logger.info(f"使用默认文案：{script[:50]}...")
        
        # 生成标题标签
        title_tags = copywriter.generate_title_tags(script)
        if not title_tags:
            title_tags = f"标题：\n1. {hs['title']}\n2. 突发！{hs['title']}\n3. 速看！{hs['title']}最新消息\n\n标签：#热点 #新闻 #{hs['title'][:8].replace(' ', '')}"
        
        # 生成语音（同时返回逐句字幕时间戳）
        audio_path, subtitles = tts.generate(script, f"{save_dir}/audio")
        logger.info(f"语音文件：{audio_path}，字幕条数：{len(subtitles)}")
        
        # 生成视频：确定 Pexels 搜索关键词
        video_path = None
        if not no_video and audio_path:
            if source in ("searxng", "keywords"):
                # 国际新闻/自定义关键词：已是英文，直接用，无需翻译
                en_keyword = hs.get("keyword", hs["title"])
                logger.info(f"直接使用英文关键词：{en_keyword}")
            else:
                # 头条中文新闻：调用LLM翻译成英文关键词
                try:
                    translation_prompt = f"将以下新闻标题的核心主题翻译成1-2个英文单词，要直接反映新闻内容（例如：油价→oil price，台湾选举→Taiwan election，地震→earthquake，降息→interest rate），只返回英文单词，不要其他内容：{hs['title']}"
                    translation_resp = copywriter.client.chat.completions.create(
                        model=copywriter.model,
                        messages=[{"role": "user", "content": translation_prompt}],
                        temperature=0.3
                    )
                    en_keyword = translation_resp.choices[0].message.content.strip()
                    logger.info(f"翻译英文关键词成功：{en_keyword}")
                except Exception as e:
                    logger.warning(f"关键词翻译失败，使用默认：{str(e)}")
                    en_keyword = hs["title"]
            video_path = video_gen.generate(audio_path, script, hs['title'], en_keyword, f"{save_dir}/video", subtitles=subtitles)
            logger.info(f"视频文件：{video_path}")
        
        # 保存内容
        with open(f"{save_dir}/info.md", "w") as f:
            f.write(f"# {hs['title']}\n\n")
            f.write(f"## 热点来源：{hs['source']}\n")
            f.write(f"## 原始链接：{hs['url']}\n\n")
            f.write(f"## 口播文案\n{script}\n\n")
            f.write(f"## 标题标签\n{title_tags}\n\n")
            if audio_path:
                f.write(f"## 语音文件：{audio_path}\n")
            if video_path:
                f.write(f"## 视频文件：{video_path}\n")
        
        logger.success(f"第{idx+1}条内容处理完成，保存到：{save_dir}")
    logger.success("全部内容生成完成")

@cli.command()
def run():
    """完整流程：生成+审核+发布"""
    logger.info("开始完整内容生产流程")
    generate.callback(count=3, no_video=False)
    # 后续补充审核、自动发布逻辑
    logger.success("完整流程执行完成")

@cli.command()
@click.option(
    "--source",
    default="toutiao",
    type=click.Choice(["toutiao", "searxng", "keywords"], case_sensitive=False),
    help="新闻来源（同 generate 命令）",
)
@click.option("--keywords", default=None, help="自定义关键词，逗号分隔（--source=keywords 时生效）")
def hotlist(source, keywords):
    """预览当前热点列表（不生成内容）"""
    collector = HotspotCollector()
    if source == "toutiao":
        hotspots = collector.get_all_hotspots()[:20]
    elif source == "searxng":
        import yaml
        with open("config.yaml") as f:
            cfg = yaml.safe_load(f)
        kws = cfg.get("subscribe", {}).get("keywords", ["technology", "economy"])
        hotspots = collector.search_by_keywords(kws, count=20)
    else:
        if not keywords:
            logger.error("--source=keywords 时必须提供 --keywords")
            return
        kws = [k.strip() for k in keywords.split(",") if k.strip()]
        hotspots = collector.search_by_keywords(kws, count=20)
    logger.info(f"[{source}] 热点TOP{len(hotspots)}：")
    for i, h in enumerate(hotspots):
        logger.info(f"{i+1}. {h['title']} 热度：{h.get('hot_value', '未知')}")

@cli.command()
def schedule_task():
    """定时任务模式：每天固定时间自动生产"""
    logger.info("启动定时任务模式，每天10点、14点、18点、22点自动生成内容")
    schedule.every().day.at("10:00").do(run.callback)
    schedule.every().day.at("14:00").do(run.callback)
    schedule.every().day.at("18:00").do(run.callback)
    schedule.every().day.at("22:00").do(run.callback)
    
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    cli()
