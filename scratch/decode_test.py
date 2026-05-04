# -*- coding: utf-8 -*-
"""
测试乱码恢复逻辑：
乱码成因：UTF-8 中文 → 被当作 Latin-1/CP1252 读取 → 再保存为 UTF-8
恢复路径：乱码字符 → encode('latin-1') → decode('utf-8')
"""

# 从文件中提取几个乱码样本来测试
test_samples = [
    "鍒濆妯℃嫙鏁版嵁",
    "澧ㄦ煋闈掕。",
    "灏忕孩涔?",
    "鐭ヤ箮",
    "澶存潯",
    "鎯呮劅鎴愰暱",
    "鑷垜鎻愬崌",
    "娓╂殩娌绘剤",
    "缁嗚吇璧板績",
    "鏁呬簨",
    "閫夋嫨鍐欐墜",
    "绉戞妧鏁扮爜",
    "娣诲姞鍐欐墜",
    "鍏ㄩ儴骞冲彴",
]

# 尝试不同的编码组合
encodings_to_try = [
    ('latin-1', 'utf-8'),
    ('cp1252', 'utf-8'),
    ('iso-8859-1', 'utf-8'),
    ('latin-1', 'gbk'),
    ('cp1252', 'gbk'),
]

for enc_from, dec_to in encodings_to_try:
    print(f"\n=== Trying: encode('{enc_from}') → decode('{dec_to}') ===")
    for sample in test_samples[:5]:
        try:
            result = sample.encode(enc_from).decode(dec_to)
            print(f"  '{sample}' → '{result}'")
        except Exception as e:
            print(f"  '{sample}' → ERROR: {e}")
