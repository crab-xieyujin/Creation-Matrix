# -*- coding: utf-8 -*-
"""
文件级编码恢复：直接在Python源码中嵌入乱码字符串，
避免终端编码干扰，尝试各种编码恢复路径。
"""

# 嵌入若干乱码样本
samples = [
    "鍒濆妯℃嫙鏁版嵁",
    "澧ㄦ煋闈掕。",
    "姹熸箹绗斿",
    "鏄熸渤婕父鑰?",
    "绉戞妧灏忚揪浜?",
    "灏忕孩涔?",
    "鐭ヤ箮",
    "澶存潯",
    "鎯呮劅鎴愰暱",
    "鑷垜鎻愬崌",
    "娓╂殩娌绘剤",
    "缁嗚吇璧板績",
    "鏁呬簨",
    "鏁ｆ枃",
    "涔﹁瘎",
    "閫夋嫨鍐欐墜",
    "娣诲姞鍐欐墜",
    "鍏ㄩ儴骞冲彴",
    "鍏ㄩ儴鏂瑰悜",
    "绉戞妧鏁扮爜",
    "鎼滅储鍐欐墜鍚嶇О鎴栧叧閿瘝",
    "韬唤",
    "鑳藉姏",
    "鎶€鑳?",
    "鍐欐墜濮撳悕",
    "鍒涗綔鏂瑰悜",
    "鍐欎綔椋庢牸",
    "鍐欐墜浜鸿绠€浠?",
]

# 尝试所有可能的编码恢复路径
encoding_pairs = [
    ('gbk', 'utf-8'),
    ('gb2312', 'utf-8'),
    ('gb18030', 'utf-8'),
    ('big5', 'utf-8'),
    ('euc-kr', 'utf-8'),
    ('euc-jp', 'utf-8'),
    ('shift_jis', 'utf-8'),
    ('cp936', 'utf-8'),
    ('cp950', 'utf-8'),
    ('utf-8', 'gbk'),
    ('utf-8', 'gb18030'),
]

results = {}

for enc_name, dec_name in encoding_pairs:
    success_count = 0
    pair_results = []
    for sample in samples:
        try:
            recovered = sample.encode(enc_name).decode(dec_name)
            pair_results.append((sample, recovered, True))
            success_count += 1
        except Exception as e:
            pair_results.append((sample, str(e), False))
    
    results[(enc_name, dec_name)] = (success_count, pair_results)

# 输出结果，按成功率排序
with open(r'd:\item\toutiao\scratch\recovery_results.txt', 'w', encoding='utf-8') as f:
    for (enc, dec), (count, pairs) in sorted(results.items(), key=lambda x: -x[1][0]):
        f.write(f"\n{'='*60}\n")
        f.write(f"编码路径: encode('{enc}') → decode('{dec}') | 成功: {count}/{len(samples)}\n")
        f.write(f"{'='*60}\n")
        for orig, result, ok in pairs:
            status = "✓" if ok else "✗"
            f.write(f"  {status} '{orig}' → '{result}'\n")
    
    f.write("\n\nDone.\n")

print("Results written to recovery_results.txt")

# 同时打印最佳结果到控制台
best = max(results.items(), key=lambda x: x[1][0])
(enc, dec), (count, pairs) = best
print(f"\nBest: encode('{enc}') → decode('{dec}') | Success: {count}/{len(samples)}")
for orig, result, ok in pairs[:10]:
    if ok:
        print(f"  '{orig}' → '{result}'")
