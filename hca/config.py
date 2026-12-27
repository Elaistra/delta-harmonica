"""配置 —— 新项目自己的设置文件，与旧程序完全不共享。

字段保持和旧程序相近，方便你把旧的 autoplay_app.json 抄过来；
但**不主动去读旧文件**，避免两个程序互相踩。
"""

from __future__ import annotations

import json
import sys
from itertools import count
from pathlib import Path

# 打包成 exe 后，曲库放在 exe 自己旁边（"曲库"）；
# 源码运行时保持原来的「项目旁的曲库」，老用户的配置不受影响。
FROZEN = bool(getattr(sys, "frozen", False))

DEFAULT: dict = {
    # 默认曲库：程序目录旁边的「曲库」文件夹。
    # ★ 用相对路径（按程序所在目录解析），不要写死某台机器的绝对路径 ——
    #   否则开源分发时会把私人目录结构带出去，别人拿到也指向无效位置。
    "lib_dir": "曲库" if FROZEN else "../曲库",
    "mapping": "web_harmonica",  # 用哪份键位映射（mapping/*.json）
    "engine": "own",             # own=自己的内核（重写中） / reference=旧内核（对照用）
    "rate": 1.0,                 # 速度倍率（内核支持 0.05~8.0，界面只放 0.5~2.0）
    "no_intro": False,
    "loop": False,
    "legato": True,              # 连奏防断音：按住满时值（只留 20ms 换指间隔）
    "countdown": 3.0,
    "hotkeys": True,
    "park_cursor": False,        # 发鼠标移调键前把光标挪开（原程序文档提过但没实现）
    "last_song": "",
    "favorites": [],             # 收藏夹（Soundpad 式）：[{name, songs:[曲名]}]
    "hotkey_map": [],            # 自定义热键：[{key: "Ctrl+Alt+J", song: "曲名.mid"}]
    # 播放控制热键（空串 = 未绑定）：toggle=暂停/继续 stop=停止 prev/next=换曲
    "control_keys": {"toggle": "Ctrl+Shift+-", "stop": "", "prev": "", "next": ""},
}

__all__ = ["DEFAULT", "load", "save"]

# 数值字段的合法范围（写得越界的直接夹回来，别让程序在启动时除零/崩溃）
_RANGE = {"rate": (0.05, 8.0), "countdown": (0.0, 60.0)}
_BOOL_KEYS = ("no_intro", "loop", "legato", "hotkeys", "park_cursor")
_STR_KEYS = ("lib_dir", "mapping", "engine", "last_song")
_LIST_KEYS = ("favorites", "hotkey_map")


def _coerce(cfg: dict) -> dict:
    """把配置里每个字段矫正成该有的类型。

    为什么必须做：hca.json 是可以手改的，也会被别的程序（或写盘被打断）写坏。
    老版本只校验"整体是不是 dict"，于是 "rate": "快" 会在 float() 处炸、
    "countdown": null 会在 TypeError 处炸 —— 而那两行都在 App.__init__ 里，
    对用户就是"双击没反应"。字段级别兜住，坏值退回默认值。
    """
    for k, (lo, hi) in _RANGE.items():
        try:
            v = float(cfg.get(k))
        except (TypeError, ValueError):
            v = float(DEFAULT[k])
        if v != v:                                    # NaN
            v = float(DEFAULT[k])
        cfg[k] = max(lo, min(hi, v))
    for k in _BOOL_KEYS:
        cfg[k] = bool(cfg.get(k, DEFAULT[k]))
    for k in _STR_KEYS:
        if not isinstance(cfg.get(k), str):
            cfg[k] = DEFAULT[k]
    for k in _LIST_KEYS:
        if not isinstance(cfg.get(k), list):
            cfg[k] = []
    ck = cfg.get("control_keys")
    if not isinstance(ck, dict):
        ck = {}
    cfg["control_keys"] = {k: str(ck.get(k) or "")
                           for k in DEFAULT["control_keys"]}
    return cfg


def _backup_invalid(path: Path, raw: bytes) -> None:
    # 用独占创建保留已有备份。写入失败时让调用方停止启动，避免关窗覆盖原件。
    for i in count():
        backup = path.with_name(path.name + (f".bad.{i}" if i else ".bad"))
        try:
            with backup.open("xb") as f:
                f.write(raw)
            return
        except FileExistsError:
            continue


def load(path: Path) -> dict:
    cfg = dict(DEFAULT)
    path = Path(path)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return _coerce(cfg)
    try:
        # 直接交给 json 识别 Windows 编辑器写入的 BOM。
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("配置顶层必须是对象")
    except (ValueError, RecursionError):
        _backup_invalid(path, raw)
        return _coerce(cfg)
    # "slots" 是已废弃的旧键，放行一次给 ui 的迁移逻辑读，迁移完会删掉
    cfg.update({k: v for k, v in data.items() if k in DEFAULT or k == "slots"})
    return _coerce(cfg)


def save(path: Path, cfg: dict) -> None:
    p = Path(path)
    text = json.dumps({**DEFAULT, **cfg},          # ★ cfg 里的键优先，且保留新键
                      ensure_ascii=False, indent=1)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass
    # ★ 先写临时文件再整体替换：直接 write_text 覆盖的话，写一半被断电/强杀打断
    #   就留下半截 JSON，下次启动读不出来（见 load 的后果）。
    tmp = p.with_name(p.name + ".tmp")
    try:
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(p)
        return
    except Exception:
        pass
    try:                                            # 某些环境不让 replace，退回直接写
        p.write_text(text, encoding="utf-8")
    except Exception:
        pass
