# 熟語クエスト Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 熟語を180個・18ステージにし、単語集・カード・テストで覚えられる「熟語クエスト」を英検4級クエストに足す。

**Architecture:** 熟語は今の `WORDS`（品詞 `p`）に足し、ステージは `stages.txt` から作る `STAGES` が熟語を指す。練習画面は今の `startWords()` をそのまま使い、開始時の設定（向き・答え方・戻り先）だけを渡す。記録の形は変えない。

**Tech Stack:** HTML/CSS/JS（1ファイル、ライブラリなし）、Python 3 のビルド、確認は Python 版 Playwright

**Spec:** `docs/superpowers/specs/2026-12-28-idiom-quest-design.md` ／ 見本: `docs/design/2026-12-28-idiom-quest/index.html`（見た目の正）

## Global Constraints

- 保存キー `eiken4quest.v1`、IndexedDB 名、単語ID `英語|品詞`、`lvl()`、`blank()`・`norm()`・`mergeS()` は変えない。記録の項目を足さない
- `words.txt`・`ex_a.txt`・`ex_b.txt` の既存の行は変えない（追加だけ）
- `config.js` は触らない。テストは値が空の `source/site/config.js` で動かし、本番の Firestore に書かない
- 新しい依存を足さない。画面の言葉はやさしい日本語
- CSSのクラス名 `.nx` は既存と衝突するので使わない（`iqnx` を使う）
- push はしない（別に承認を取る）

## Review Focus

1. ステージのテストの後に「もう一度」を押す → 全単語ではなく、同じステージの10個が出る（Task 3）
2. カード派の子がステージのテスト（4択）をした後、単語トレーニングを開く → 自分の答え方の設定が変わっていない（Task 3）
3. ステージの途中で「やめる」→ ホームではなくステージに戻り、答えた分の記録は残る（Task 3）
4. まちがえた熟語が0個 → 復習ボタンは押せない表示で、空の画面にならない（Task 3）
5. `not ~ at all` のように `~` が途中にある熟語 → 穴うめに出ず、発音で記号を読まない（Task 2）

## Files

| ファイル | 役割 |
|---|---|
| `source/`（`temp/eiken4-quest` から複製） | 今後の更新元。`dist/` と `site/` は git に入れない |
| `source/src/stages.txt`（新規） | `ステージ名\|熟語;熟語;…` を18行 |
| `source/build_data.py`・`build.py` | ステージの検査と `__STAGES__` の埋めこみ |
| `source/src/app.html` | 画面と動き |
| `source/test_app.py`（新規） | Playwright の確認。`python source/test_app.py` |
| `index.html` | `source/site/index.html` の写し |
| `README.md`・`source/CLAUDE.md` | 更新の手順と数 |

---

### Task 1: ソースを `source/` に置き、今の公開版を再現する

**Files:** Create `source/{build.py,build_data.py,build_site.py,CLAUDE.md,src/*}` ／ Modify `.gitignore`, `source/build.py`

**Interfaces:** Produces: `python source/build.py && python source/build_site.py` で `source/site/index.html` ができる

- [ ] **Step 1:** `temp/eiken4-quest` から上のファイルだけを複製する（`temp` は消さない）。`.gitignore` に `source/dist/` と `source/site/` を足す
- [ ] **Step 2:** `build.py` の `"python3"` を `sys.executable` に変える（Windows でも同じ Python を使うため）
- [ ] **Step 3:** ビルドし、`source/site/index.html` とルートの `index.html` が改行コード以外は同じことを確かめる
- [ ] **Step 4:** Commit `chore: 更新元のソースを source/ に置く`

### Task 2: 熟語71個とステージのデータ

**Files:** Create `source/src/stages.txt`, `source/test_app.py` ／ Modify `source/src/{words.txt,ex_b.txt,app.html}`, `source/build_data.py`, `source/build.py`

**Interfaces:**
- Produces: `dist/stages.json` = `[[名前, [英語, …10個]], …]`、`app.html` の `const STAGES`（`{t: 名前, ids: WORDS の添字[10]}[]`）、`SAME`（`nz()` 済みの熟語の組の配列）、`sameOf`（`{熟語: 組の番号[]}`）
- `test_app.py`: `open_app(browser, record=None, **ctx)` がページを返す。`BK.on === false` を最初に確かめる

- [ ] **Step 1:** データのテストを書く: `WORDS.length === 956`、品詞 `p` が180、`STAGES.length === 18`、全 `ids` が180個の重複なしで `undefined` なし
- [ ] **Step 2:** 選択肢のテストを書く: 品詞 `p` の全 `i` で `options(i, true)`・`options(i, false)`・（`FILLS` にあれば）`fopts(i)` を各100回作り、次を確かめる
  - どれも4個で、`i` をふくむ
  - `options`: 訳が同じ組も `sameOf` を共有する組もない
  - `fopts`: 正解と `synOf` を共有する選択肢がない
  - `FILLS` に `not ~ at all` と `as ~ as ...` がない。`clean()` の結果に `~` と `...` がない
