import os
import json

def fix_file(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8-sig') as f:
            content = f.read().strip()
        
        if content.startswith('"') and content.endswith('"'):
            print(f"Fixing (Quoted) {file_path}...")
            real_code = json.loads(content)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(real_code)
            return True
        elif '\\n' in content:
            print(f"Fixing (Escaped) {file_path}...")
            # 使用 unicode_escape 解码字面量转义
            try:
                real_code = content.encode('utf-8').decode('unicode_escape')
                # 再次检查是否有首尾多余的引号（解码后可能出现）
                if real_code.startswith('"') and real_code.endswith('"'):
                    real_code = real_code[1:-1]
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(real_code)
                return True
            except Exception as e:
                print(f"Failed to decode unicode_escape for {file_path}: {e}")
    except Exception as e:
        print(f"Error fixing {file_path}: {e}")
    return False

def main():
    base_dir = r"d:\item\toutiao\frontend\src"
    for root, dirs, files in os.walk(base_dir):
        for file in files:
            if file.endswith(('.tsx', '.ts', '.js', '.css', '.json')):
                fix_file(os.path.join(root, file))

if __name__ == "__main__":
    main()
