import streamlit as st
import pandas as pd
import os
from supabase import create_client
from dotenv import load_dotenv

# 加载环境
load_dotenv()
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

st.set_page_config(page_title="AI 情报分析系统", layout="wide")
st.title("📰 AI 情报分析系统")

# 获取新闻数据
@st.cache_data(ttl=60) # 缓存60秒，避免频繁请求
def load_news():
    res = supabase.table("news").select("*").execute()
    return pd.DataFrame(res.data)

df = load_news()

if df.empty:
    st.warning("数据库里没有新闻数据，快去跑爬虫吧！")
    st.stop()

# ================= 侧边栏过滤 =================
st.sidebar.header("🔍 数据过滤")
# 兼容性处理，防止某些字段为空报错
regions = sorted(df["region"].dropna().unique().tolist()) if "region" in df.columns else []
sources = sorted(df["source"].dropna().unique().tolist()) if "source" in df.columns else []

selected_regions = st.sidebar.multiselect("地区", options=regions, default=regions)
selected_sources = st.sidebar.multiselect("来源", options=sources, default=sources)

# 应用过滤
filtered_df = df.copy()
if selected_regions and "region" in df.columns:
    filtered_df = filtered_df[filtered_df["region"].isin(selected_regions)]
if selected_sources and "source" in df.columns:
    filtered_df = filtered_df[filtered_df["source"].isin(selected_sources)]

# ================= 展示新闻列表 =================
st.subheader(f"📊 当前共有 {len(filtered_df)} 条新闻")

# 用分页器/卡片展示
for idx, row in filtered_df.iterrows():
    with st.expander(f"📌 {row['title']}"):
        st.write(f"**来源:** {row.get('source', '未知')} | **时间:** {row.get('published_at', '未知')}")
        st.write(row.get('body', '')[:300] + "...")
        
        # 这里对应你的第 9 步：加入生成报告按钮
        news_id = row['id']
        if st.button("🤖 提取证据并生成报告", key=f"btn_{news_id}"):
            # 1. 插入待处理任务
            supabase.table("report_jobs").insert({
                "type": "news_event",
                "event_id": None,
                "query": str(news_id),
                "status": "pending"
            }).execute()
            st.success(f"新闻 #{news_id} 已加入报告生成队列！")
            st.info("请去终端运行 `python3 jobs/run_pending_reports.py` 处理任务。")

st.sidebar.markdown("---")
if st.sidebar.button("🔄 刷新数据"):
    st.cache_data.clear()
    st.rerun()