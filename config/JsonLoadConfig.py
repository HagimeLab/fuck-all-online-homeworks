import json
import os
from pathlib import Path
from typing import Dict, Any

# 定位项目根 config.json
def get_project_root() -> Path:
    p = Path(__file__).resolve()
    for i in range(1, 4):
        root = p.parents[i - 1]
        if (root / "config.json").exists():
            return root
    return p.parents[1]

# 最近一次加载 config.json 失败的原因（JSON 格式错误会带行列号）；读取成功或文件不存在时为 None
CONFIG_ERROR = None

# 加载完整配置 JSON
def load_config() -> Dict[str, Any]:
    global CONFIG_ERROR
    root = get_project_root()
    cfg_path = root / "config.json"
    CONFIG_ERROR = None
    try:
        with cfg_path.open("r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as e:
        CONFIG_ERROR = f"config.json 格式有错（第 {e.lineno} 行第 {e.colno} 列附近：{e.msg}），请修正 JSON 写法后再运行"
        return {}
    except Exception as e:
        CONFIG_ERROR = f"config.json 读取失败（{cfg_path}）：{e}"
        return {}
    if not isinstance(data, dict):
        CONFIG_ERROR = "config.json 格式有错：顶层必须是一个 JSON 对象（{ ... }）"
        return {}
    return data

# 读取项目配置 JSON
cfg = load_config()

# 读取 llm.deepseek 配置
def get_llm_deepseek_config() -> Dict[str, Any]:
    # 配置文件本身读坏时，别把原因吞掉再报「没填密钥」；已用环境变量提供密钥时照常放行
    if CONFIG_ERROR and not os.getenv("DEEPSEEK_API_KEY"):
        raise RuntimeError(CONFIG_ERROR)
    d = (cfg.get("llm") or {}).get("deepseek") or {}
    api_key = os.getenv("DEEPSEEK_API_KEY") or (d.get("api_key") or "").strip()
    return {
        "api_key": api_key,
        "base_url": d.get("base_url") or "https://api.deepseek.com",
        "model": d.get("model") or "deepseek-chat",
    }

# 读取 web_config 配置（目录名），并提供路径解析
def get_web_config() -> Dict[str, Any]:
    w = cfg.get("web_config", {})
    driver_dir = (w.get("driver_path") or "edgedriver_win64").strip() or "edgedriver_win64"
    cookie_rel = (w.get("cookie_path") or "edgedriver_win64/cookies.json").strip() or "edgedriver_win64/cookies.json"
    return {
        "driver_path": driver_dir,
        "cookie_path": cookie_rel,
    }

# 解析绝对路径（驱动与 Cookie）
def resolve_driver_exe_path() -> str:
    root = get_project_root()
    web = get_web_config()
    exe = root / "tools" / web["driver_path"] / "msedgedriver.exe"
    if exe.exists():
        return str(exe)
    # 回退默认路径
    fallback = root / "tools" / "edgedriver_win64" / "msedgedriver.exe"
    if fallback.exists():
        return str(fallback)
    # 最后回退项目根目录
    return str(root / "msedgedriver.exe")


def resolve_cookie_file_path() -> str:
    root = get_project_root()
    web = get_web_config()
    # 固定统一到 tools 目录下
    cookie = root / "tools" / web["cookie_path"].replace("\\", "/")
    return str(cookie)