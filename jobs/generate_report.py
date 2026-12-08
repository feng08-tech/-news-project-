import os
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

import openai
from supabase import create_client
from dotenv import load_dotenv

load_dotenv()
client = openai.OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com/v1"
)
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

REPORT_PROMPT = """你是情报分析助手。只能基于给定证据列表生成报告。
每个关键结论后必须标注 [E1][E2] 这样的引用编号。
多源说法不一致时，单列“冲突与分歧”。
区分“已证实事实 / 单一来源说法 / 分析推断”。
不得引入证据列表之外的事实。
输出 Markdown，固定结构：
## 摘要
## 关键事实
## 时间线
## 多方说法与分歧
## 影响分析
## 风险与不确定性
## 来源列表"""

def build_evidence_text(event_id: int) -> str:
    rows = supabase.table("evidence").select("*").eq("event_id", event_id).order("citation_no").execute().data
    lines = []
    for e in rows:
        lines.append(
            f"[E{e.get('citation_no')}] 来源：{e.get('source')}，时间：{e.get('published_at')}\n"
            f"事实：{e.get('fact')}\n说法：{e.get('stance')}\n链接：{e.get('url')}\n"
        )
    return "\n".join(lines)

def generate_for_event(event_id: int):
    evidence_text = build_evidence_text(event_id)
    if not evidence_text.strip():
        print(f"⚠️ 事件 {event_id} 没有证据，跳过。")
        return

    print(f"🧠 正在为事件 {event_id} 生成报告...")
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": REPORT_PROMPT},
            {"role": "user", "content": f"证据列表：\n\n{evidence_text}"}
        ]
    )
    markdown = resp.choices[0].message.content

    supabase.table("reports").insert({
        "event_id": event_id,
        "report_type": "event",
        "title": f"事件分析报告 #{event_id}",
        "markdown": markdown,
        "status": "draft",
        "model": "deepseek-chat",
        "prompt_version": "v1",
    }).execute()
    print(f"✅ 事件 {event_id} 报告已生成并保存到数据库！")