import os
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent))

from supabase import create_client
from dotenv import load_dotenv
from jobs.generate_report import generate_for_event

load_dotenv()
supabase = create_client(os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY"))

def run_jobs():
    # 查询状态为 pending 的任务
    jobs = supabase.table("report_jobs").select("*").eq("status", "pending").execute().data
    
    if not jobs:
        print("没有待处理的报告任务。")
        return

    for job in jobs:
        try:
            print(f"开始处理任务 ID: {job['id']} (事件 ID: {job['event_id']})")
            generate_for_event(job["event_id"])
            supabase.table("report_jobs").update({"status": "done"}).eq("id", job["id"]).execute()
            print(f"✅ 任务 {job['id']} 完成。")
        except Exception as e:
            print(f"❌ 任务 {job['id']} 失败: {e}")
            supabase.table("report_jobs").update({"status": "failed", "error": str(e)}).eq("id", job["id"]).execute()

if __name__ == "__main__":
    run_jobs()