- [ ] **Step 3:** 実行して失敗を見る（`STAGES is not defined`）
- [ ] **Step 4:** 設計書の表のとおり `stages.txt` を作る。71個を `words.txt`（`英語|訳|p`）と `ex_b.txt`（`英語|p|例文|訳`）の末尾に足す。`[ ]` の中は、文が自然なら見出し語と同じ形にする（穴うめに出すため）
- [ ] **Step 5:** `build_data.py` に検査を足す: 18行、各10個、全部が `p` の単語、`p` の全単語がちょうど1回。違えば `assert` で止める。`build.py` で `__STAGES__` を埋める
- [ ] **Step 6:** `SAME` を作り、`SYN` に `...SAME` と、入れかえても文が成り立つ熟語の組を足す。`options()` は、正解と訳が同じもの・`sameOf` を共有するものを外し、最初の候補を `fgroup(j) === fgroup(i)` で選ぶ
- [ ] **Step 7:** ビルドしてテストが通ることを確かめ、Commit `feat: 熟語を71個追加し、18ステージに分ける`

### Task 3: 熟語クエストの画面

**Files:** Modify `source/src/app.html`, `source/test_app.py`

**Interfaces:**
- Consumes: Task 2 の `STAGES`、今の `wstat(i)`（`'m'` = おぼえた）、`wpool('p','weak')`
- Produces:
  - `startWords(list, o = {})`。`o = {dir, mode, again, back, st}`。省いた項目は `WSEL` のまま。`WS.o = o`
  - `inum(k)` = ステージ `k` のおぼえた数、`itotal()` = 180個のうちの数
  - `zrow(i)` = 単語ずかんとステージで共有する1行のHTML
  - 画面 `v-ilist`・`v-istage`、選択中のステージ `ISEL.k`
  - `ACT`: `ilist`、`istage`（`data-k`、なければ `ISEL.k`）、`icard`（ej・card）、`itest`（je・quiz）、`ireview`（`wpool('p','weak')` から10個、je・quiz）、`ifill`（`FSEL.cat='p'`・`src='rand'` で `startFill()`）

- [ ] **Step 1:** 操作のテストを書く（390×844・820×1180・1180×820 の3つの幅）
  - ホーム → 熟語クエスト → 「つぎはここ」 → カード10枚を「わかった！」 → テスト10問を正解 → 結果に `ステージ1 クリア！` → ステージへもどる `10 / 10` → 一覧の1が★、「つぎはここ」が2
  - Review Focus の1〜4を1つずつ
  - 単語トレーニング・穴うめ・リスニングを1セットずつ終え、結果画面のボタンが今までと同じ文字
  - 各画面で横のはみ出し0、コンソールエラー0
- [ ] **Step 2:** 記録のテストを書く: `g` が無い記録（xp 7777、`w` に5件）と `g.ev` が無い記録（xp 9000、なかま4体）で開き、`S.xp`・`lvl(S.xp).l`・`S.w`・`S.g.own` が入れた値と同じ。1問答えた後も、ほかの単語の記録は同じ
- [ ] **Step 3:** 実行して失敗を見る
- [ ] **Step 4:** 見本のとおり画面とCSSを足す。ホームの `NEW` は、★のステージが1つも無い間だけ出す（記録の項目を増やさないため）
- [ ] **Step 5:** `finishWords()` と「やめる」を `WS.o` に合わせる
  - `o.back` があるとき: ボタンは「もう一度」「まちがえた熟語だけ」「ステージへもどる」（復習のときは「ステージ一覧へ」）「ガチャへ」。やめる → `o.back`
  - `o.st` のステージが10個ともおぼえた → `ステージN クリア！ 10個ぜんぶ おぼえたよ`
  - 「まちがえた熟語だけ」は `o` を引き継ぐ
- [ ] **Step 6:** ビルドしてテストが通ることを確かめ、3つの幅と暗い表示の画像を見て見本と比べる
- [ ] **Step 7:** Commit `feat: 熟語クエスト（ステージ・単語集・カード・テスト）を追加`

### Task 4: 公開用ファイルと文書

**Files:** Modify `index.html`, `README.md`, `source/CLAUDE.md`

- [ ] **Step 1:** `source/site/index.html` をルートの `index.html` に写し、同じ内容であることと、`config.js` ほかに差分がないことを確かめる
- [ ] **Step 2:** `README.md` の「更新するとき」を `source/` からビルドする手順に直す。`source/CLAUDE.md` は、数（956語・熟語180・18ステージ）、`stages.txt`、テストの動かし方を足し、済んだ公開の手順と古い `site/` の説明を直す
- [ ] **Step 3:** 全部のテストをもう一度流し、Commit `feat: 熟語クエスト版の index.html に差し替え`
- [ ] **Step 4:** ブランチ全体をレビューに出し、指摘を直す。push は承認を待つ
