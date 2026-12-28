"""アプリの確認。ビルドのあとに python source/test_app.py [テスト名の一部] で動かす。
値が空の source/site/config.js で動かすので、本番の Firestore には書かない。"""
import json, os, sys, traceback
from concurrent.futures import ProcessPoolExecutor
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


def open_app(browser, record=None, fonts=False, **ctx):
    """記録（JSON文字列）を入れてアプリを開く。T(式) でアプリの中の値を読む。エラーは errors に集める"""
    c = browser.new_context(service_workers="block", **ctx)
    c.route("http://localhost/**", serve)
    c.route("https://firestore.googleapis.com/**", lambda r: r.abort())
    if not fonts:  # はみ出しを見るテストだけ、本物のWebフォントを読む
        c.route("https://fonts.googleapis.com/**", lambda r: r.fulfill(content_type="text/css", body=""))
    if record:
        c.add_init_script("if (!localStorage['eiken4quest.v1']) localStorage['eiken4quest.v1'] = %s;" % json.dumps(record))
    c.set_default_timeout(10000)  # お知らせ（トースト）がボタンに重なる数秒を待てる長さ
    p = c.new_page()
    p.errors = []
    p.on("pageerror", lambda e: p.errors.append(str(e)))
    p.on("console", lambda m: p.errors.append(m.text) if m.type == "error" else None)
    p.goto(URL, wait_until="domcontentloaded")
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


def test_look_alike_pairs_are_never_choices(b):
    """SAME の表に入れ忘れると気づけないので、まぎらわしい組は名指しで確かめる"""
    p = open_app(b)
    pairs = [["Shall I ~?", "Shall we ~?"], ["You're welcome.", "No problem."], ["have fun", "enjoy ~ing"], ["get to ~", "arrive at ~"], ["go back", "come back"], ["a lot of ~", "lots of ~"]]
    bad = p.T("""(() => { const at = t => WORDS.findIndex(w => w[0] === t && w[2] === 'p'), bad = [];
      for (const [a, c] of %s) for (const [q, x] of [[at(a), at(c)], [at(c), at(a)]])
        if (q < 0 || Array.from({length: 1500}, () => options(q)).some(o => o.includes(x))) bad.push(a + ' / ' + c);
      return bad; })()""" % json.dumps(pairs))
    assert not bad, bad


def test_fill_never_offers_swappable_idioms(b):
    """日本語訳を消しても、入れかえて文が成り立つ熟語が並ばない"""
    p = open_app(b)
    pairs = [["sit down", "go to bed"], ["make a mistake", "take a picture"], ["come from ~", "travel to ~"], ["travel to ~", "talk about ~"], ["catch a cold", "have a fever"]]
    bad = p.T("""(() => { const at = t => WORDS.findIndex(w => w[0] === t && w[2] === 'p');
      return %s.filter(([q, x]) => at(x) < 0 || Array.from({length: 1500}, () => fopts(at(q))).some(o => o.includes(at(x)))).map(x => x.join(' / ')); })()""" % json.dumps(pairs))
    assert not bad, bad


def test_as_as_is_not_mixed_with_greetings(b):
    p = open_app(b)
    assert p.T("""(() => { const a = WORDS.findIndex(w => w[0] === 'as ~ as ...'), y = WORDS.findIndex(w => w[0] === "You're welcome."), n = Array.from({length: 300});
      return n.every(() => !options(y).includes(a)) && n.every(() => !options(a).some(j => /[a-z]\\.$/.test(WORDS[j][0]))); })()""")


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


SIZES = {"phone": (390, 844), "ipad": (820, 1180), "ipad-yoko": (1180, 820)}
OLD = {"xp": 7777, "best": 3, "days": {"2026-12-10": {"w": 10, "wc": 8, "l": 10, "lc": 7, "m": 1}}, "badges": {"first": 1},
       "w": {"father|n": [3, 1, 1], "look at ~|p": [2, 0, 1], "get up|p": [0, 2, 0], "go|v": [1, 0, 1], "big|a": [4, 0, 1]}}


