# Pal Breeding Planner

[English](README.md) | [日本語](README.ja.md)

Palworldのゲーム内で利用できる配合検索Modです。ゲームを離れることなく、目的のPalを選択して、そのPalを生み出せる直接の親組み合わせを確認できます。

[Steam Workshopからインストール](https://steamcommunity.com/sharedfiles/filedetails/?id=3767920270)

> **開発状況：継続開発中**
>
> 現在のリリースでは、信頼できる一世代の直接配合検索を中心に提供しています。高度な絞り込み、所持Palを考慮した推薦、複数世代の配合ルートは今後のアップデートで追加する予定です。

## 開発の背景

一般的な配合表は、ゲームとは別にブラウザや表計算ソフトで確認する必要があります。Pal Breeding Plannerは検索機能をPalworld内に組み込み、プレイを中断せずに配合候補を確認できるようにするために開発しました。

Luaによるランタイム処理とUnreal Engine製のインターフェースを組み合わせています。配合データはバージョン管理されたゲームデータのスナップショットから生成し、再現性と整合性を確認できるマニフェストとともにパッケージ化します。

## 現在の機能

- `F8`キーによるゲーム内画面の開閉
- 名前による対象Palの検索
- 選択したPalを生み出せる直接の親組み合わせ一覧
- 親の性別条件と特殊配合の表示
- 重複結果の除去と安定した順序での表示
- ゲームの現在の表示言語に応じたPal名（取得できない場合は英語名）
- 外部Webサービスを必要としない同梱データでの動作

## 使い方

1. Workshop版UE4SSをインストールします。
2. [Steam WorkshopのPal Breeding Planner](https://steamcommunity.com/sharedfiles/filedetails/?id=3767920270)をサブスクライブします。
3. Palworldを起動してワールドを読み込みます。
4. `F8`キーを押して配合検索画面を開きます。
5. 配合したいPalを検索して選択します。
6. 利用可能な親の組み合わせと性別条件を確認します。

もう一度`F8`キーを押すと画面を閉じられます。

## 対応バージョンとデータ範囲

| 項目 | 現在のソーススナップショット |
| --- | --- |
| Modバージョン | 0.1.0 |
| Palworldバージョン | v1.0.1 |
| SteamビルドID | 24181527 |
| ランタイム依存関係 | Workshop版UE4SS（`UE4SSExperimentalPW`） |
| Pal | 288 |
| 検索対象バケット | 286 |
| 配合レシピ | 41,617 |
| 特殊配合 | 184 |

配合データは特定のゲームビルドに対応しているため、Palworldのアップデート後には互換性と検索結果を再検証する必要があります。

## 現在の対象範囲

現時点では、一体の対象Palに対する逆引きを行い、一世代で成立する直接配合のみを表示します。プレイヤーが所持しているPalの読み取りや、再帰的な配合経路の計算にはまだ対応していません。

ショートカットキーは現在`F8`固定です。また、読み込まれたマップ内でMod Actorが利用できる必要があります。

## アーキテクチャ

```mermaid
flowchart LR
    Snapshot[固定CSVスナップショット] --> Generator[Pythonによる検証と生成]
    Generator --> Data[決定的なLuaデータ]
    Data --> Query[Lua検索レイヤー]
    Query --> Bridge[UE4SSランタイム連携]
    Bridge --> UI[Unreal Engine UI]
```

- Pythonジェネレーターは、ID、参照関係、性別値、特殊配合フラグ、重複レコードを検証してからランタイムデータを生成します。
- 元データと生成物のSHA-256をマニフェストに記録し、再現性を確認できます。
- Luaはランタイム連携、配合検索、重複除去、安定した並び順を担当します。
- Unreal Engineアセットはゲーム内画面を提供し、アセット整合性マニフェストで管理します。
- 開発パッケージ作成スクリプトは生成済みデータを検証してから、LuaランタイムとCook済みLogicModを統合します。

## ディレクトリ構成

```text
src/lua/                         # ランタイムエントリーポイントと検索ロジック
data/release/<steam-build-id>/   # 固定されたリリースデータ
generated/lua/                   # 生成済みランタイムデータと整合性マニフェスト
unreal/Content/Mods/             # プロジェクト固有のUnreal Engineアセット
scripts/                         # データ生成、アセット同期、パッケージ作成
workshop/                        # Steam Workshopメタデータテンプレート
```

容量の大きいUnreal EngineアセットはGit LFSで管理しています。Palworld Modding Kit、第三者ツール、Cook済みパッケージ、ローカルのWorkshopメタデータはリポジトリに含めていません。

## 開発

### 必要環境

- Python 3.10以降
- PowerShell
- Git LFS
- Palworld Modding Kit
- ランタイム確認用のWorkshop版UE4SS

### ランタイムデータの再生成

```bash
python scripts/generate_lua_breeding_data.py
```

ジェネレーターは固定されたリリースデータを読み込み、構造と参照関係を検証したうえで、LuaデータとSHA-256マニフェストを決定的に再生成します。

### Unrealアセットの同期

`PAL_MODDING_KIT_ROOT`を設定するか、同期スクリプトに`-ModdingKitRoot`を渡してください。

```powershell
./scripts/sync_to_moddingkit.ps1
./scripts/sync_from_moddingkit.ps1
```

`sync_to_moddingkit.ps1`はハッシュを確認してから、リポジトリ固有のアセットをローカルModding Kitへ復元します。`sync_from_moddingkit.ps1`は更新したプロジェクト固有アセットを取り込み、アセットマニフェストを更新します。

### 開発パッケージの作成

外部のModding KitツールチェーンでLogicModをCookした後に実行します。

```powershell
./scripts/build_dev_package.ps1 -LogicModPath <path-to-cooked-pak>
```

ローカル開発パッケージを作成し、含まれる各ファイルのサイズとSHA-256を記録します。Steam Workshopへの正式な公開は別のリリース手順です。

## ロードマップ

- 高度な絞り込みとユーザーが選べる並び順
- プレイヤーが所持しているPalを使える組み合わせの優先表示
- 二世代・三世代の配合ルート計算
- 対応するPalworldリリースに合わせた配合データの更新と検証

ロードマップは開発予定を示すものであり、リリース日や未公開ゲームバージョンとの互換性を保証するものではありません。

## ライセンスと免責事項

オリジナルのソースコードおよびプロジェクト固有のアセットは、[MIT License](LICENSE)のもとで公開しています。ライセンス条件に従い、利用、改変、再配布が可能です。

Pal Breeding Plannerは非公式のコミュニティプロジェクトであり、Pocketpair株式会社との提携や同社による承認を受けたものではありません。Palworldに関連する名称、商標、ゲームデータ、第三者アセットの権利は、それぞれの権利者に帰属し、本ライセンスの対象には含まれません。
