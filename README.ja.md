# muse-skills

個人エージェント Muse 向けスキル集です。各スキルは `skills/<name>/` に `SKILL.md` と任意のスクリプトで置きます。

[English](README.md)

## muse-insights

直近のエージェント利用を振り返り、使用パターン・摩擦（詰まり）・具体的な改善提案をレポートにまとめます。情報源は3つです。

- 同梱スクリプト（`scripts/insights.py`）: 常駐ファイルの文字数、日次ログの量、訂正タグの種類別件数、スキル／ゴール／cron の数を計測し、閾値ルールで警告と提案を出す。
- データベース集計（トークン、ツール呼び出し、サブエージェント、cron 実行）: エージェントが自身のDBツールで取得する。
- 日次ログの読み取り: エージェントが摩擦を分類する。

レポートの構成: At a Glance、数字、作業領域、対話スタイル、摩擦分析、試すべき機能、`AGENTS.md` / `MEMORY.md` へのコピペ可能な追記案、次のアクション。

### インストール

エージェントの custom-skills フォルダにコピーします。

```
cp -r skills/muse-insights ~/workspace/custom-skills/
```

Python 3（標準ライブラリのみ）が必要です。

### 使い方

エージェントに「insights」「使用パターンの振り返り」「摩擦分析」を依頼します。計測スクリプトを手動で実行する場合:

```
python3 skills/muse-insights/scripts/insights.py --days 7
python3 skills/muse-insights/scripts/insights.py --days 14 --out report.md
python3 skills/muse-insights/scripts/insights.py --selftest
```

オプション: `--days N`（既定7）、`--out PATH`（既定は標準出力）、`--home PATH`（既定 `~`）。

スクリプトはホーム直下の次のファイルを読み、無いものは「not found」と表示します。

- `MEMORY.md` `AGENTS.md` `SOUL.md` `IDENTITY.md` `USER.md` `TOOLS.md`
- `memory/YYYY-MM-DD.md`（日次ログ。訂正行は `訂正：<種類>／<置き場>` 形式）
- `workspace/custom-skills/*/SKILL.md`、`workspace/goals/*/GOAL.md`
- `workspace/goals/*/crons/**/*.md`、`workspace/cron.d/*.md`

### 日次 cron

定期ジョブの指示文は次のようにします。

```
muse-insights スキルを直近7日分で実行する。
レポートを ~/workspace/insights/<今日の日付>.md に保存し、
前回レポートとの前日比を含める。
チャットには3〜5行の要約だけを送る。
```

### プライバシー

処理はすべてローカルのデータだけで完結します。スクリプトは通信せず、出力するのはファイル名・件数・短い訂正カテゴリ名のみで、ファイルの中身は出力しません。スキルは、レポートに個人情報を含めないこと、常駐ファイルは提案のみで自動編集しないことをエージェントに指示します。

## ライセンス

MIT。`LICENSE` を参照してください。