def fits(p, where):
    assert p.evaluate("document.documentElement.scrollWidth <= innerWidth"), "横にはみ出し: " + where


def answer(p, ok=True):
    """4択に1問答えて次へ"""
    k = p.T("WS.opts.indexOf(WS.list[WS.i])")
    p.locator("#wOpts .op").nth(k if ok else (k + 1) % 4).click()
    p.click("#wNextBtn")


def open_stage(p, k=0):
    p.click(".modes [data-act=ilist]")
    p.locator(".iqs").nth(k).click()


def buttons(p, view):
    return [t for t in p.locator(f"#{view} .row .btn:visible").all_inner_texts()]


def stage_clear_flow(b, name):
    w, h = SIZES[name]
    p = open_app(b, fonts=True, viewport={"width": w, "height": h})
    p.evaluate("document.fonts.ready.then(() => 1)")
    assert "0 / 180" in p.inner_text(".modes [data-act=ilist]"); fits(p, name + " ホーム")
    p.click(".modes [data-act=ilist]"); fits(p, name + " 一覧")
    assert p.locator(".iqs").count() == 18
    p.click(".iqnx"); fits(p, name + " ステージ")
    assert "ステージ1" in p.inner_text("#v-istage h1") and p.locator("#v-istage .zl li").count() == 10
    p.click("[data-act=icard]")
    for i in range(10):
        p.click("#aCover"); fits(p, name + " カード"); p.click("[data-act=judge][data-v='1']")
    assert p.inner_text("#wrS") == "10" and "クリア" not in p.inner_text("#wrMsg")
    p.get_by_role("button", name="ステージへもどる").click()
    p.click("[data-act=itest]")
    for i in range(10):
        fits(p, name + " テスト"); answer(p)
    assert "ステージ1 クリア！" in p.inner_text("#wrMsg"), p.inner_text("#wrMsg"); fits(p, name + " 結果")
    p.get_by_role("button", name="ステージへもどる").click()
    assert "10 / 10" in p.inner_text("#v-istage .iqn")
    p.click("#v-istage [data-act=ilist]")
    assert p.locator(".iqs .no").first.inner_text() == "★" and "毎日のくらし" in p.inner_text(".iqnx")
    assert p.errors == [], p.errors


def test_stage_clear_phone(b): stage_clear_flow(b, "phone")
def test_stage_clear_ipad(b): stage_clear_flow(b, "ipad")
def test_stage_clear_ipad_yoko(b): stage_clear_flow(b, "ipad-yoko")


def test_again_and_wrong_only_stay_in_stage(b):
    p = open_app(b); open_stage(p, 4); p.click("[data-act=itest]")
    ids = sorted(p.T("STAGES[4].ids"))
    assert sorted(p.T("WS.list")) == ids and p.T("WS.dir + WS.mode") == "jequiz"
    for i in range(10): answer(p, i > 1)
    assert buttons(p, "v-wres") == ["もう一度", "まちがえた熟語だけ", "ステージへもどる", "ガチャへ"], buttons(p, "v-wres")
    p.click("#wwrongBtn")
    assert p.T("WS.list.length") == 2 and p.T("WS.mode") == "quiz"
    for i in range(2): answer(p)
    p.click("#v-wres [data-act=wagain]")
    assert sorted(p.T("WS.list")) == ids
    assert p.errors == [], p.errors


def test_stage_does_not_change_training_settings(b):
    p = open_app(b); open_stage(p); p.click("[data-act=itest]")
    for i in range(10): answer(p)
    p.click(".logo"); p.click(".modes [data-act=wsetup]")
    assert p.locator("[data-act=wmode][data-v=card]").get_attribute("aria-pressed") == "true"
    assert p.locator("[data-act=dir][data-v=ej]").get_attribute("aria-pressed") == "true"
    assert p.T("S.set.wmode") == "card"
    p.click("[data-act=wstart]")
    for i in range(10): p.click("#aCover"); p.click("[data-act=judge][data-v='0']")
    assert buttons(p, "v-wres") == ["もう10問", "まちがえた単語をもう一度", "ガチャへ", "ホームへ"], buttons(p, "v-wres")


