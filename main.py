import os
from dotenv import load_dotenv

# 加载 .env 里的环境变量
load_dotenv()

from jobs.simhash_dedup import get_simhash, find_duplicate, supabase

def test_dedup():
    print("🚀 开始测试 SimHash 查重系统...")
    
    # 模拟一条抓取到的新闻
    title = "苹果公司发布最新款 Mac mini"
    body = "今天凌晨，苹果公司正式发布了搭载 M4 芯片的全新 Mac mini，性能大幅提升，体积进一步缩小。"
    content = f"{title}\n{body}"
    
    # 1. 计算指纹
    fp = get_simhash(content)
    print(f"✅ 算出的 SimHash 指纹: {fp}")
    
    # 2. 去数据库查重
    print("🔍 正在数据库中查找重复...")
    dup = find_duplicate(fp, threshold=3)
    
    if dup:
        print(f"⚠️ 发现重复！跳过入库。重复的新闻 ID 是: {dup['id']}")
        return
        
    print("✨ 没有重复，准备入库...")
    
    # 3. 写入数据库
    try:
        payload = {
            "title": title,
            "body": body,
            "source": "测试来源",
            "published_at": "2026-12-07T20:00:00Z",
            "url": "https://example.com/test-news",
            "lang": "zh",
            "region": "cn",
            "simhash": fp,
        }
        res = supabase.table("news").insert(payload).execute()
        print(f"🎉 成功入库！数据: {res.data}")
        
        print("\n--- 模拟第二次抓到完全一样的新闻 ---")
        dup2 = find_duplicate(fp, threshold=3)
        if dup2:
            print(f"🛑 成功拦截！发现重复新闻，ID 为: {dup2['id']}，不再重复入库。")
            
    except Exception as e:
        print(f"❌ 入库失败，请检查数据库配置: {e}")

if __name__ == "__main__":
    test_dedup()