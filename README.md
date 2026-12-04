# AI活用定点観測(旧: Claude Code 便利帳)

Claude Code・AIコーディングツールの実用Tipsから、生成AI業界の動き、AIをめぐる考え方までを毎朝自動で集める「AI活用定点観測」の静的ミラーです。2026年12月に「Claude Code 便利帳」から作り替えました。

- 閲覧サイト: GitHub Pages(`https://matsushima-ui.github.io/claude-code-benricho/`)
- ライブ版(元データ・評価・分野の管理): [claude.ai上のArtifact](https://claude.ai/code/artifact/3609a89d-43be-4a17-b740-a53c09852672)
- 姉妹サイト: [ニュース定点観測(matsushima-ui/news-desk)](https://github.com/matsushima-ui/news-desk) — 同じ仕組みで動いています

## 構成

- `data.json` — Artifactのデータベースから同期したスナップショット(categories + articles)
- `generate.py` — `data.json` を読み込み、`index.html` を静的に書き出すスクリプト
- `index.html` — 生成された静的サイト本体(ブラウザ側での読み込み処理なし)
- `data/tips.json` — 旧「Claude Code 便利帳」時代のデータ(今後は更新しません)

## データ形式(data.json)

```json
{
  "syncedAt": "2026-12-05T23:05:00.000Z",
  "categories": [
    { "id": "cat-claude-code", "name": "Claude Code", "order": 1 }
  ],
  "articles": [
    {
      "categoryId": "cat-claude-code",
      "kind": "tips | news | concept",
      "title": "見出し",
      "url": "https://...",
      "source": "発信元",
      "publishedAt": "2026-12-05T00:00:00.000Z",
      "summary": "1〜2文の要約"
    }
  ]
}
```

- `kind`: `tips` = 実用Tips、`news` = ニュース、`concept` = 考え方・論考
- Artifact上で ✕(興味なし)評価された記事は同期時に除外されます

## 更新方法(自動)

1. **毎朝の自動収集**(UTC 22:00 頃) — 分野ごとに最新情報を検索し、Artifactのデータベースに追加します。
2. **毎日のGitHub同期**(UTC 23:00 頃) — Artifactから全件を取得して `data.json` を書き出し、`python3 generate.py` で `index.html` を再生成し、差分があれば自動でcommit・pushします。

手動で再生成したい場合は、`data.json` を編集してから次を実行してください。

```bash
python3 generate.py
```
