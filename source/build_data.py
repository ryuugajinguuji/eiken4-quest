import json, sys, collections, os
base = os.path.dirname(os.path.abspath(__file__))
src, out = os.path.join(base, "src"), os.path.join(base, "dist")
os.makedirs(out, exist_ok=True)

# words
words, seen = [], set()
for ln in open(os.path.join(src, "words.txt"), encoding="utf-8"):
    ln = ln.strip()
    if not ln or ln.startswith("#"): continue
    p = ln.split("|")
    assert len(p) == 3, ln
    en, ja, pos = p
    assert pos in "nvadpx", ln
    key = en + "|" + pos
    assert key not in seen, "dup " + key
    seen.add(key)
    words.append([en, ja, pos])
ex = {}
for fn in ("ex_a.txt", "ex_b.txt"):
    for ln in open(os.path.join(src, fn), encoding="utf-8"):
        ln = ln.strip()
        if not ln or ln.startswith("#"): continue
        p = ln.split("|"); assert len(p) == 4, ln
        k = p[0] + "|" + p[1]; assert k not in ex, "dup ex " + k
        assert p[2].count("[") == 1 and p[2].count("]") == 1 and p[2].index("[") < p[2].index("]"), ln
        ex[k] = (p[2], p[3])
miss = [w[0] + "|" + w[2] for w in words if w[0] + "|" + w[2] not in ex]
extra = [k for k in ex if k not in seen]
assert not miss and not extra, (miss[:20], extra[:20])
for w in words: w.extend(ex[w[0] + "|" + w[2]])
import re
def nz(t): return re.sub(r"[.?!]+$", "", t.replace("~", "")).strip().lower()
elig = [w for w in words if nz(re.search(r"\[(.+?)\]", w[3]).group(1)) == nz(w[0])]
print("examples ok; fill-eligible", len(elig), collections.Counter(w[2] for w in elig))
print("words", len(words), collections.Counter(w[2] for w in words))

# stages（熟語クエスト）
stages = []
for ln in open(os.path.join(src, "stages.txt"), encoding="utf-8"):
    ln = ln.strip()
    if not ln or ln.startswith("#"): continue
    name, ids = ln.split("|"); ids = ids.split(";")
    assert name and len(ids) == 10, ln
    stages.append([name, ids])
used, idioms = [i for s in stages for i in s[1]], [w[0] for w in words if w[2] == "p"]
assert len(stages) == 18 and sorted(used) == sorted(idioms), (len(stages), set(used) ^ set(idioms))
print("stages", len(stages), "idioms", len(used))
json.dump(stages, open(os.path.join(out, "stages.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

# listening
items, part = [], None
for ln in open(os.path.join(src, "listening.txt"), encoding="utf-8"):
    ln = ln.rstrip("\n")
    if not ln.strip(): continue
    if ln.startswith("#P"): part = int(ln[2]); continue
    if ln.startswith("#"): continue
    p = ln.split("|")
    if part == 1:
        assert len(p) == 4, ln
        scene, lines, ch, hint = p; q = None
    else:
        assert len(p) == 5, ln
        scene, lines, q, ch, hint = p
    L = []
    for s in lines.split("//"):
        sp, t = s.split(":", 1)
        assert sp in ("m", "f"), ln
        L.append([sp, t.strip()])
    ch = [c.strip() for c in ch.split(";")]
    assert len(ch) == (3 if part == 1 else 4), ln
    assert len(set(ch)) == len(ch), ln
    if part == 3: assert len(L) == 1
    items.append({"p": part, "s": scene, "l": L, "q": q, "c": ch, "h": hint})
cnt = collections.Counter(i["p"] for i in items)
print("listening", len(items), cnt)
for i, it in enumerate(items): it["id"] = "L%03d" % (i + 1)
json.dump(words, open(os.path.join(out, "words.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
json.dump(items, open(os.path.join(out, "listening.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print({f: os.path.getsize(os.path.join(out, f)) for f in os.listdir(out)})
