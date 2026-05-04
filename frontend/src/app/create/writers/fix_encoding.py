import sys

path = 'page.tsx'
with open(path, 'r', encoding='utf-8', errors='ignore') as f:
    lines = f.readlines()

# Line 379 is index 378
lines[378] = '                label="技能 (Skills)"\n'
# Line 383 is index 382
lines[382] = '            {/* 右侧内容区 */}\n'

with open(path, 'w', encoding='utf-8') as f:
    f.writelines(lines)
