# 熟語クエスト 設計書

作成: 2026-12-28 / 状態: 承認済み（2026-12-28）

## 目的

知らない熟語が多い学習者が、英検4級の定番の熟語を試験日までに一通り覚えられるようにする。いまの熟語は109個で、設定画面の絞りこみの中にしか入口がなく、give up・be afraid of・on the way などの定番も入っていない。

## 目標とやらないこと

- 目標: 熟語を180個にし、10個ずつの18ステージに分ける。1日1ステージなら18日で一周できる
- やらないこと: 熟語の中の1語だけを抜く新しい問題形式、熟語専用のバッジ・なかま・XP、ステージのロック、復習日の自動計算
- 避けること: 記録（XP・マスター・なかま）が消える、または減ること。選択肢に正解が2つある問題を出すこと

## 作り方の比較

| 案 | 良い点 | 弱い点 | 結果 |
|---|---|---|---|
| 1. 今の画面を熟語に絞って開く | 変更が最小 | 進み具合と次にやることが見えない | 不採用 |
| 2. 10個ずつのステージ制 | 終わりが見える。今のカード・4択・記録を使える | 画面が増え、グループ分けが要る | **採用（利用者が選択）** |
| 3. アプリが毎日10個を選ぶ | 選ばなくてよく、復習が自動 | 保存する記録の形を変える。単語集に向かない | 不採用 |

## 画面

動く見本: [../../design/2026-12-28-idiom-quest/index.html](../../design/2026-12-28-idiom-quest/index.html)

見た目は今のアプリの色・カード・ボタンに合わせる。画面の言葉はやさしい日本語にする。

**ホーム**: 練習ボタンに「熟語クエスト」を足して4つにする（2列×2段、幅600pxまでは1列）。「おぼえた ○ / 180」を表示する。

**ステージ一覧**

```
熟語クエスト                    おぼえた 23 / 180
[まちがえた熟語を復習]  [穴うめ10問（ぜんぶの熟語から）]
★ 1  look・get のなかま   look at, look for …   10/10
☆ 2  毎日のくらし         wake up, go to bed …   6/10  ← つぎはここ
・ 3  go・come のなかま    go home, come home …   0/10
```

- ★ = 10個ぜんぶおぼえた / ☆ = 1個以上おぼえた / ・ = まだ
- 「つぎはここ」は、★になっていない最初のステージに付ける。どのステージからでも始められる

**ステージの中（熟語単語集）**

```
← 一覧    2 毎日のくらし              6/10
[カードで練習]   [テスト10問]
★ wake up      目を覚ます
   Wake up, Ken! It's seven.  起きて、ケン！…     (音) (例)
```

- 10個の英語・意味・例文を並べ、単語ずかんと同じ形で発音と例文を聞ける
- カード: 英語 → 日本語。めくって自分で〇×を決める
- テスト: 日本語 → 英語の4択。そのステージの10個を順番を変えて1回ずつ出す
- 結果画面: ボタンは「もう一度」（同じステージの10個）・「まちがえた熟語だけ」・「ステージへもどる」・「ガチャへ」。単語トレーニングから来たときの動きは変えない

## 記録

- 新しい記録の項目は作らない。カードとテストは今の単語の記録（`S.w`）、穴うめは `S.F` に入れる
- 「おぼえた」は今の「マスター」と同じ（2回以上正解し、最後の回答も正解）。カードの自己採点も数える
- XP・コイン・今日のミッション・チャレンジ・なかよし度は、今の処理がそのまま数える
- 保存キー、既存のID、`lvl()` は変えない
- 全体の語数が885から956に増えるため、単語ずかんなどの「○/全○語」の分母も増える

## データ

- `words.txt` に71個、例文ファイルに71文を足す。既存の行は変えない
- 新しく `stages.txt`（`ステージ名|熟語;熟語;…`）を作る。ビルドのときに、各ステージが10個であること、熟語180個がちょうど1回ずつ出ることを検査し、違えば止める
- 例文と訳はこのアプリ用に新しく書く。過去問や市販の本から写さない

### ステージの中身（**太字**が追加分）

