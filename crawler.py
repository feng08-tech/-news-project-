# crawler.py
import logging
import os
from dotenv import load_dotenv

# 1. 加载环境变量（必须在导入其他自定义模块前）
load_dotenv()

# 2. 导入写好的查重模块和 Supabase 客户端
from jobs.simhash_dedup import get_simhash, find_duplicate, supabase

# 配置日志格式
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def save_news(title: str, body: str, source: str, published_at: str, url: str, lang: str, region: str, threshold: int = 3):
    """
    处理单条新闻的查重和入库。
    - 如果重复，跳过并返回 None。
    - 如果不重复，入库并返回插入的数据。
    """
    title = title or ""
    body = body or ""
    
    # 1. 拼接标题和正文计算指纹
    content = f"{title}\n{body}"
    fp = get_simhash(content)

    # 2. 查重（调用 simhash_dedup.py 中的 find_duplicate）
    dup = find_duplicate(fp, threshold=threshold)
    if dup:
        logger.warning(f"⏭️ [SKIP duplicate] 「{title[:30]}...」 冲突ID: {dup['id']}")
        return None

    # 3. 构造入库数据
    payload = {
        "title": title,
        "body": body,
        "source": source,
        "published_at": published_at,
        "url": url,
        "lang": lang,
        "region": region,
        "simhash": fp,  # 关键：把指纹存下来
    }

    # 4. 写入数据库
    try:
        res = supabase.table("news").insert(payload).execute()
        logger.info(f"✅ [INSERT] 「{title[:30]}...」 入库成功!")
        return res.data
    except Exception as e:
        logger.error(f"❌ [ERROR] 入库失败，错误信息: {e}")
        return None


def main():
    # ==========================================
    # 这里是你以后放真实抓取结果的地方
    # 现在我用两条模拟数据，帮你测试完整流程
    # ==========================================
    news_items = [
        {
            "title": "OpenAI 发布 GPT-5 模型",
            "body": "今日凌晨，OpenAI 在发布会上正式推出了全新的 GPT-5 模型，推理能力大幅提升。",
            "source": "科技日报",
            "published_at": "2026-12-07T20:00:00Z",
            "url": "https://example.com/gpt5",
            "lang": "zh",
            "region": "cn",
        },
        {
            # 这一条是完全重复的（模拟不同网站转载的同一篇新闻）
            "title": "OpenAI 发布 GPT-5 模型",
            "body": "今日凌晨，OpenAI 在发布会上正式推出了全新的 GPT-5 模型，推理能力大幅提升。",
            "source": "转载的小网站",
            "published_at": "2026-12-07T21:30:00Z",
            "url": "https://example.com/copy-gpt5",
            "lang": "zh",
            "region": "cn",
        },
        {
            "title": "苹果公司公布最新财报",
            "body": "苹果公司今日公布了第四季度财报，营收超出市场预期，主要得益于 iPhone 和服务业务的强劲增长。",
            "source": "财经网",
            "published_at": "2026-12-07T22:00:00Z",
            "url": "https://example.com/apple",
            "lang": "zh",
            "region": "cn",
        }
    ]

    logger.info(f"🚀 开始处理，共 {len(news_items)} 条新闻数据...")

    # 循环处理每一条新闻
    for item in news_items:
        title = item.get("title")
        if not title:
            continue
            
        save_news(
            title=title,
            body=item.get("body", ""),
            source=item.get("source", ""),
            published_at=item.get("published_at"),
            url=item.get("url", ""),
            lang=item.get("lang", "zh"),
            region=item.get("region", "cn"),
            threshold=3,
        )
        
    logger.info("🏁 所有新闻处理完毕！")

if __name__ == "__main__":
    main()