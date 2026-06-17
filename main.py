import asyncio
import importlib
import uvicorn
from fastapi import FastAPI, Request, Query
from fastapi.responses import JSONResponse

app = FastAPI(title="lxmusic-api", version="1.0.0")

# ---------- 纯内存缓存（替代 Redis）----------
CACHE = {}

def cache_get(key):
    return CACHE.get(key)

def cache_set(key, value, ttl=None):
    CACHE[key] = value

def cache_delete(key):
    CACHE.pop(key, None)

# ---------- 注入到 modules ----------
import types
patch = types.ModuleType("server.cache")
patch.cache = types.SimpleNamespace(get=cache_get, set=cache_set, delete=cache_delete)
patch.build_key = lambda m,k: f"{m}:{k}"
sys = __import__("sys")
sys.modules["server.cache"] = patch

# 简单的配置对象
class Config:
    def get(self, key, default=None):
        d = {
            "redis.key_prefix": "lx",
            "redis.host": "127.0.0.1", "redis.port": "6379",
            "redis.user": "", "redis.password": "", "redis.db": "0",
            "server.host": "0.0.0.0", "server.port": 9527,
            "modules.platform.tx.users": [],
            "modules.platform.kg.users": [],
        }
        return d.get(key, default)
import server.config as cfg
cfg.config = Config()

# ---------- 加载平台模块 ----------
import modules.url as url_mod
import modules.lyric as lyric_mod
import modules.info as info_mod

# ---------- API ----------
import json
@app.get("/api/music/search")
async def search(name: str, source: str, type: str = "song", page: int = 1, limit: int = 20):
    return JSONResponse({"success": False, "error": {"message": "Search requires platform account configuration"}}, status_code=501)

@app.get("/api/music/play/url")
async def play_url(source: str, songId: str = "", songmid: str = "", quality: str = "320k"):
    sid = songId or songmid
    try:
        result = await url_mod.getUrl(source, sid, quality)
        return JSONResponse({"success": True, "url": result.get("url", ""), "type": result.get("type", "")})
    except Exception as e:
        return JSONResponse({"success": False, "error": {"message": str(e)}})

@app.get("/api/music/lyric")
async def lyric(source: str, songId: str = "", songmid: str = ""):
    sid = songId or songmid
    try:
        result = await lyric_mod.getLyric(source, sid)
        return JSONResponse({"success": True, "lyric": result.get("lyric", ""), "tlyric": result.get("tlyric", "")})
    except Exception as e:
        return JSONResponse({"success": False, "error": {"message": str(e)}})

@app.get("/api/music/info")
async def info(source: str, songId: str = "", songmid: str = ""):
    sid = songId or songmid
    try:
        result = await info_mod.getSongInfo(source, sid)
        return JSONResponse({"success": True, "data": result})
    except Exception as e:
        return JSONResponse({"success": False, "error": {"message": str(e)}})

@app.get("/api/music/hotSearch")
async def hot_search(source: str):
    return JSONResponse({"success": False, "error": {"message": "Not implemented"}})

@app.get("/health")
async def health():
    return JSONResponse({"status": "ok"})

async def main():
    server = uvicorn.Server(uvicorn.Config(app, host="0.0.0.0", port=9527))
    await server.serve()

if __name__ == "__main__":
    asyncio.run(main())
