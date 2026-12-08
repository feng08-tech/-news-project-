# jobs/simhash_dedup.py
from __future__ import annotations

import os
import logging
from decimal import Decimal
from typing import Any, Optional

from simhash import Simhash
from supabase import create_client, Client

logger = logging.getLogger(__name__)

# 声明全局变量，先不初始化
_supabase: Optional[Client] = None

def get_supabase() -> Client:
    """按需获取 Supabase 客户端，避免一导入就卡死"""
    global _supabase
    if _supabase is None:
        url = os.environ.get("SUPABASE_URL")
        key = os.environ.get("SUPABASE_KEY")
        if not url or not key:
            raise ValueError("缺少环境变量 SUPABASE_URL 或 SUPABASE_KEY")
        _supabase = create_client(url, key)
    return _supabase

def hamming_distance(h1: int, h2: int) -> int:
    return bin(h1 ^ h2).count("1")

def get_simhash(text: str) -> int:
    text = (text or "").strip()
    return Simhash(text[:5000]).value

def _as_int(value: Any) -> Optional[int]:
    if value is None: return None
    if isinstance(value, int): return value
    if isinstance(value, Decimal): return int(value)
    if isinstance(value, str):
        s = value.strip()
        if not s: return None
        return int(s)
    return int(value)

def _iter_existing_hashes(batch_size: int = 1000):
    offset = 0
    client = get_supabase() # 只有真正调用查重的时候才去连接
    while True:
        res = (
            client.table("news") # 这里用 client
            .select("id,simhash")
            .not_.is_("simhash", "null")
            .order("id")
            .range(offset, offset + batch_size - 1)
            .execute()
        )
        rows = res.data or []
        for row in rows:
            h = _as_int(row.get("simhash"))
            if h is not None:
                yield {"id": row.get("id"), "simhash": h}
        if len(rows) < batch_size: break
        offset += batch_size

def find_duplicate(new_hash: int, threshold: int = 3) -> Optional[dict]:
    for row in _iter_existing_hashes():
        if hamming_distance(new_hash, row["simhash"]) <= threshold:
            return row
    return None

def is_duplicate(new_hash: int, threshold: int = 3) -> bool:
    return find_duplicate(new_hash, threshold) is not None