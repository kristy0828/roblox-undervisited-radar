#!/usr/bin/env python3
"""
Undervisited Radar: Rank the Next Roblox Breakout — 参赛作品草稿

用法:
    python3 main.py < snapshot.json
    python3 main.py --top 10 < snapshot.json     # 只输出前 10 名
    python3 main.py --scores < snapshot.json     # 额外把每款游戏的分数打到 stderr,便于调试

输入: 从 stdin 读入一份 JSON 快照,结构见 README.md 的"输入格式假设"。
输出: 按潜力从高到低的游戏 id,每行一个(只输出总访问量 < 25,000 的游戏)。

只用 Python 3 标准库,离线运行,不访问网络。
"""

import argparse
import json
import math
import sys

VISIT_CEILING = 25_000        # 只有总访问量低于此值的游戏可以出现在输出中
SPIKE_CAP_MULT = 2.0          # 单日访问量超过中位数该倍数时,超出部分计为 spike
TREND_CAP = 0.15              # 日均相对增长率达到该值即趋势分满分
FAV_RATE_FULL = 0.04          # 收藏率达到 4% 即收藏分满分
SESSION_FULL_MIN = 12.0       # 平均会话时长达到 12 分钟即会话分满分

# 字段名映射:官方 kit 的实际字段名可能不同,提交前按 kit 校对这里。
FIELD_ALIASES = {
    "id": ("id", "game_id", "place_id", "universe_id"),
    "name": ("name", "title"),
    "creator": ("creator", "creator_name", "creator_id"),
    "visits": ("visits", "total_visits", "totalVisits", "place_visits"),
    "favorites": ("favorites", "favourites", "total_favorites", "favorited_count"),
    "avg_session": ("avg_session_length", "average_session_length",
                    "avg_session_minutes", "session_length", "avg_playtime"),
    "days_since_launch": ("days_since_launch", "age_days", "days_live",
                          "days_since_created"),
    "daily_visits": ("daily_visits", "dailyVisits", "visits_last_14_days",
                     "last_14_days", "daily_visits_14d"),
}


def pick(d, keys, default=None):
    """按别名顺序取第一个存在的字段。"""
    for k in keys:
        if isinstance(d, dict) and k in d and d[k] is not None:
            return d[k]
    return default


def to_float(x, default=0.0):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) else default


def to_int(x, default=0):
    return int(to_float(x, default))


def median(xs):
    s = sorted(xs)
    n = len(s)
    if n == 0:
        return 0.0
    mid = n // 2
    return s[mid] if n % 2 else (s[mid - 1] + s[mid]) / 2.0


