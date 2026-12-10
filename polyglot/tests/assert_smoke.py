"""Check output of smoke.c; examples are independent of local user history."""
import re
import sys
from pathlib import Path

def read(file):
    out = {}
    for line in Path(file).read_text().splitlines():
        if line.startswith("["):
            key = line[1:-1]
            out[key] = []
        elif "\t" in line:
            rank, text, *comment = line.split("\t")
            out[key].append((text, comment[0] if comment else ""))
    return out

simp, trad = map(read, sys.argv[1:3])

def contains(table, query, text, comment="", maximum=12):
    assert (text, comment) in table[query][:maximum], (query, text, table[query][:maximum])

contains(simp, "vsgo", "中国", maximum=1)
contains(trad, "vsgo", "中國", maximum=1)
contains(simp, "vsgo{space}", "中国", maximum=1)
contains(simp, "ji", "我", "ㄨㄛˇ", maximum=5)
contains(simp, "ji", "机", maximum=8)
contains(simp, "go", "谁", "ㄕㄟˊ", maximum=4)
assert any(re.fullmatch(r"go[1-6]", comment) for _, comment in simp["go"][:5])
contains(simp, "ji3", "我", "ㄨㄛˇ", maximum=2)
contains(simp, "ji3", "挤", maximum=8)
contains(simp, "ji3", "几", maximum=8)
assert all(text != "机" for text, _ in simp["ji3"])
contains(simp, "ji=", "机", maximum=5)
contains(simp, "ji#", "意", "ji3", maximum=2)
assert all(text != "我" for text, _ in simp["ji#"])
contains(simp, "a87", "吗", "˙ㄇㄚ", maximum=2)
contains(simp, "vs=go", "中国", maximum=3)
for key, word in [("ma=", "妈"), ("ma6", "麻"), ("ma3", "马"), ("ma4", "骂"), ("ma7", "吗")]:
    contains(simp, key, word)
contains(simp, "nei%hou@", "你好", "nei5 hou2", maximum=1)
contains(simp, "zunggwok", "中国", "zung1 gwok3", maximum=1)
contains(trad, "zunggwok", "中國", "zung1 gwok3", maximum=1)
contains(simp, "gakushuu", "学習", maximum=8)
contains(simp, "denwa", "電話", maximum=8)
contains(simp, "benkyou", "勉強", maximum=8)
assert all(text != "电话" for text, _ in simp["denwa"][:8])
contains(simp, "hello", "hello", maximum=3)
print("PASS: parallel candidates, dedicated/shared tones, Japanese orthography, annotations, simplified/traditional output, Space commit")
