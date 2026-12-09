import os
import streamlit as st
from dotenv import load_dotenv

# 1. 环境变量配置
if "SUPABASE_URL" in st.secrets:
    os.environ["SUPABASE_URL"] = st.secrets["SUPABASE_URL"]
    os.environ["SUPABASE_KEY"] = st.secrets["SUPABASE_KEY"]
else:
    load_dotenv() 

from jobs.simhash_dedup import get_supabase

# 2. 页面设置
st.set_page_config(page_title="AI 智能新闻聚合", page_icon="📰", layout="wide")

# 3. 侧边栏：控制面板
with st.sidebar:
    st.title("🎛️ 控制面板")
    st.markdown("在这里筛选你想看的新闻。")
    
    # 后续这里可以改成从数据库动态拉取分类
    category = st.selectbox("选择分类/地区", ["全部", "国内 (cn)", "国际", "科技"])
    
    st.divider()
    st.markdown("### 数据抓取")
    if st.button("🔄 手动触发抓取", use_container_width=True):
        st.info("🚧 爬虫任务正在开发对接中...\n\n这里未来将调用你的 crawler.py")

# 4. 主页面：新闻列表
st.title("📰 AI 新闻聚合平台")
st.markdown("实时为您筛选、去重并聚合最新资讯")
st.divider()

try:
    # 从数据库读取最新的新闻
    # 限制读取 20 条，按 ID 倒序（最新的在前）
    response = get_supabase().table("news").select("*").order("id", desc=True).limit(20).execute()
    news_list = response.data
    
    if not news_list:
        st.info("当前数据库为空，等待爬虫录入数据...")
    else:
        for news in news_list:
            # 使用 Streamlit 的卡片式布局
            with st.container():
                col1, col2 = st.columns([1, 4])
                
                with col2:
                    st.subheader(news.get('title', '无标题'))
                    
                    # 显示来源、时间等元数据
                    meta_info = f"来源: {news.get('source', '未知')} | 时间: {news.get('published_at', '刚刚')}"
                    st.caption(meta_info)
                    
                    # 显示正文摘要 (截取前 150 个字符)
                    content_preview = news.get('content', '暂无内容')
                    if content_preview:
                        content_preview = content_preview[:150] + "..." if len(content_preview) > 150 else content_preview
                        st.write(content_preview)
                    
                    # 如果有链接，放一个按钮
                    if news.get('url'):
                        st.markdown(f"[阅读原文]({news.get('url')})")
                        
                st.divider() # 每一条新闻下面加一条分割线

except Exception as e:
    st.error(f"无法加载新闻列表，请检查数据库配置: {e}")