def linreg_slope(ys):
    """对等距时间序列做最小二乘线性回归,返回斜率(单位:访问量/天)。"""
    n = len(ys)
    if n < 2:
        return 0.0
    xs = list(range(n))
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs)
    return num / den if den else 0.0


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def score_game(g):
    """
    返回 (分数, 分项明细 dict)。
    分数越高表示一个月内突破 100,000 访问量的可能性越大。
    """
    visits = to_float(pick(g, FIELD_ALIASES["visits"]))
    favorites = to_float(pick(g, FIELD_ALIASES["favorites"]))
    session = to_float(pick(g, FIELD_ALIASES["avg_session"]))
    days = to_float(pick(g, FIELD_ALIASES["days_since_launch"]))
    raw_daily = pick(g, FIELD_ALIASES["daily_visits"], []) or []
    daily = [max(0.0, to_float(v)) for v in raw_daily]

    detail = {"visits": visits}

    # 没有任何近期访问信号:无法判断,给 0 分。
    if not daily or sum(daily) <= 0:
        detail.update(trend=0.0, momentum=0.0, stability=0.0,
                      fav_rate=0.0, session=0.0, spike_share=1.0,
                      age_factor=0.0, total=0.0)
        return 0.0, detail

    # --- 平均会话时长单位:数值 > 120 视为秒,换算成分钟 ---
    if session > 120:
        session /= 60.0

    med = median(daily)
    base = med if med > 0 else sum(daily) / len(daily)

    # --- 去 spike:单日访问量超过 2 倍中位数的那天直接按中位数算,
    #     不让 spike 当天参与趋势;超出部分另计 spike_share 用于扣分 ---
    cap = SPIKE_CAP_MULT * med if med > 0 else float("inf")
    capped = [v if v <= cap else med for v in daily]
    spike_excess = sum(max(0.0, v - cap) for v in daily)
    spike_share = spike_excess / sum(daily) if sum(daily) > 0 else 0.0

    # 趋势:去 spike 后回归斜率相对基线(中位数)的日增长率
    slope_rel = linreg_slope(capped) / base if base > 0 else 0.0
    trend = clamp(slope_rel / TREND_CAP)

    # 动量:后 7 天均值 vs 前 7 天均值(去 spike 后)
    half = len(capped) // 2
    first_mean = sum(capped[:half]) / half if half else 0.0
    last_mean = sum(capped[half:]) / (len(capped) - half) if len(capped) - half else 0.0
    ratio = last_mean / first_mean if first_mean > 0 else 0.0
    momentum = clamp(ratio - 1.0)  # 翻倍即满分

    # 稳定性:近期访问量中非 spike 部分占比
    stability = 1.0 - spike_share

    # 收藏率:收藏数 / 总访问量
    fav_rate = clamp((favorites / visits) / FAV_RATE_FULL) if visits > 0 else 0.0

    # 会话时长:越长越可能留住玩家
    session_score = clamp(session / SESSION_FULL_MIN)

    # 上线天数:新游加权(上线 0 天为 1,60 天约 0.5,180 天约 0.25)
    age_factor = 1.0 / (1.0 + max(0.0, days) / 60.0)

    core = (0.35 * trend + 0.25 * momentum + 0.15 * stability
            + 0.15 * fav_rate + 0.10 * session_score)
    # 年龄温和调节 + spike 主导再扣分(单日 spike 撑起来的不算真爆发)
    total = core * (0.75 + 0.25 * age_factor) * (1.0 - 0.8 * spike_share)

    detail.update(trend=round(trend, 3), momentum=round(momentum, 3),
                  stability=round(stability, 3), fav_rate=round(fav_rate, 3),
                  session=round(session_score, 3), spike_share=round(spike_share, 3),
                  age_factor=round(age_factor, 3), total=round(total, 4))
    return total, detail


def load_snapshot(text):
    """接受顶层列表,或含 games/snapshot/data 等键的 dict。"""
    data = json.loads(text)
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("games", "snapshot", "data", "items", "results"):
            if isinstance(data.get(key), list):
                return data[key]
        # 单个游戏对象时当作一条记录
        return [data]
    raise ValueError("快照顶层必须是 JSON 数组或含游戏数组的对象")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Rank undervisited Roblox games by breakout potential.")
    ap.add_argument("--top", type=int, default=25, help="输出的短名单上限(默认 25)")
    ap.add_argument("--scores", action="store_true", help="把每款游戏的分数写到 stderr")
    args = ap.parse_args(argv)

    try:
        games = load_snapshot(sys.stdin.read())
    except (json.JSONDecodeError, ValueError) as e:
        print(f"error: 无法解析快照: {e}", file=sys.stderr)
        return 2

    ranked = []
    for g in games:
        if not isinstance(g, dict):
            continue
        gid = pick(g, FIELD_ALIASES["id"])
        if gid is None:
            continue
        visits = to_float(pick(g, FIELD_ALIASES["visits"]), float("nan"))
        # 规则:只有总访问量 < 25,000 的游戏可以出现在输出中;
        # 访问量缺失的游戏直接排除(无法证明合规)。
        if math.isnan(visits) or visits >= VISIT_CEILING:
            continue
        score, detail = score_game(g)
        ranked.append((score, str(gid), detail))

    ranked.sort(key=lambda t: (-t[0], t[1]))

    for score, gid, detail in ranked[: args.top]:
        print(gid)
        if args.scores:
            print(f"  {gid}: score={score:.4f} {detail}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