def test_quit_returns_to_stage_and_keeps_answers(b):
    p = open_app(b); open_stage(p, 2); p.click("[data-act=itest]"); answer(p)
    p.click("#v-wplay [data-act=quit]"); p.click("#mYes")
    assert p.is_visible("#v-istage") and "ステージ3" in p.inner_text("#v-istage h1")
    assert p.T("Object.keys(S.w).length") == 1
    p.click(".logo"); p.click(".modes [data-act=fsetup]"); p.click("[data-act=fstart]")
    p.click("#v-fplay [data-act=quit]"); p.click("#mYes")
    assert p.is_visible("#v-home")


def test_review_only_wrong_idioms(b):
    p = open_app(b); p.click(".modes [data-act=ilist]")
    assert p.is_disabled("[data-act=ireview]")
    p.locator(".iqs").first.click(); p.click("[data-act=itest]"); wrong = p.T("WS.list[0]"); answer(p, False)
    p.click("#v-wplay [data-act=quit]"); p.click("#mYes"); p.click("#v-istage [data-act=ilist]")
    p.click("[data-act=ireview]")
    assert p.T("WS.list") == [wrong] and p.T("WS.mode") == "quiz"
    answer(p)
    assert "ステージ一覧へ" in buttons(p, "v-wres")
    assert buttons(p, "v-wres") == ["ステージ一覧へ", "ガチャへ"]  # もう間違いは無いので「もう一度」は出ない
    p.get_by_role("button", name="ステージ一覧へ").click(); assert p.is_disabled("[data-act=ireview]")
    assert p.errors == [], p.errors


def test_idiom_fill(b):
    p = open_app(b); p.click(".modes [data-act=ilist]"); p.click("[data-act=ifill]")
    idioms = "FS.list.length === 10 && FS.list.every(i => WORDS[i][2] === 'p')"
    assert p.is_visible("#v-fplay") and p.T(idioms)
    p.click("#v-fplay [data-act=quit]"); p.click("#mYes"); assert p.is_visible("#v-ilist")
    p.click("[data-act=ifill]")
    for i in range(10): p.locator("#fCh .ch").nth(p.T("FS.opts.indexOf(FS.list[FS.i])")).click(); p.click("#fNextBtn")
    assert buttons(p, "v-fres") == ["もう10問", "ステージ一覧へ", "ガチャへ"], buttons(p, "v-fres")
    p.click("#v-fres [data-act=fagain]"); assert p.is_visible("#v-fplay") and p.T(idioms)
    p.click(".logo"); p.click(".modes [data-act=fsetup]")  # ふつうの穴うめの範囲は変わらない
    assert p.locator("#fcats [data-v=all]").get_attribute("aria-pressed") == "true"
    assert p.errors == [], p.errors


def test_list_rows_are_drawn_outside_the_screen(b):
    """content-visibility:auto を付けると、Safari で下の行が白いまま残ることがある"""
    p = open_app(b, viewport={"width": 820, "height": 300})
    def blank(sel):  # 描かない行が決まるのは描画のあとなので、2コマ待ってから数える
        return p.evaluate("""async sel => { for (let i = 0; i < 2; i++) await new Promise(requestAnimationFrame);
          return [...document.querySelectorAll(sel + ' .zx')].map((e, i) => e.checkVisibility({contentVisibilityAuto: true}) ? 0 : i + 1).filter(Boolean); }""", sel)
    open_stage(p); stage = blank("#isList")
    p.click("header [data-act=zukan]"); zukan = blank("#zlist")
    assert p.locator("#isList li").count() == 10 and p.locator("#zlist li").count() == 100
    assert not stage and not zukan, (stage, len(zukan))


