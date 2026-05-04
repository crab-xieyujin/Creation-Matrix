import os, glob

def fix_file(path):
    with open(path, 'rb') as f:
        raw = f.read()
    
    # Current file is UTF-8 with garbled Chinese (PowerShell read UTF-8 as GBK, wrote back as UTF-8)
    # Recovery: UTF-8 decode -> encode as gb18030 (to get original UTF-8 bytes) -> decode as UTF-8
    try:
        garbled_text = raw.decode('utf-8')
        original_bytes = garbled_text.encode('gb18030')
        fixed_text = original_bytes.decode('utf-8')
        
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(fixed_text)
        print(f"OK: {path}")
        return True
    except Exception as e:
        print(f"FAIL: {path} - {e}")
        return False

# Test on layout.tsx first
fix_file('frontend/src/app/layout.tsx')
