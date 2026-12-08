# jobs/simhash_dedup.py
from __future__ import annotations

import os
import logging
from decimal import Decimal
from typing import Any, Optional

from simhash import Simhash
from supabase import create_client, Client

logger = logging.getLogger(__name__)

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError("缺少环境变量 SUPABASE_URL 或 SUPABASE_KEY")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


def hamming_distance(h1: int, h2: int) -> int:
    """计算两个 64 位 SimHash 的汉明距离。"""
    return bin(h1 ^ h2).count("1")


def get_simhash(text: str) -> int:
    """
    用标题+正文计算 SimHash。
    截断到 5000 字符，防止超长文本影响性能。
    """
    text = (text or "").strip()
    return Simhash(text[:5000]).value


def _as_int(value: Any) -> Optional[int]:
    """
    Supabase numeric 列读出来可能是 Decimal / str / int。
    统一转成 int，方便做 XOR 和汉明距离。
    """
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, Decimal):
        return int(value)
    if isinstance(value, str):
        s = value.strip()
        if not s:
            return None
        return int(s)
    return int(value)


def _iter_existing_hashes(batch_size: int = 1000):
    """
    分页读取 news 表里所有非空 simhash。
    Supabase 默认一次最多返回 1000 行左右，所以必须分页。
    """
    offset = 0
    while True:
        res = (
            supabase.table("news")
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
                yield {
                    "id": row.get("id"),
                    "simhash": h,
                }

        if len(rows) < batch_size:
            break

        offset += batch_size


def find_duplicate(new_hash: int, threshold: int = 3) -> Optional[dict]:
    """
    查找是否已有重复新闻。
    返回重复行的 dict：{"id": ..., "simhash": ...}
    没有重复返回 None。
    """
    for row in _iter_existing_hashes():
        if hamming_distance(new_hash, row["simhash"]) <= threshold:
            return row
    return None


def is_duplicate(new_hash: int, threshold: int = 3) -> bool:
    """
    兼容你原来的调用方式。
    """
    return find_duplicate(new_hash, threshold) is not None