import os
import streamlit as st
from dotenv import load_dotenv
from datetime import datetime

# 1. 加载环境变量 (云端读取 Secrets，本地读取 .env)
if "SUPABASE_URL" in st.secrets:
    os.environ["SUPABASE_URL"] = st.secrets["SUPABASE_URL"]
    os.environ["SUPABASE_KEY"] = st.secrets["SUPABASE_KEY"]
else:
    load_dotenv() 

# 导入核心模块
from jobs.simhash_dedup import get_simhash, find_duplicate, get_supabase

# 2. 页面基础设置
st.set_page_config(page_title="AI 新闻查重系统", page_icon="📰", layout="centered")
st.title("📰 AI 新闻智能查重系统")
st.markdown("基于 **SimHash** 算法，快速检测新闻是否重复，并自动拦截入库。")
st.divider() # 画一条分割线

# 3. 左侧输入区
st.subheader("📝 录入新闻内容")

# 使用两列布局，让输入框不那么拥挤
col1, col2 = st.columns(2)
with col1:
    source = st.text_input("新闻来源", value="测试来源", placeholder="例如：新浪科技")
    region = st.text_input("地区", value="cn")
with col2:
    lang = st.text_input("语言", value="zh")
    url = st.text_input("原文链接", placeholder="https://...")

# 标题和正文输入
title = st.text_input("新闻标题", placeholder="请输入新闻标题...")
body = st.text_area("新闻正文", height=200, placeholder="请输入新闻正文内容...")

st.divider()

# 4. 核心操作按钮
if st.button("🚀 开始查重并尝试入库", type="primary", use_container_width=True):
    if not title or not body:
        st.warning("⚠️ 请至少填写标题和正文内容！")
    else:
        with st.spinner("正在计算指纹并比对数据库..."):
            try:
                # 拼接内容并计算指纹
                content_to_hash = f"{title}\n{body}"
                fp = get_simhash(content_to_hash)
                
                # 查重
                dup = find_duplicate(fp, threshold=3)
                
                if dup:
                    st.error("🛑 拦截成功：发现高度相似的重复新闻！")
                    st.info(f"👉 **重复的新闻 ID**: {dup['id']}")
                    st.info(f"👉 **相似度极高的指纹**: {dup['simhash']}")
                else:
                    st.success("✨ 查重通过：未发现重复，正在写入数据库...")
                    
                    # 构造数据入库 (注意：字段名尽量与你的 Supabase 数据库对应)
                    payload = {
                        "title": title,
                        "body": body,          # 如果你的数据库列名叫 content，请把这里改成 "content": body
                        "source": source,
                        "url": url,
                        "lang": lang,
                        "region": region,
                        "simhash": fp,
                        "published_at": datetime.now().isoformat(),
                    }
                    
                    res = get_supabase().table("news").insert(payload).execute()
                    
                    st.success("🎉 入库成功！数据已保存到云端。")
                    with st.expander("点击查看入库的数据详情"):
                        st.json(res.data)

            except Exception as e:
                st.error(f"❌ 运行失败，请检查网络或数据库配置。错误信息: {e}")
