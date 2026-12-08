import openai, os, json, time
from supabase import create_client
from dotenv import load_dotenv

# 1. 加载环境变量
load_dotenv()

# 2. 初始化客户端（使用 os.getenv 更安全）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# 启动前做个检查，防止没配 .env 报错
if not all([DEEPSEEK_API_KEY, SUPABASE_URL, SUPABASE_KEY]):
    raise ValueError("❌ 缺失环境变量！请检查项目根目录的 .env 文件是否包含 DEEPSEEK_API_KEY, SUPABASE_URL, SUPABASE_KEY")

client = openai.OpenAI(
    api_key=DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com/v1"
)
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

SYSTEM_PROMPT = """你是一个只做抽取、不做推断的信息提取器。
只输出 JSON，格式严格如下：
{
  "facts": ["原文中明确出现的关键事实1"],
  "claims": [{"actor": "方名称", "stance": "其说法"}],
  "actors": ["人物或组织"],
  "numbers": ["数字"],
  "locations": ["地点"],
  "confidence": 0.8
}
没有出现的字段留空数组。不要编造。"""

def extract_one(news_id: int):
    # 获取新闻原文
    n = supabase.table("news").select("title, body").eq("id", news_id).single().execute().data
    text = n["title"] + "\n" + n["body"][:3000]

    # 调用大模型
    resp = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text}
        ],
        response_format={"type": "json_object"},
        temperature=0.1 # 抽取任务建议调低温度，让输出更稳定
    )
    
    # 解析 JSON (增加异常捕获，防止大模型输出格式错误导致崩溃)
    try:
        content = resp.choices[0].message.content
        data = json.loads(content)
    except json.JSONDecodeError:
        print(f"⚠️ JSON 解析失败，大模型原始返回: {resp.choices[0].message.content}")
        return # 跳过本条

    # 更新到 Supabase
    supabase.table("evidence").update({
        "fact": "；".join(data.get("facts", [])),
        "stance": json.dumps(data.get("claims", []), ensure_ascii=False),
        "actors": data.get("actors", []),
        "numbers": data.get("numbers", []),
        "locations": data.get("locations", []),
        "confidence": data.get("confidence", 0.5),
    }).eq("news_id", news_id).execute()

def extract_all():
    # 查询 evidence 表中 fact 为空的数据
    rows = supabase.table("evidence").select("news_id").is_("fact", "null").execute().data
    
    if not rows:
        print("🤷‍♂️ 没有找到需要提取的新闻（fact 为 null 的记录为空）。")
        return

    print(f"🚀 共找到 {len(rows)} 条需要处理的数据，开始提取...")
    
    for i, r in enumerate(rows):
        try:
            extract_one(r["news_id"])
            print(f"✅ [{i+1}/{len(rows)}] extracted news_id={r['news_id']}")
            
            # 💡 增加延迟，防止 DeepSeek API 触发限流（Rate Limit）
            time.sleep(1) 
            
        except Exception as e:
            print(f"❌ failed news_id={r['news_id']}: {e}")

if __name__ == "__main__":
    extract_all()