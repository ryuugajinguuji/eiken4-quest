"""アプリの確認。ビルドのあとに python source/test_app.py [テスト名の一部] で動かす。
値が空の source/site/config.js で動かすので、本番の Firestore には書かない。"""
import json, os, sys, traceback
from playwright.sync_api import sync_playwright

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "site")
URL = "http://localhost/index.html"  # サーバーは要らない。下の route が site/ の中身を返す


def serve(route):
    name = route.request.url.split("?")[0].removeprefix("http://localhost/")
    path = os.path.join(SITE, name)
    if not os.path.isfile(path):
        return route.fulfill(status=404)
    if name != "index.html":
        return route.fulfill(path=path)
    # アプリの変数はブロックの中なので、テストのときだけ外から読めるようにする
    html = open(path, encoding="utf-8").read()
    i = html.rindex("renderHome();\n")
    route.fulfill(content_type="text/html; charset=utf-8", body=html[:i] + "window.T = s => eval(s);\n" + html[i:])


def open_app(browser, record=None, **ctx):
    """記録（JSON文字列）を入れてアプリを開く。T(式) でアプリの中の値を読む。エラーは errors に集める"""
    c = browser.new_context(service_workers="block", **ctx)
    c.route("http://localhost/**", serve)
    c.route("https://firestore.googleapis.com/**", lambda r: r.abort())
    if record:
        c.add_init_script("if (!localStorage['eiken4quest.v1']) localStorage['eiken4quest.v1'] = %s;" % json.dumps(record))
    p = c.new_page()
    p.errors = []
    p.on("pageerror", lambda e: p.errors.append(str(e)))
    p.on("console", lambda m: p.errors.append(m.text) if m.type == "error" else None)
    p.goto(URL)
    p.T = lambda js: p.evaluate("s => T(s)", js)
    assert p.T("BK.on") is False, "config.js に値が入っている。本番に書くので止める"
    return p


def test_data_counts(b):
    p = open_app(b)
    assert p.T("WORDS.length") == 956
    assert p.T("WORDS.filter(w => w[2] === 'p').length") == 180
    assert p.T("STAGES.length") == 18
    assert p.T("STAGES.every(s => s.t && s.ids.length === 10)")
    assert p.T("new Set(STAGES.flatMap(s => s.ids).filter(i => WORDS[i] && WORDS[i][2] === 'p')).size") == 180


def test_choices_have_one_answer(b):
    p = open_app(b)
    bad = p.T("""(() => {
      const bad = new Set(), share = (of, i, j) => (of[nz(WORDS[i][0])] || []).some(g => (of[nz(WORDS[j][0])] || []).includes(g));
      WORDS.forEach((w, i) => { if (w[2] !== 'p') return;
        for (let n = 0; n < 100; n++) {
          { const o = options(i);
            if (o.length !== 4 || !o.includes(i)) bad.add('数 ' + w[0]);
            o.forEach(j => { if (j !== i && (WORDS[j][1] === w[1] || share(sameOf, i, j))) bad.add('4択 ' + w[0] + ' / ' + WORDS[j][0]); }); }
          if (FILLS.includes(i)) { const o = fopts(i);
            if (o.length !== 4 || !o.includes(i)) bad.add('数 ' + w[0]);
            o.forEach(j => { if (j !== i && share(synOf, i, j)) bad.add('穴うめ ' + w[0] + ' / ' + WORDS[j][0]); }); }
        } });
      return [...bad]; })()""")
    assert not bad, bad[:20]


def test_same_translation_is_never_a_choice(b):
    """単語もふくめて、日本語 → 英語で正解が2つにならない"""
    p = open_app(b)
    bad = p.T("""(() => { const c = {}; WORDS.forEach(w => c[w[1] + w[2]] = (c[w[1] + w[2]] || 0) + 1);
      const bad = new Set(); WORDS.forEach((w, i) => { if (c[w[1] + w[2]] < 2) return;
        for (let n = 0; n < 300; n++) options(i).forEach(j => { if (j !== i && WORDS[j][1] === w[1]) bad.add(w[0] + ' / ' + WORDS[j][0]); }); });
      return [...bad]; })()""")
    assert not bad, bad[:20]


def test_split_idioms_not_in_fill_and_read_cleanly(b):
    p = open_app(b)
    assert p.T("['not ~ at all', 'as ~ as ...'].map(t => WORDS.findIndex(w => w[0] === t)).every(i => i >= 0 && !FILLS.includes(i))")
    assert p.T("WORDS.filter(w => /[~～]|\\.\\.\\./.test(clean(w[0]))).map(w => w[0])") == []
    assert p.T("clean('enjoy ~ing')") == "enjoy doing"


if __name__ == "__main__":
    pick = sys.argv[1] if len(sys.argv) > 1 else ""
    fail = 0
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for name, fn in [(n, f) for n, f in list(globals().items()) if n.startswith("test_") and pick in n]:
            try:
                fn(br); print("PASS", name)
            except Exception as e:
                fail += 1; print("FAIL", name, "-", str(e)[:600] or traceback.format_exc(limit=1))
        br.close()
    sys.exit(1 if fail else 0)
