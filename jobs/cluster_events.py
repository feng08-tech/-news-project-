# ==========================================
# 1. 强制禁用代理
# ==========================================
import os
os.environ["NO_PROXY"] = "*"

# ==========================================
# 2. 路径修复
# ==========================================
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

# ==========================================
# 3. 导入依赖 (注意这里没有 bs4 啦！)
# ==========================================
import json
from datetime import datetime, timedelta, timezone
from supabase import create_client
from dotenv import load_dotenv
from embedding import get_embedding

load_dotenv()
supabase = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])

THRESHOLD = 0.75
WINDOW_HOURS = 720  # 放宽到30天，确保能找到你刚爬的数据

def cluster_recent_news():
    since = (datetime.now(timezone.utc) - timedelta(hours=WINDOW_HOURS)).isoformat()
    
    res = supabase.table("news").select("id, title, body, source, published_at, url, embedding") \
        .gte("published_at", since) \
        .not_.is_("embedding", "null") \
        .execute()
    
    news_list = res.data
    if not news_list:
        print("没有找到符合条件的新闻，请检查数据库里的发布时间。")
        return
        
    print(f"🔍 找到 {len(news_list)} 条新闻，开始聚类分析...")
        
    used = set()
    for i, n in enumerate(news_list):
        if n["id"] in used:
            continue
            
        emb = n["embedding"]
        if isinstance(emb, str):
            emb = json.loads(emb)
            
        similar = supabase.rpc("match_news", {
            "query_embedding": emb,
            "match_threshold": THRESHOLD,
            "match_count": 20
        }).execute().data
        
        member_ids = [n["id"]] + [s["id"] for s in similar if s["id"] != n["id"]]
        member_ids = [mid for mid in member_ids if mid not in used]
        
        if len(member_ids) < 2:
            print(f"⏭️ 新闻 ID {n['id']} 相似度不够，跳过")
            continue
            
        title = n["title"]
        summary = f"{len(member_ids)} 篇相关报道"
        
        cluster = supabase.table("event_clusters").insert({
            "title": title,
            "summary": summary,
            "start_at": n["published_at"],
            "end_at": n["published_at"],
        }).execute().data[0]
        
        for idx, mid in enumerate(member_ids, start=1):
            row = next(x for x in news_list if x["id"] == mid)
            supabase.table("evidence").insert({
                "event_id": cluster["id"],
                "news_id": mid,
                "source": row.get("source"),
                "published_at": row.get("published_at"),
                "url": row.get("url"),
                "citation_no": idx,
            }).execute()
            
        used.add(mid)
        print(f"✅ 成功聚类事件：{title[:15]}...")
        
    print(f"🎉 聚类完成，共处理 {len(used)} 篇新闻")

if __name__ == "__main__":
    cluster_recent_news()