| # | ステージ | 熟語 |
|---|---|---|
| 1 | look・get のなかま | look at ～、look for ～、look like ～、look forward to ～、**look around**、get up、get to ～、get on ～、get off ～、**get home** |
| 2 | 毎日のくらし | wake up、go to bed、take a bath、take a shower、put on ～、take off ～、turn on ～、turn off ～、**do my homework**、**clean up** |
| 3 | go・come のなかま | go home、come home、come back、go out、go shopping、go fishing、go camping、**go back**、**come in**、**come from ～** |
| 4 | おでかけ | take a picture、arrive at ～、**go for a walk**、**take a walk**、**go on a trip**、**take a trip**、**leave for ～**、**go straight**、**stay with ～**、**travel to ～** |
| 5 | have・take・make | have a good time、have a cold、catch a cold、take care of ～、**have fun**、**have a fever**、**have a headache**、**make friends with ～**、**make a mistake**、**take part in ～** |
| 6 | be のなかま | be late for ～、be good at ～、be interested in ～、be famous for ～、be ready for ～、be from ～、be born、**be afraid of ～**、**be full of ～**、**be kind to ～** |
| 7 | したい・できる | want to ～、would like to ～、have to ～、need to ～、try to ～、start to ～、be able to ～、be going to ～、**enjoy ～ing**、**finish ～ing** |
| 8 | 話す・考える | talk about ～、think about ～、listen to ～、say hello to ～、**talk to ～**、**speak to ～**、**say goodbye to ～**、**hear about ～**、**worry about ～**、**write to ～** |
| 9 | うごく・がんばる | sit down、stand up、grow up、hurry up、slow down、wait for ～、**give up**、**do my best**、**fall down**、**pick up** |
| 10 | 数と量 | a lot of ～、a little、a few ～、a cup of ～、a glass of ～、a piece of ～、**lots of ～**、**a pair of ～**、**more than ～**、**one of ～** |
| 11 | なかま・組み合わせ | a kind of ～、a member of ～、each other、between A and B、both A and B、from A to B、**some of ～**、**most of ～**、**all of ～**、**such as ～** |
| 12 | 時をあらわす 1 | at first、at last、at night、after school、all day、every day、one day、the other day、these days、right now |
| 13 | 時をあらわす 2 | for a long time、for the first time、in the future、**in the morning**、**last night**、**next week**、**at that time**、**on time**、**once a week**、**after that** |
| 14 | 場所・行き方 | at home、in front of ～、next to ～、on foot、by bus、over there、all over the world、**on the way**、**out of ～**、**far from ～** |
| 15 | いろいろな言い方 | for example、of course、on the phone、**because of ～**、**by the way**、**not ～ at all**、**as ～ as ...**、**again and again**、**at the end of ～**、**in the world** |
| 16 | きいてみよう | How about ～?、How much ～?、How many ～?、How long ～?、How often ～?、What time ～?、Why don't you ～?、**What kind of ～?**、**How old ～?**、**How far ～?** |
| 17 | おねがい・さそい | Shall I ～?、Will you ～?、Can I ～?、**Shall we ～?**、**Could you ～?**、**Can you ～?**、**May I ～?**、**Would you like ～?**、**What's wrong?**、**How was ～?** |
| 18 | あいさつ・返事 | You're welcome.、Here you are.、See you.、That's a good idea.、Sounds good.、Good luck.、I'm home.、Excuse me.、Me, too.、No problem. |

## 正解が2つになる問題を防ぐ

今の「日本語 → 英語」の4択は、同じ訳の熟語が選択肢に並ぶことがある（例: 「～に着く」で get to と arrive at）。熟語を増やすと、go back と come back、a lot of と lots of、take a walk と go for a walk のような組も増える。

- 意味がほぼ同じ熟語の組（`SAME`）を作り、4択と穴うめの両方で、選択肢に並べない
- 4択では、訳が同じものも選択肢から外す（単語もふくむ）
- 穴うめでは、意味が違っても入れかえて文が成り立つ組（on foot と by bus など）も外す。4択では、これらは良い引っかけになるので残す
- 誤答は、熟語・質問の形・会話の返事のうち、同じ種類から先に選ぶ

## ソースの置き場所

- `temp/eiken4-quest`（git 管理外）のソースとビルドスクリプトを `source/` に移して git に入れ、今後はここを更新元にする
- ビルド結果からルートに写すのは `index.html` だけ。`config.js` は触らない
- リポジトリは公開なので、push するとソースと設計書も公開される。秘密の値と個人の情報は入れない

## 完成の条件

1. ビルドが通り、単語956・熟語180・ステージ18と表示される
2. `g` が無い記録と `g.ev` が無い記録で開いても、XP・レベル・なかま・マスター済みの単語が変わらない
3. ステージ1つを、単語集 → カード → テスト → 結果 → 一覧へ戻るまで操作でき、★と「おぼえた」の数が合う
4. 180個すべてについて4択を繰り返し作り、同じ訳や同じ意味の組が並ばない（4択は `SAME`、穴うめは `SYN` で判定）
5. 今の単語トレーニング・穴うめ・リスニングが前と同じに動き、コンソールエラーが0件
6. iPad の縦・横とスマホの幅で、はみ出しや重なりがない

公開（push）は、承認をもらってから行う。読み上げの音は自動で確かめられないため、公開後に iPad で聞いてもらう。

## 作る人に任せること

ボタンの色と絵、関数の分け方、ステージの並び順の微調整、`SYN` に足す組の細部。
