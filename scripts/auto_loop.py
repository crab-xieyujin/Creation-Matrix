import time
import subprocess
import sys
from pathlib import Path

def main():
    print("=== 智能自动化打工人 (Auto Worker) 已启动 ===", flush=True)
    
    # 确保我们在正确的目录下运行 (backend 目录下)
    backend_dir = Path(__file__).resolve().parent.parent / "backend"
    
    while True:
        try:
            print(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] 开始执行一轮配额查账...", flush=True)
            
            # 使用 subprocess 调用 toutiao-cli run-quota
            result = subprocess.run(
                [sys.executable, "-m", "toutiao_pipeline", "run-quota"], 
                cwd=str(backend_dir)
            )
            
            if result.returncode == 0:
                print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] 查账与发文流程正常结束。", flush=True)
            else:
                print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] 查账任务退出 (可能被防撞锁拦截，这是正常保护机制)。", flush=True)
                
            print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] 休息 1 小时后再次查账...", flush=True)
            
        except Exception as e:
            print(f"自动化轮询发生异常: {e}", flush=True)
            
        # 睡 1 小时 (3600秒)
        time.sleep(3600)

if __name__ == "__main__":
    main()
