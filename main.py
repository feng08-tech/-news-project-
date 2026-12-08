import os
import streamlit as st
from dotenv import load_dotenv

# 1. 加载环境变量 (本地读取 .env，云端读取 Secrets)
if "SUPABASE_URL" in st.secrets:
    os.environ["SUPABASE_URL"] = st.secrets["SUPABASE_URL"]
    os.environ["SUPABASE_KEY"] = st.secrets["SUPABASE_KEY"]
    os.environ["DEEPSEEK_API_KEY"] = st.secrets["DEEPSEEK_API_KEY"]
else:
    load_dotenv() # 本地开发时使用

# 🌟 改动 1：这里把 supabase 删掉了，换成了 get_supabase
from jobs.simhash_dedup import get_simhash, find_duplicate, get_supabase

# 2. 设置网页标题
st.title("📰 AI 新闻查重系统测试")
st.write("点击下方按钮，模拟一次新闻去重与入库操作。")

# 3. 把所有逻辑放进按钮触发的事件里
if st.button("🚀 开始测试 SimHash 查重"):
    with st.spinner("正在计算指纹并查询数据库..."):
        try:
            title = "苹果公司发布最新款 Mac mini"
            body = "今天凌晨，苹果公司正式发布了搭载 M4 芯片的全新 Mac mini，性能大幅提升，体积进一步缩小。"
            content = f"{title}\n{body}"
            
            # 1. 计算指纹
            fp = get_simhash(content)
            st.info(f"✅ 算出的 SimHash 指纹: {fp}")
            
            # 2. 去数据库查重
            st.info("🔍 正在数据库中查找重复...")
            dup = find_duplicate(fp, threshold=3)
            
            if dup:
                st.warning(f"⚠️ 发现重复！跳过入库。重复的新闻 ID 是: {dup['id']}")
            else:
                st.success("✨ 没有重复，准备入库...")
                
                # 3. 写入数据库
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
                
                # 🌟 改动 2：用 get_supabase() 替代原来的 supabase
                res = get_supabase().table("news").insert(payload).execute()
                
                st.success(f"🎉 成功入库！")
                st.json(res.data)
                
                st.info("--- 模拟第二次抓到完全一样的新闻 ---")
                dup2 = find_duplicate(fp, threshold=3)
                if dup2:
                    st.error(f"🛑 成功拦截！发现重复新闻，ID 为: {dup2['id']}，不再重复入库。")
                    
        except Exception as e:
            st.error(f"❌ 运行失败，请检查数据库配置或网络: {e}")