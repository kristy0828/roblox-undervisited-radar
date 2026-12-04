#!/usr/bin/env python3
"""生成 20 款游戏的测试快照:5 款真爆发、5 款单日 spike 假爆发、
5 款平稳冷门、3 款超 25,000 访问量(应被排除)、1 款下滑、1 款零访问。"""
import json

G = []


def add(gid, name, visits, fav, sess, days, daily):
    G.append({
        "id": gid, "name": name, "creator": "test-creator",
        "visits": visits, "favorites": fav,
        "avg_session_length": sess, "days_since_launch": days,
        "daily_visits": daily,
    })


# --- 真爆发:稳步爬升,无 spike,收藏率与会话时长都不错 ---
add("g_true1", "Sky Harbor Tycoon", 8200, 640, 14, 21,
    [60, 70, 80, 95, 110, 130, 150, 175, 200, 230, 260, 300, 340, 390])
add("g_true2", "Crystal Mine Simulator", 15400, 900, 11, 35,
    [120, 130, 125, 140, 150, 165, 180, 200, 215, 240, 260, 285, 310, 340])
add("g_true3", "Paper Plane Racing", 4900, 300, 9, 12,
    [20, 25, 30, 28, 35, 42, 48, 55, 62, 70, 78, 88, 96, 110])
add("g_true4", "Haunted Bakery", 21000, 1500, 16, 48,
    [200, 210, 220, 230, 250, 270, 290, 310, 330, 350, 380, 410, 440, 480])
add("g_true5", "Tiny Train Tycoon", 12000, 500, 8, 26,
    [80, 85, 90, 95, 100, 110, 118, 125, 135, 145, 155, 168, 180, 195])

# --- 假爆发:平时平稳,某一天单日 spike 撑起总量 ---
add("g_spike1", "Viral Dance Floor", 18000, 400, 6, 40,
    [90, 95, 88, 92, 90, 94, 91, 93, 90, 95, 92, 90, 2500, 95])
add("g_spike2", "Meme Pet Simulator", 9500, 200, 5, 60,
    [40, 42, 38, 41, 39, 40, 43, 41, 40, 42, 39, 41, 900, 40])
add("g_spike3", "One Day Wonder Obby", 22000, 300, 7, 30,
    [150, 148, 152, 150, 149, 151, 150, 148, 152, 150, 149, 151, 1800, 150])
add("g_spike4", "Flash Fame Tycoon", 7000, 150, 4, 90,
    [25, 26, 24, 25, 26, 25, 24, 26, 25, 24, 26, 25, 700, 25])
add("g_spike5", "Streamer Spike World", 16000, 600, 10, 25,
    [100, 105, 98, 102, 100, 104, 99, 103, 101, 100, 102, 99, 1200, 101])

# --- 平稳冷门:日访问量基本不变,无增长 ---
add("g_flat1", "Quiet Fishing Pond", 3000, 60, 5, 120, [15] * 14)
add("g_flat2", "Old Library Roleplay", 11000, 220, 6, 75,
    [45, 46, 44, 45, 46, 45, 44, 46, 45, 44, 45, 46, 45, 44])
add("g_flat3", "Empty Maze Classic", 6000, 90, 4, 200, [8] * 14)
add("g_flat4", "Sleepy Farmstead", 19000, 380, 7, 150, [70] * 14)
add("g_flat5", "Steady Puzzle House", 24000, 480, 6, 100,
    [110, 112, 108, 110, 111, 109, 110, 112, 108, 110, 111, 109, 110, 112])

# --- 超 25,000 访问量:即使增长再好也必须排除 ---
add("g_big1", "Already Famous Obby", 120000, 9000, 15, 20,
    [800, 900, 1000, 1100, 1200, 1350, 1500, 1700, 1900, 2100, 2400, 2700, 3000, 3400])
add("g_big2", "Big Breakout Sim", 45000, 3000, 12, 15,
    [400, 420, 450, 480, 520, 560, 600, 650, 700, 760, 820, 900, 980, 1060])
add("g_big3", "Just Over The Line", 26000, 1000, 10, 10,
    [150, 160, 175, 190, 210, 230, 255, 280, 310, 345, 380, 420, 460, 510])

# --- 下滑与零访问 ---
add("g_decl1", "Fading Trend Park", 14000, 280, 6, 80,
    [300, 290, 280, 270, 260, 250, 240, 230, 220, 210, 200, 190, 180, 170])
add("g_dead1", "Abandoned Lobby", 8000, 40, 3, 300, [0] * 14)

if __name__ == "__main__":
    print(json.dumps({"games": G}, ensure_ascii=False, indent=1))
