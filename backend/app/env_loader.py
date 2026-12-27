"""零依赖自动加载 backend/.env 环境变量（不会覆盖系统已显式设置的变量）"""

import os
from pathlib import Path


def load_local_env() -> str:
    """尝试按优先级加载 backend/.env 或项目根目录 .env，返回实际加载的路径（未找到返回空串）"""
    backend_dir = Path(__file__).resolve().parent.parent
    candidates = [backend_dir / ".env", backend_dir.parent / ".env"]
    for env_path in candidates:
        if not env_path.is_file():
            continue
        try:
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip()
                if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
                    val = val[1:-1]
                if key and key not in os.environ:
                    os.environ[key] = val
            return str(env_path)
        except Exception:
            continue
    return ""
