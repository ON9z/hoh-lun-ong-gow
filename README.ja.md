[English](README.md) | [中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md) | 日本語

[![selfcheck](https://github.com/ON9z/hoh-lun-ong-gow/actions/workflows/selfcheck.yml/badge.svg)](https://github.com/ON9z/hoh-lun-ong-gow/actions/workflows/selfcheck.yml)
[![Release](https://img.shields.io/github/v/release/ON9z/hoh-lun-ong-gow)](https://github.com/ON9z/hoh-lun-ong-gow/releases)
[![License: MIT](https://img.shields.io/github/license/ON9z/hoh-lun-ong-gow)](LICENSE)
![Status](https://img.shields.io/badge/status-engineering%20practice%2C%20not%20a%20benchmark-orange)

---

# エージェント協働における失敗モードとメカニズム構築


ライフサイクル：アクティブ、バージョン付きリリースを継続。現在 `v1.8.1`。名前について：`hoh-lun-ong-gow` はプロジェクト作成当初のリポジトリ名（slug）で、プロジェクト名は agent-lessons です。

必要条件：Python 3.8+（標準ライブラリのみ）と git。

同著者による他のリポジトリ（凍結済みの研究リリース 4 件とアーカイブ済み旧スナップショット 1 件。それぞれ範囲と主張が独立しています）：https://github.com/ON9z?tab=repositories を参照。

リリース履歴の注記：いくつかの過去バージョン（最初の 2 つのタグ付きリリースを含む）のノートは 2027-01-01（UTC+8）に遡って公開しました。GitHub 上の `published_at` タイムスタンプはバージョンの日付より後になるため、Releases サイドバーの並びは厳密な単調順ではありません。正式な順序はバージョン番号に従ってください。
やさしく言うと：AI に長く仕事をさせるとき、一問一答ではなく、何十回・何百回とターンを重ね、ファイルを編集し、コマンドを実行し、副作用を残すとき、単発の評価ではまったく現れない問題にぶつかります：

- 「検証しました」と言うが、**実際には何も実行していない**；
- チェックを追加したが、そのチェックは**決して失敗できない**；
- 終わったつもりでいるが、**半分しか直していない**；
- 3 つとも緑になっているが、その緑は**別のファイル**を証明している。

このリポジトリは、そうした問題の記録と、そこで編み出した一連の実践法です。

できること 3 つ：

| やりたいこと | 使うもの |
|---|---|
| こうした失敗を見つける | `docs/01`：能力軸ごとに分類した失敗モード。各項目に 症状 / 最小再現 / 緩和策 |
| 失敗を防ぐ | `docs/02` + `install/`：32 条のガイドラインと、きれいに導入・削除できるインストーラー。AI が毎セッション読む場所に置きます |
| 失敗を表面化させる | `docs/03` + `hooks/`：コミットフック / センチネル / リークスキャン。「やっていない」と「間違ってやった」の両方を見えるようにします |

根拠の注記：インストーラーとコミットフックは自己テスト済みです。ブロックを読んだ後にエージェントの挙動が良くなるかは未確立です（1 ホスト、3 タスク × 2 アーム × 2 回、12 回中 11 回合格、n=1；この探索的チェックは完全な英語ブロックを使用し、既定のコンパクトブロックは別途検証していません）。FAQ を参照。

役に立つとき：エージェントを作っている、または AI と長期に協働していて「終わったと言ったのに結果が違う」に遭ったとき。
役に立たないとき：AI に 1〜2 個の質問をするだけのとき。またはモデルのベンチマーク比較が欲しいとき（ここにはありません。下の「制限」を参照）。

このリポジトリには、特定のプロジェクト・業務・データ・個人情報は一切含まれていません、例はすべて抽象化してあります。

---

## リポジトリマップ

| パス | 内容 | 向いている人 |
|---|---|---|
| [`docs/01-failure-modes-in-long-horizon-collaboration.en.md`](docs/01-failure-modes-in-long-horizon-collaboration.en.md) | 能力軸ごとの失敗モードの分類（指示追従 / 長文脈検索 / ツール利用 / コード生成と自己改変 / 推論 / 事実性とメタ認知 / 多段・エージェント協働）。各項目：症状 · 最小再現 · 緩和策 · モデル開発者への提案 | 失敗を見つけたい人 |
| [`docs/02-mechanisms-for-ai-assisted-engineering.en.md`](docs/02-mechanisms-for-ai-assisted-engineering.en.md) | 「批判と教訓」をメカニズムに変える実践：四つの関門の判定基準 / ガイドラインの自動注入 / エラー型辞書 / チェックリスト照合フック / 派遣テンプレート / サブエージェントとチームを使う基準と反例 / 予測の期限 / 権限の境界 / 単一の真実の源 / メカニズムの自己証明 | 実践とその反例を読みたい人 |
| [`docs/03-portable-mechanism-design.en.md`](docs/03-portable-mechanism-design.en.md) | メカニズムをエージェントをまたいで効かせる：ホスト能力マトリクス / 5 層設計 L0–L4 / なぜコミットフックが最も広い共通基盤か / 能力のプローブ / 層ごとの自己証明 / プライバシー（構造のみ、内容なし） | 別のホストや素の API ループへ移植したい人 |
| [`guidelines/`](guidelines/) と [`guidelines/en/`](guidelines/en/) | 32 本の 1 ファイル 1 ガイドライン（中国語 + 英語。英語は `Criterion:`）；`guidelines/INDEX.md` が族ごとに分類。`判据：` / `Criterion:` はインストーラーが注入ブロックを生成するときに読む機械可読な基準行です。 | ガイドラインを読みたい・提案したい人 |
| [`install/`](install/) | `core.py`（単一の真実の源：install / status / sync / uninstall / selfcheck / report）+ 薄いラッパー `install.sh`・`install.ps1`・`install.cmd` | 32 条のガイドラインを入れたい人 |
| [`hooks/pre-commit`](hooks/pre-commit) | ポータブルな L2 ゲート：資格情報らしき文字列、絶対ホームパス、>5 MB の大きなファイル、対応の取れないブロックマーカーをブロックし、ガイドラインのチェックリストを表示します | 「いや」と言えるゲートが欲しい人 |
| [`tools/`](tools/) | `leak_scan.py`（作業ツリー + 全履歴 + コミットメッセージ）と `check_lang_backticks.py`（簡体字と繁体字のコード span の一致） | 公開前に確認したい人 |
| [`tests/test_precommit_hook.py`](tests/test_precommit_hook.py) | フックの餌テスト：既知の悪いサンプルは必ずブロックされ、エスケープハッチは必ず動く | フックを変更した人 |
| [`CHANGELOG.md`](CHANGELOG.md) | バージョンごとの変更履歴、失敗モードを自分の言葉で、背後の計測と検証方法とともに記録。現在 `v1.8.1`。 | ガイドラインの根拠を知りたい人 |

L0–L4 の層（`docs/03` の設計層）：L0 テキスト層（README/ドキュメント。モデルまたは人の良心に頼る）、L1 プロジェクトファイル層（`AGENTS.md` / `CLAUDE.md` などのマーク付きブロック）、L2 コミットフック層（機械的に強制しコミットを止められる）、L3 セッションフック層（リマインダーを注入）、L4 外部スケジュール層（CI や定期タスクで通知）。インストーラーは L0 + L1 + L2 を書き、層ごとに報告します。L3/L4 は現時点では設計目標です。

フィードターゲットテスト（喂靶测试）：既知の悪いサンプルを検査に与え、本当に赤くなること（ガードを外せば赤くなること）を確かめるテストです。一度も失敗を観測していないチェックは、まだ証拠になりません。`tests/test_precommit_hook.py` と `docs/02` を参照。

---

## 対象読者

よくある評価は、タスクを単発・無状態・正解が一意な問いに切り分けます。しかし長期協働の本当の性質は違います：

| 次元 | よくある評価 | 長期エンジニアリング協働 |
|---|---|---|
| ターン数 | 1 | 数百〜数千、文脈が圧縮される |
| 状態 | なし | あり（ファイル、データベース、未コミットの成果物、バックグラウンドプロセス） |
| 正しさ | 単一点 | プロセスの正しさ（「やった」≠「正しくやった」） |
| フィードバック | 即時 | 遅延し、部分的 |
| ツール | なし / 少数 | 多数、しかも副作用あり |

ここに記録されている失敗のほとんどは、単発の評価では見えません、「正解」と採点されるものさえあります。

---

## 持ち帰れるポイント

1. 四つの関門（ある計測での 2 つの実例から）
> 「作った」と「効いている」の間には四つの関門があります：①呼ばれる ②予算内に終わる ③消費される出力に実際に現れる ④誰かが読む。
> どれか 1 つでも通らなければ、メカニズムは存在しないのと同じ、しかも「もうある」という錯覚を与えます。
>
> 受け入れ基準：「それが死んだ / 動かなかった / 途中で切られたとき、誰が気づく？」答えられなければ第 3・第 4 の関門は通っていません。

2. 検証を第 1 層から第 2 層へ押し上げる
> 「やった」ではなく「実際に効き、見られ、逆向きでも成り立つ」。
> 計測：ある 1 日で「基準が空でも満たせてしまう」チェックが 7 個見つかりました（単位の不一致 / カバレッジ不足 / 有限回の再サンプリングが 0 を返す / 解像度が閾値に届かない / 許可リストの形 / 周期タスクにぶら下がった終端マーカー / ページングの完全性未検証）。
> 判定基準：「この基準は、どんな入力なら偽になるか？」、答えられなければ、それは常に真かもしれません。

3. ある動作を要求するなら、「許された実装方法」も一緒に与える
> 指示書には「既知の悪い版でチェックが失敗することを必ず検証せよ」とだけ書かれ、「どうやって用意するか」は書かれていなかった
> 実行者は本番ファイルをその場で書き換えて悪い版を作り、コマンドはタイムアウトしてバックグラウンドへ、したがって元に戻す手順は実行されなかった
> 作業ツリーは壊れた状態のまま、何の表示もなく残った。

---

## インストール

このリポジトリには、32 条のエンジニアリングガイドラインをエージェントの設定に冪等に、かつ正確にアンインストールできる形で入れるインストーラーが付いています。

```bash
# Unix / macOS / Git Bash
sh    install/install.sh    install --agent claude --scope project --target /path/to/your-project            # まず dry-run。何が変わるか見る
sh    install/install.sh    install --agent claude --scope project --target /path/to/your-project --apply    # 実際に書き込む
sh    install/install.sh    status
```
```bat
REM Windows cmd.exe（リポジトリのルートで実行）
install\install.cmd status
install\install.cmd install --agent claude --scope project --target C:\path\to\your-project
install\install.cmd install --agent claude --scope project --target C:\path\to\your-project --apply
```
```powershell
# Windows PowerShell（既定のポリシーは Restricted —— この 1 回だけバイパスする）
powershell -ExecutionPolicy Bypass -File install\install.ps1 status
powershell -ExecutionPolicy Bypass -File install\install.ps1 install --agent claude --scope project --target C:\path\to\your-project --apply
```
`--agent` は `claude` / `codex` / `gemini` / `cursor` / `copilot` / `generic` を受け付けます。`--lang` は注入ブロックの言語を選びます：`zh`（初回インストール時の既定）または `en`。省略すると、ブロックにすでに記録されている言語を引き継ぎます（`--teams` も同様）。`--scope user`（`claude` / `codex` / `gemini` の既定）はユーザー単位のファイルに書き、`--scope project` は `--target` 下のプロジェクトファイルに書きます。`--target <dir>` は L2 コミットフックの入れ先も決めます：自分のプロジェクトのディレクトリを渡してください。このクローンしたリポジトリで実行すると、フックはこのクローンに入ります（対象がこのリポジトリ自身のときインストーラーが警告を出します）。`--non-interactive` はスクリプトや CI で初回インストールの質問を飛ばします。新規インストールは既定で見出しだけのコンパクトブロックを書きます。`--block-style full` で基準行を追加し、既存ブロックは記録されたスタイルを引き継ぎます。アンインストールの `--only-hook` は L2 フックだけを、`--no-git-hook` はブロックだけを削除します。

ZIP をダウンロードした場合（clone ではない） 解凍して同じコマンド（`sh install/install.sh ...`、`install.cmd`、`install.ps1`）を実行します。L1 ブロックは通常どおり入ります。ZIP には `.git` がないため L2 フックはスキップされます（インストーラーがその旨を表示します）。このリポジトリ内で L2 も使うなら `git clone` を、あるいは `--target` で自分の git プロジェクトを指定してください。自動化環境では `CLAUDE_CONFIG_DIR` / `CODEX_HOME` を一時ディレクトリに向け、実際の設定に触れないようにしてください。Windows では `Path.home()` は `HOME` ではなく `USERPROFILE` を読みます。

### `--agent` が編集するファイル

| `--agent` | 対象ファイル | 備考 |
|---|---|---|
| `claude` | ユーザー `~/.claude/CLAUDE.md`（または `$CLAUDE_CONFIG_DIR/CLAUDE.md`）、プロジェクト `<target>/CLAUDE.md` | 既定はユーザー単位。`--scope project` でプロジェクトファイルへ。CLAUDE.md がないとき Claude Code はプロジェクトの `AGENTS.md` も読みます |
| `codex` | ユーザー `~/.codex/AGENTS.md`（または `$CODEX_HOME/AGENTS.md`）、プロジェクト `<target>/AGENTS.md` | 既定はユーザー単位。`--scope project` でプロジェクトファイルへ |
| `gemini` | ユーザー `~/.gemini/GEMINI.md`、プロジェクト `<target>/GEMINI.md` | 既定はユーザー単位。`--scope project` でプロジェクトファイルへ（Gemini CLI） |
| `cursor` | `<target>/AGENTS.md`（`--target` の既定は現在のディレクトリ） | プロジェクト単位。Cursor はルートの AGENTS.md も読みます |
| `copilot` | `<target>/.github/copilot-instructions.md` | プロジェクト単位。リポジトリ全体の指示を読む GitHub Copilot の面をカバー |
| `generic` | `<target>/AGENTS.md`（`--target <dir>` を渡す） | プロジェクト単位。ルートの AGENTS.md を読むエージェントなら何でも（Codex、CLAUDE.md のない Claude Code、Cursor、Cline、Windsurf、Copilot のエージェント面） |

L2 フックは `--no-git-hook` を付けない限り `<target>/.git/hooks/pre-commit` に入ります（自分が入れたものではないフックは上書きしません）。上のパスは各エージェントの公式ドキュメントに基づきます（リンクは `docs/03`）。Aider は自分の設定で `--read CONVENTIONS.md` が必要なため対象外です。

インストールの後は、インストール自体を検証する（ネットワーク不要。ツールはどのロケールでも中国語で出力し、全チェック通過で終了コード 0）：

```bash
python -X utf8 install/core.py selfcheck        # 構造 + 中英の対偶 + 派生ブロック + バージョン/tag/CHANGELOG
python -X utf8 install/core.py status           # 何が入っているか、ガイドラインと一致するか
python -X utf8 tests/test_precommit_hook.py     # コミットフックの餌テスト
python -X utf8 tools/leak_scan.py               # 作業ツリー + 全履歴 + コミットメッセージ
```
`python -X utf8 install/core.py report` は構造のみ・内容なしの診断バンドルを出力します（issue に貼る用）。

### セットアップの選択

| 決定 | 決め方 |
|---|---|
| agent teams の方針 | `--teams=always`（必要なら自分でサブエージェント/チームを起動）/ `ask`（既定：毎回まずあなたに聞く） / `never`（起動しない）。省略すると前回の選択が引き継がれます、アップグレードしても設定はリセットされません。 |
| 入れる層 | 現在のインストーラーは L0 テキスト + L1 ブロック + L2 git フックを書きます（`docs/03` §4 参照）。層ごとに入った／入らなかったを報告します（例：対象が git リポジトリでなければ L2 なし）。L3/L4 は設計目標で、まだプローブしません。 |
| コミットフック | 既定で入ります（`.git/hooks/` に書くだけで、ローカル・可逆）。ホストに依存せず、本当に「いや」と言える唯一の層です。 |

コスト（2027-01-01 実測）。 注入ブロックはホストがセッションごとに 1 回読み込みます（毎ターンではありません）。新規インストールは既定で見出しだけのコンパクトブロックを書きます：中国語（`zh`）1,523 文字・約 1.0k tokens、英語（`en`）3,694 文字・約 0.9k tokens（Qwen2.5 BPE による代理計数）。完全ブロック（`--block-style full`）は基準行を追加し、中国語 4,077 文字・約 2.8k tokens、英語 10,699 文字・約 2.6k tokens です。このマシンでの実際の Claude Code 呼び出し（隔離設定・その既定モデル）では完全な `zh` ブロックで +2,581 input tokens でした。L2 フックはモデルを呼びません。既定は静かで（クリーンなコミットで 137–215 B、エージェントがコミット出力を読むなら約 40 tokens）、`AGENT_LESSONS_QUIET=0` のときだけ 32 行のチェックリストを表示します（Windows Git Bash で約 2.2–2.4 KB、エージェントが読むなら約 600 tokens）。この README と `docs/` は自動では読み込まれません。

根拠の範囲。 ガイドライン 01–19 は主に `docs/01` の失敗モード項目で裏づけられています。後半のガイドライン（20–32）はメカニズムからの導出で、根拠は `docs/02`・`tests/`・`selfcheck` の議論・反例・自己テストであり、`docs/01` に別の事故記録があるわけではありません。

## 前提

前提：インストーラーの実行に Python 3.8+、L2 コミットフックにだけ `git` が必要です。すべてオフラインで動きます。

明示的に依存しないもの（こちらの列のほうが大事です）：

- **特定のベンダーやモデルに依存しない**、これらの観察は長期協働から来ており、**モデルやエージェントを替えても当てはまります**；
- **API キー不要、有料サービス不要、ネットワーク不要**；
- **superpowers などのスキルパッケージに依存しない**（AI コーディングエージェント向けの第三者製スキルパック。ここでは不要）、ここでのメカニズムは**プレーンテキスト + git フック**。プロジェクトのルートのファイルを読めるエージェントなら何でも使えます（素の API 呼び出し向けの層もあります、`docs/03` の能力マトリクス参照）；
- **ワークフローを明け渡す必要はありません**、アンインストールは 1 コマンド、元の文章は正確に復元されます（`selfcheck` に冪等性と復元のケースあり）。

## フィードバック

問題・反例・「あなたのこの基準は私の環境では成り立たない」、どれも歓迎します：

- **バグ / インストールできない**：[新しい issue](../../issues/new?template=bug_report.yml) を立て、**`python -X utf8 install/core.py report` の出力を貼ってください**（バージョン、OS、どの層が入っているか、対象のパスと書き込み可否、ブロックの長さとハッシュだけを含む構造のみの情報です）。
 設定ファイルの中身は貼らないでください、他の人の私的な内容が入っている可能性があります。
- **ガイドラインの追加・変更**：[ガイドライン提案](../../issues/new?template=guideline_proposal.yml) を使ってください。
  ガイドラインには基準行（中国語は `判据：`、英語は `Criterion:`。実行可能で反証可能な一文）が必須です、基準のないガイドラインは `selfcheck` から実行不能と判定されます。
- **公開前の自己点検**：`python -X utf8 tools/leak_scan.py`、**作業ツリー + 全履歴 + コミットメッセージ**の 3 媒体をスキャンします。
  「作業ツリーがきれい」≠「リポジトリがきれい」。

### コントリビューターとメンテナー向け

- **テスト**：直接実行してください、`python -X utf8 tests/test_precommit_hook.py` と `python -X utf8 tests/test_installer_roundtrip.py`。`pytest tests/` はここでは何も収集しない（テストファイルは普通の `main()` スクリプト）ので、終了コード 5 で終わります。
- **ガイドラインを変える**：`guidelines/NN-*.md` **と** `guidelines/en/NN-*.md` の両方を編集（両方に基準行が必要。中国語 `判据：`、英語 `Criterion:`）。追加・番号変更したら `hooks/pre-commit` の手書きリストも更新し、`python -X utf8 install/core.py sync --agent generic --target . --apply`（`AGENTS.md` を再生成）と `python -X utf8 install/core.py selfcheck` を実行します。
- **リリース**：`install/core.py` の `VERSION`（単一の真実の源）を上げ、`CHANGELOG.md` に項目を追加し、README の各言語セグメントの `vX.Y.Z` 宣言を更新し、`selfcheck` を実行してから `git tag -a vX.Y.Z` し、GitHub Release を公開します（説明の書式は `releases/v1.3.7.txt` / `releases/v1.5.4.txt` を参照）。
- **公開前**：`python -X utf8 tools/leak_scan.py`（作業ツリー + 全履歴 + コミットメッセージ）と `python -X utf8 tools/check_lang_backticks.py`。

---

## 制限

- **対照群なし、固定のタスク集合なし、反復計測なし**、したがって**これでモデル間の比較はできません。**
- **失敗だけを記録し、同じ時期の大量の成功した協働は記録していない**、したがって**明確な選択バイアス。**
- **単一の利用者の単一の環境**。一般性は未検証。
- **一部の失敗はエージェントフレームワークに強く結びついている**（文脈の圧縮、サブエージェント協働）、純粋なモデル挙動ではありません。

### インストール前の注意

- **インストーラーはあなたのエージェント設定ファイルを変更します**（`~/.claude/CLAUDE.md`、`AGENTS.md` など）。**既定は dry-run**（`--apply` なしでは何も書かない）、**冪等**、**正確にアンインストール可能**（`selfcheck` に復元ケースあり）ですが、**あなたのファイルを変えます**、**先に diff を見て、自分でバックアップし、自己責任で**（`LICENSE` の `AS IS` 条項が適用されます）。
- **このリポジトリは 1 人の利用者の個人的な観察記録です。どのベンダーの公式資料でもなく、どのベンダーの立場も代表しません。**
- **コミットフックはコミットをブロックします**（それが設計目的です）。逃げ道は 2 つ：`--no-verify` と `AGENT_LESSONS_STRICT=0`。

---

## FAQ

<details>
<summary><b>どのエージェントに対応していますか？</b></summary>

`claude`、`codex`、`gemini`、`cursor`、`copilot`、`generic`（ルートの `AGENTS.md` を読むプロジェクトなら何でも）。素の API ループが受け取れるのは L0 のテキスト（この README と `docs/`）と L2 のコミットフックだけです。
</details>

<details>
<summary><b>何かがマシンの外に出ていきますか？</b></summary>

いいえ。ネットワークアクセスもテレメトリも API キーもありません。インストーラーはエージェント設定内の 1 つのマーカー付きブロックを編集し、フックを `<target>/.git/hooks/` にコピーするだけ。フックはローカルのステージ済み diff に対してだけ走り、`report` は構造のみを出力します（パスは `~` に短縮）。
</details>

<details>
<summary><b>元に戻すには？</b></summary>

`python -X utf8 install/core.py uninstall --agent <agent> --scope project --target <project> --apply` はプロジェクト単位のブロックとフックを削除します（インストール時と同じ `--scope` / `--target` を渡してください）。既定のユーザー単位ブロックなら `uninstall --agent <agent> --apply` で足ります。あなた自身の文章はバイト単位で復元されます（LF・CRLF・末尾改行なしのファイルは `tests/test_installer_roundtrip.py` がカバー）。`--apply` を付けなければ dry-run です。
</details>

<details>
<summary><b>フックにコミットを止められました、どうすれば？</b></summary>

その行を直す、その行に `agent-lessons:allow` を付ける、`git commit --no-verify` を使う、または `AGENT_LESSONS_STRICT=0` を設定して警告だけにする、のいずれかです。行内の `agent-lessons:allow` が効くのはホームパス検査だけで、資格情報の形には決して効きません。チェックリストは既定で非表示です（`AGENT_LESSONS_QUIET=0` で表示）。ブロックとエラーは常に表示されます。フックがブロックするのは本当に検出できるもの（資格情報、絶対ホームパス、>5 MB のファイル、対応の取れないマーカー）だけで、残りのルールはチェックリストとして表示されます。
</details>

<details>
<summary><b>なぜフックは 32 条すべてをチェックしないのですか？</b></summary>

ほとんどのエンジニアリングガイドラインは機械的にチェックできません（「あなたのアサーションは両側を挟んでいますか？」は diff からは検出できない）。チェックするふりをするフックは常に通るゲートになり、ゲートがないより悪いです、注意を買い取ってしまうからです（`hooks/pre-commit` の 9–14 行を参照）。
</details>

<details>
<summary><b>実際に効果はありますか？対照評価はありますか？</b></summary>

対照ベンチマークも対照群もありません、本リポジトリは事例集であり、`docs/01` もそう書いています。仕組みの面では、L2 フックは餌テスト済み（`tests/test_precommit_hook.py`）、インストーラーの往復はバイト単位（`tests/test_installer_roundtrip.py`）、`selfcheck` が構造・ドリフト・version/tag/CHANGELOG を確認します。エージェントが L1 ブロックを読んだ後により多く準拠するかはホストとモデルに依存し、ここでは確立していません。1 ホストでの探索的チェック（2027-01-01、3 種のスクリプト化タスク × 2 アーム × 2 回反復、そのマシンの既定モデル、隔離設定）は 12 回中 11 回合格しました：スクリプト化コードの 2 タスクは両アームとも 2/2、リポジトリを元の状態に戻すタスクはブロックなし 1/2 対 完全な英語ブロック 2/2、n=1 のシグナルで、効果の測定ではありません。同じチェックで token コストも確認しました（上の「コスト」参照）。
</details>

<details>
<summary><b>git が cannot spawn .git/hooks/pre-commit と言う、どうする？</b></summary>

フックファイルが壊れているか実行可能ではありません。`.git/hooks/pre-commit` を削除し、`install/core.py install --agent <agent> --apply` を再実行してください（`install/core.py status` で状態を確認できます）。そこに別のフックがある場合、インストーラーは上書きを拒否し、そのパスを表示します。
</details>

---

## 引用

これらのガイドライン、インストーラー、コミットフックを使う場合は、次を引用してください：

```bibtex
@software{on9z_agent_lessons_2026,
  author  = {{ON9z}},
  title   = {agent-lessons: Failure modes and mechanism-building in agent collaboration},
  year    = {2026},
  version = {1.8.1},
  url     = {https://github.com/ON9z/hoh-lun-ong-gow},
  note    = {32 engineering guidelines, an installer, and a commit hook; a case series, not a benchmark}
}
```

機械可読メタデータは [`CITATION.cff`](CITATION.cff) にあります。

---

## ライセンス

[`LICENSE`](LICENSE) を参照してください。

---
