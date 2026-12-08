# ==========================================
# 1. 强制禁用代理（解决 Connection refused 报错）
# ==========================================
import os
os.environ["NO_PROXY"] = "*"

from pathlib import Path
from sentence_transformers import SentenceTransformer

# ==========================================
# 2. 从本地加载模型
# ==========================================
# 自动定位到项目根目录下的 models/all-MiniLM-L6-v2 文件夹
base_dir = Path(__file__).resolve().parent
model_path = base_dir / "models" / "all-MiniLM-L6-v2"

# 从本地文件夹加载模型
model = SentenceTransformer(str(model_path), device="cpu")

# ==========================================
# 3. 向量化函数
# ==========================================
def get_embedding(text: str) -> list[float]:
    if not text or not text.strip():
        return [0.0] * 384
    
    text = text.replace("\n", " ").strip()
    # 生成 384 维向量并转为 Python 列表
    embedding = model.encode(text, convert_to_numpy=True).tolist()
    return embedding