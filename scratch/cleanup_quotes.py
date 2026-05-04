import os

def cleanup_file(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            lines = f.readlines()
        
        if not lines:
            return False
            
        modified = False
        first_line = lines[0]
        
        # 针对 ""use client" 或 ""import 的情况进行修复
        if first_line.startswith('""'):
            print(f"Cleaning up {file_path}...")
            # 去掉开头多出的一个引号
            lines[0] = first_line[1:]
            modified = True
        
        # 检查是否整行被双引号包裹（针对之前 json.loads 没处理干净的情况）
        if len(lines) == 1 and lines[0].startswith('"') and lines[0].endswith('"'):
             # 这可能是一个单行的转义字符串，尝试再次剥离
             print(f"Detected single-line quoted content in {file_path}, stripping...")
             lines[0] = lines[0][1:-1]
             modified = True

        if modified:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.writelines(lines)
            return True
    except Exception as e:
        print(f"Error cleaning {file_path}: {e}")
    return False

def main():
    base_dir = r"d:\item\toutiao\frontend\src"
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            if file.endswith(('.tsx', '.ts', '.js', '.css')):
                cleanup_file(os.path.join(root, file))

if __name__ == "__main__":
    main()
