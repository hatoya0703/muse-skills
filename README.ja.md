# muse-skills

個人エージェント Muse 向けスキル集です。各スキルは `skills/<name>/` に `SKILL.md` と任意のスクリプトで置きます。

[English](README.md)

## muse-insights

直近のエージェント利用を振り返り、使用パターン・摩擦（詰まり）・具体的な改善提案をレポートにまとめます。情報源は3つです。

- 同梱スクリプト（`scripts/insights.py`）: 常駐ファイルの文字数（token ではありません）、日別の訂正件数（分類別）、スキルとゴールの数、cron 定義ファイルの数を計測します。読めないファイルや、前回レポートからの変化を警告し、差分を出します。
- データベース集計（トークン、ツール呼び出し、サブエージェント、cron 実行）: エージェントが自身のDBツールで取得します。
- 日次ログの読み取り: エージェントが摩擦を分類します。

レポートの構成: At a Glance、数字、作業領域、対話スタイル、摩擦分析、試すべき機能、提案（状態を管理: open・adopted・rejected・hold）、次のアクション。

### インストール

```
cp -r skills/muse-insights ~/workspace/custom-skills/
```

Python 3.6 以上（標準ライブラリのみ）が必要です。

### 使い方

エージェントに「insights」「使用パターンの振り返り」「摩擦分析」を依頼します。計測スクリプトを手動で実行する場合:

```
python3 skills/muse-insights/scripts/insights.py --days 7
python3 skills/muse-insights/scripts/insights.py --days 7 --prev yesterday.md --out report.md
python3 skills/muse-insights/scripts/insights.py --selftest
```

オプション: `--days N`（既定7）、`--prev PATH`（前回レポート。差分用）、`--out PATH`（既定は標準出力）、`--home PATH`（既定 `~`）。

スクリプトはホーム直下の次のファイルを読みます。無いものは「not found」、あるのに読めないものは「unreadable」と表示し、レポート先頭に警告を出します。

- `MEMORY.md` `AGENTS.md` `SOUL.md` `IDENTITY.md` `USER.md` `TOOLS.md`
- `memory/YYYY-MM-DD.md`（日次ログ。訂正行は `訂正：<種類>／<置き場>` 形式）
- `workspace/custom-skills/*/SKILL.md`、`workspace/goals/*/GOAL.md`（状態を問わず全ゴール）
- `workspace/goals/*/crons/**/*.md`、`workspace/cron.d/*.md`（定義ファイルの数で、実際に動くジョブ数ではありません）

数字の読み方: 窓は直近N日のローリングで、最後の日は途中です。窓の合計どうしではなく、日別表か差分の節で比べてください。訂正の種類は、スクリプト先頭のキーワード表で、7つの分類に対応づけます。

### 日次 cron

```
muse-insights スキルを直近7日分で実行する。
レポートを ~/workspace/insights/<今日の日付>.md に保存し、直前のレポートを
--prev に渡す。提案の状態は ~/workspace/insights/proposals.md に持つ。
チャットには3〜5行だけ送る（前回から動いたもの、続けて上位の提案）。
```

### プライバシー

処理はすべてローカルのデータだけで完結し、スクリプトは通信しません。出力するのは、ファイル名・件数・固定7分類の名前です。種類のラベルの自由文やファイルの中身は、コピーしません。スクリプトが書くのは `--out` で指定したファイルだけです。スキルは、レポートに個人情報を含めないこと（例は一般化し、固有名詞は書かない）と、常駐ファイルは提案のみで自動編集しないことをエージェントに指示します。後者はエージェントへの指示で、スクリプトが強制するものではありません。

## ライセンス

MIT。`LICENSE` を参照してください。
