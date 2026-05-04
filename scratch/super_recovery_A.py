import json
import os
from datetime import datetime

# 目标时间：北京时间 2026-05-03 18:58:00 -> UTC 10:58:00
TARGET_TIME_UTC = "2026-05-03T10:58:00Z"
BRAIN_ROOT = r"C:\Users\YJ\.gemini\antigravity\brain"
OUTPUT_ROOT = r"d:\item\toutiao_restored_A_1858"

# 今天涉及的所有会话 ID (按大致时序排列)
CONV_IDS = [
    "18c4c08f-21ce-42c7-bdbd-0ef3f1b8ede8", # 03:09
    "42d78691-73d9-40ad-b973-097f33f51537", # 16:53
    "7a17dc95-b7ca-474b-9223-9a554e28d827", # 17:12
    "3e58e4e9-f0d9-4efa-a33f-a63f191e7d67", # 17:39
    "85038b53-6e13-48f1-8cc4-a3ba5ced9ae6"  # 20:48 (我们只取到 10:58Z)
]

if not os.path.exists(OUTPUT_ROOT):
    os.makedirs(OUTPUT_ROOT)

files_content = {} # NormalizedPath: content

def normalize_path(p):
    p = p.replace('\\\\', '\\').replace('"', '').strip()
    # 统一转换成相对于项目根目录的路径
    p = p.lower()
    if 'd:\\item\\toutiao\\' in p:
        p = p.split('d:\\item\\toutiao\\')[-1]
    return p

print(f"Plan A: Starting super recovery up to {TARGET_TIME_UTC}...")

for conv_id in CONV_IDS:
    log_path = os.path.join(BRAIN_ROOT, conv_id, ".system_generated", "logs", "overview.txt")
    if not os.path.exists(log_path):
        print(f"Skipping missing log: {conv_id}")
        continue
    
    print(f"Processing session: {conv_id}...")
    with open(log_path, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                data = json.loads(line)
                ts = data.get('created_at', '')
                if not ts: continue
                if ts > TARGET_TIME_UTC:
                    continue
                
                if data.get('source') == 'MODEL' and 'tool_calls' in data:
                    for call in data['tool_calls']:
                        name = call['name']
                        args = call.get('args', {})
                        path = normalize_path(args.get('TargetFile', ''))
                        if not path: continue
                        
                        if name == 'write_to_file':
                            files_content[path] = args.get('CodeContent', '')
                        elif name == 'replace_file_content':
                            target = args.get('TargetContent', '')
                            replacement = args.get('ReplacementContent', '')
                            if path in files_content:
                                files_content[path] = files_content[path].replace(target, replacement)
                        elif name == 'multi_replace_file_content':
                            chunks = args.get('ReplacementChunks', [])
                            if path in files_content:
                                for chunk in chunks:
                                    target = chunk.get('TargetContent', '')
                                    replacement = chunk.get('ReplacementContent', '')
                                    files_content[path] = files_content[path].replace(target, replacement)
            except:
                continue

print(f"Super recovery complete. Reconstructed {len(files_content)} files.")

for rel_path, content in files_content.items():
    # 过滤掉恢复到 brain 目录或其他无关路径的文件
    if rel_path.startswith('c:') or rel_path.startswith('brain'):
        continue
        
    full_path = os.path.join(OUTPUT_ROOT, rel_path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Restored: {rel_path}")

print(f"\nVictory! Project restored to {OUTPUT_ROOT}")
