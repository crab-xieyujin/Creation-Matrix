import uvicorn
import sys
import os

# 确保能找到 toutiao_pipeline 包
sys.path.insert(0, os.path.join(os.getcwd(), "backend", "src"))

from toutiao_pipeline.runtime_utf8 import configure_utf8_runtime

configure_utf8_runtime()

if __name__ == "__main__":
    port = int(os.getenv("TOUTIAO_API_PORT", "8081"))
    uvicorn.run("toutiao_pipeline.api_server:app", host="0.0.0.0", port=port, reload=True)
