# AtCoder レート再計算

AtCoder のアルゴリズム部門について、指定期間のレート更新を巻き戻し、現在の順位表から時系列順に再計算するコマンドラインツールです。既定では公式告知どおり `abc430` 以降を対象にします。

## GitHub Pages版

`docs/` には、AtCoderユーザー名を入力すると、BAN・退会者を現在の結果から除外して再計算したPerformance・レートと、従来の公式値との差や推移グラフを表示する静的サイトが含まれています。

`.github/workflows/pages.yml` にデプロイ設定があります。GitHubリポジトリの **Settings → Pages → Build and deployment → Source** を **GitHub Actions** に設定すると、`main` または `master` へのpushで自動公開されます。

`.github/workflows/recalculate.yml` が現在の公開結果と全rated参加者の履歴を取得し、ABC430以降を時系列で再生します。生成結果はユーザー名の先頭文字ごとに `docs/data/` へ分割されるため、ブラウザでは必要な部分だけを取得します。結果一覧にはac-predictor公開データ、ユーザー履歴表示にはAtCoder Problemsの公開プロキシを利用します。

ローカルでPages用データを生成する場合:

```bash
PYTHONPATH=src python3 -m recalc_rating build-web-data \
  --from abc430 \
  --output-dir docs/data
```

## 実装しているルール

- 公式コンテストアーカイブから `Algorithm` かつ rated のコンテストだけを選択
- 各順位表に保存された `IsRated` を固定し、再計算によって rated 対象者を変更しない
- 現在の順位表から消えた退会・BANユーザーを除いた参加者集合で再計算
- rated 参加者だけで順位を詰め、同順位は fractional ranking（占有順位の平均）に変換
- 内部パフォーマンスを二分探索で算出し、Rated上限 `+401` で表示パフォーマンスを制限
- ABC430以降の初参加者の内部レートを一律 `1200` として扱う
- 過去のパフォーマンスを `0.9` の重みで集計し、参加回数補正、400以下の補正、四捨五入を適用

Python 3.11 以上だけで動き、外部パッケージは不要です。

## 準備

順位表JSONは現在ログインが必要です。ブラウザで AtCoder にログインし、開発者ツールの順位表リクエストから `Cookie` リクエストヘッダー全体を取得してください。Cookieはコマンドライン引数に直接書かず、次のいずれかで渡します。

```bash
export ATCODER_COOKIE='REVEL_SESSION=...; ...'
# または
printf '%s' 'REVEL_SESSION=...; ...' > /安全な場所/atcoder-cookie.txt
chmod 600 /安全な場所/atcoder-cookie.txt
```

ローカルインストールは任意です。

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

## 使い方

対象コンテストの確認（Cookie不要）:

```bash
PYTHONPATH=src python3 -m recalc_rating discover --from abc430
```

再計算:

```bash
PYTHONPATH=src python3 -m recalc_rating run \
  --from abc430 \
  --output recalculated.csv
```

Cookieファイルを使う場合は `--cookie-file /安全な場所/atcoder-cookie.txt` を追加します。取得データは既定で `.cache/recalc-rating` に保存され、中断後も再利用されます。JSON出力にするには出力名を `.json` にします。

出力にはコンテスト・ユーザーごとに、公式と再計算後の旧・新レート、内部パフォーマンス、上限適用後パフォーマンス、および公式新レートとの差分が入ります。

## 古いコンテストによる検証

再計算対象より前のコンテストを1つ再生し、全rated参加者の旧・新レートが公式履歴と一致することを確認できます。

```bash
PYTHONPATH=src python3 -m recalc_rating verify abc429
```

完全一致なら終了コード0、差があれば先頭20件を表示して終了コード1を返します。現在の順位表から既にユーザーが削除されているコンテストでは、その削除が意図どおり差分を発生させます。

数式単体の回帰テストには、実際の古い公式履歴（tourist の AGC004 など）の期待値も含めています。

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## 注意

- AtCoderには安定性を保証された公式APIがないため、HTML/JSON形式が変わった場合はパーサーの更新が必要です。
- 初回実行は対象ユーザー全員の履歴を取得するため時間がかかります。`--interval` を極端に短くせず、キャッシュを再利用してください。
- CookieやキャッシュはGit管理しないでください。`.gitignore` には既定のキャッシュパスを登録済みです。

## 参照

- [AtCoder「レート再計算について」](https://atcoder.jp/posts/zy46m0)
- [AtCoder「初参加者の内部レートを変更いたします」](https://atcoder.jp/posts/1591)
- [AtCoderのレート計算式（Qiita）](https://qiita.com/anqooqie/items/92005e337a0d2569bdbd)