def test_stage_rows_have_no_word_class(b):
    p = open_app(b, json.dumps(OLD)); open_stage(p)
    assert "熟語・会話" not in p.locator("#isList").text_content()
    p.click("header [data-act=zukan]"); p.fill("#zq", "look at")
    assert "熟語・会話・〇2 ×0" in p.locator("#zlist").text_content()


def test_new_tag_until_first_clear(b):
    p = open_app(b)
    assert p.locator(".modes [data-act=ilist] .newtag").is_visible()
    done = {"xp": 100, "w": {w + "|p": [2, 0, 1] for w in p.T("STAGES[0].ids.map(i => WORDS[i][0])")}}
    p = open_app(b, json.dumps(done))
    assert not p.locator(".modes [data-act=ilist] .newtag").is_visible()
    assert "10 / 180" in p.inner_text(".modes [data-act=ilist]")
    done["w"]["look at ~|p"] = [2, 1, 0]  # ★が外れても、NEW は戻らない
    p = open_app(b, json.dumps(done))
    assert "9 / 180" in p.inner_text(".modes [data-act=ilist]") and not p.locator(".modes [data-act=ilist] .newtag").is_visible()


def test_other_modes_still_work(b):
    p = open_app(b)
    p.click(".modes [data-act=fsetup]"); p.click("[data-act=fstart]")
    for i in range(10): p.locator("#fCh .ch").first.click(); p.click("#fNextBtn")
    assert buttons(p, "v-fres")[0] == "もう10問" and buttons(p, "v-fres")[-1] == "ホームへ"
    p.click(".logo"); p.click(".modes [data-act=lsetup]"); p.click("[data-act=lstart]")
    for i in range(10): p.locator("#lpCh .ch").first.click(); p.keyboard.press("Enter")
    assert p.is_visible("#v-lres") and buttons(p, "v-lres")[-1] == "ホームへ"
    p.click("header [data-act=zukan]"); p.fill("#zq", "give up"); p.locator("#zlist", has_text="あきらめる").wait_for()
    p.click("header [data-act=stats]"); assert "/180" in p.inner_text("#sWords")
    assert p.errors == [], p.errors


def test_old_records_are_kept(b):
    mons = {"dog": 2, "cat": 1, "fox": 1, "lion": 1}
    for rec, level in [(OLD, 17), ({**OLD, "xp": 9000, "g": {"ce": 50, "cs": 10, "own": mons, "fr": {"dog": 5}, "buddy": "dog"}}, 18)]:
        p = open_app(b, json.dumps(rec))
        assert p.T("S.xp") == rec["xp"] and p.T("lvl(S.xp).l") == level
        assert p.T("S.w") == rec["w"] and p.T("S.days['2026-12-10']") == rec["days"]["2026-12-10"]
        assert p.T("S.g.own") == rec.get("g", {}).get("own", {})
        assert "1 / 180" in p.inner_text(".modes [data-act=ilist]")
        open_stage(p, 17); p.click("[data-act=itest]"); answer(p)
        assert {k: v for k, v in p.T("S.w").items() if k in rec["w"]} == rec["w"] and p.T("S.xp") > rec["xp"]
        p.reload(); assert p.T("Object.keys(S.w).length") == 6 and p.T("S.xp") > rec["xp"]


def run(name):
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        try:
            globals()[name](br); return True, "PASS " + name
        except Exception as e:
            return False, f"FAIL {name} - {str(e)[:600]}\n{traceback.format_exc()[-700:]}"
        finally:
            br.close()


if __name__ == "__main__":
    pick = sys.argv[1] if len(sys.argv) > 1 else ""
    with ProcessPoolExecutor(4) as pool:
        res = list(pool.map(run, [n for n in globals() if n.startswith("test_") and pick in n]))
    print("\n".join(m for ok, m in res)); print(sum(ok for ok, m in res), "/", len(res))
    sys.exit(0 if res and all(ok for ok, m in res) else 1)
