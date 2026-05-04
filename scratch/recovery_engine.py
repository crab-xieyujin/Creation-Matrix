import json
import os
import re

log_path = r"C:\Users\YJ\.gemini\antigravity\brain\85038b53-6e13-48f1-8cc4-a3ba5ced9ae6\.system_generated\logs\overview.txt"
target_time = "2026-05-03T10:58:00Z"
output_root = r"d:\item\toutiao_restored_1858"

if not os.path.exists(output_root):
    os.makedirs(output_root)

files_content = {} # NormalizedPath: content

def normalize_path(p):
    p = p.replace('\\\\', '\\').replace('"', '').strip()
    if p.startswith('d:\\item\\toutiao\\'):
        return p[len('d:\\item\\toutiao\\'):].lower()
    return p.lower()

print(f"Starting recovery up to {target_time}...")

with open(log_path, 'r', encoding='utf-8') as f:
    for line in f:
        try:
            data = json.loads(line)
            ts = data.get('created_at', '')
            if not ts: continue
            if ts > target_time:
                continue
            
            # Track content from MODEL's write/replace calls
            if data.get('source') == 'MODEL' and 'tool_calls' in data:
                for call in data['tool_calls']:
                    name = call['name']
                    args = call.get('args', {})
                    if name == 'write_to_file':
                        path = normalize_path(args.get('TargetFile', ''))
                        content = args.get('CodeContent', '')
                        if path:
                            files_content[path] = content
                    elif name == 'replace_file_content':
                        # Simplification: if we have the content, replace.
                        # Usually in a restructure, we write_to_file more often.
                        path = normalize_path(args.get('TargetFile', ''))
                        target = args.get('TargetContent', '')
                        replacement = args.get('ReplacementContent', '')
                        if path in files_content:
                            files_content[path] = files_content[path].replace(target, replacement)
                    elif name == 'multi_replace_file_content':
                        path = normalize_path(args.get('TargetFile', ''))
                        chunks = args.get('ReplacementChunks', [])
                        if path in files_content:
                            for chunk in chunks:
                                target = chunk.get('TargetContent', '')
                                replacement = chunk.get('ReplacementContent', '')
                                files_content[path] = files_content[path].replace(target, replacement)

            # Also track content from tool_outputs (view_file) to get baseline for old files
            if data.get('source') == 'TOOL' and data.get('type') == 'TOOL_RESPONSE' and data.get('tool_name') == 'view_file':
                # This is harder as the output might be truncated or partial, 
                # but for full file reads it's useful.
                pass 
        except Exception as e:
            continue

print(f"Extraction complete. Found {len(files_content)} files.")

for rel_path, content in files_content.items():
    full_path = os.path.join(output_root, rel_path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"Restored: {rel_path}")

print("\nDone! Recovery complete.")
