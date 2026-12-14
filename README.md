# Awesome Quant · 本地可筛选索引

在线版：**https://huiihao.github.io/awesome-quant-index/**（同一份 `index.html`，也可离线打开）

[![界面截图](shots/04-recent.png)](https://huiihao.github.io/awesome-quant-index/)

把 [wilsonfreitas/awesome-quant](https://github.com/wilsonfreitas/awesome-quant) 的 README（754 个条目、19 个分区、63 种标签）解析成一个**离线单文件索引**：可搜索、可多条件筛选、可按「最近改动」排序，并保留每个条目在上游分区里的位置。

打开方式：双击 `index.html`（无需服务器、无需联网、数据已内嵌）。

## 界面

| 操作 | 效果 |
| --- | --- |
| 搜索框 / 按 `/` | 空格分词、AND 匹配，命中范围 = 名称 + 描述 + 标签 + 域名 + GitHub 仓库名（分区名不进搜索，用左侧点选） |
| 左侧分区 | 单选；再点一次取消 |
| 标签 chip | **多选，OR 逻辑**（选 Python + Rust 得到两者并集），可在卡片上直接点标签回填筛选 |
| 仅含 GitHub 仓库 | 645/754 条有 GitHub 仓库链接，勾上后排除纯网站/文档条目 |
| 隐藏商业服务与归档项目 | 排除 `Commercial & Proprietary Services` 与 `Historical & Archived Projects` 两个目录式分区（81 + 14 = 95 条，只剩 659） |
| 排序 | 上游列表顺序（默认）· 最近改动 · 名称 A–Z · 按分区 · 按 star（未跑 `enrich_github.py` 时该选项置灰） |
| 复制视图链接 | 把当前筛选条件写进 URL hash，粘给别人打开就是同一个视图 |
| 点击卡片 / 展开 | 打开条目链接；描述超过 150 字符时出现「展开」 |

## 文件

| 文件 | 作用 |
| --- | --- |
| `index.html` | **成品**，单文件离线索引（数据内嵌，约 350 KB） |
| `data/projects.json` | 结构化数据：分区、标签、描述、域名、GitHub 仓库、分区内位置、最后改动时间 |
| `data/projects.csv` | 同上，Excel / pandas 可直接读（UTF-8 BOM） |
| `data/blame.txt` | `git blame --line-porcelain` 原始输出，用于「最近改动」 |
| `README.upstream.md` | 上游 README 快照（158 KB，构建的唯一真相源） |
| `build.py` | 解析 + 校验 + 生成（纯标准库，无依赖） |
| `template.html` | 界面模板，`__DATA__` 占位符替换为 JSON |
| `enrich_github.py` | 可选：抓 star / 归档 / 最后 push，写入 `data/github_meta.json` |
| `refresh.sh` | 一条命令：拉上游 → 重算 blame → 重建 |
| `.github/workflows/refresh.yml` | 每周一自动跑 `refresh.sh`，有变化就提交（Pages 随之更新） |
| `verify.py` | Playwright 冒烟测试（条目数、搜索、筛选、hash 往返、无 JS 报错） |
| `shots/` | 界面截图（README 里那张） |
| `upstream/` | 上游仓库克隆（14 MB），供 `refresh.sh` 增量拉取与 blame；删掉也能跑，脚本会重克隆 |

## 刷新

```bash
./refresh.sh                      # 拉上游 + 重算 blame + 重建
python enrich_github.py           # 可选，需 GITHUB_TOKEN（无 token 只有 60 次/小时）
python build.py                   # 把 enrich 的结果折进 index.html
python verify.py                  # 可选，需要 playwright + chromium
```

已经配置了 GitHub Actions：每周一 03:00 UTC 自动重新拉取上游并重建，列表没变就不提交。也可以在 Actions 页面手动 `workflow_dispatch`。

## 数据口径与已知局限

- **「改动」不是「收录日期」**。它来自 `git blame` 该行的最后一次提交时间，只是新鲜度提示。上游 2026-03-28 做过一次 `Complete category-first README reorganization`，把整份文件重排，因此大量旧条目被压到这一天（336/754）；2026-09-13、2026-10-19 也有批量编辑，会把日期整体抬高。
- **上游列表顺序不是时间顺序**。曾以为新条目插在分区顶部，实测不成立：MCP 类条目在 `Trading & Backtesting` 里位于 #148/170、#164、#166、#167、#170，在 `Numerical` 里是 #25/25；而 `Kaspar-HFT` 等新项目却在 #1。所以**不要用位置推断新旧**，用「最近改动」排序。
- 标签只取条目开头反引号包裹的部分，描述正文里出现的 `` `xxx` `` 不计入；已合并重复写法：`CPP`→`C++`、`CSharp`→`C#`、`Golang`→`Go`、`Pine Script`→`Pine`。
- 15 条 Rmetrics 子包是缩进条目，解析时挂到父条目（`↳ parent`），筛选与排序都按独立条目处理。
- `Related Lists` 分区只有 2 条（`awesome-sec-filings`、`convexfi`），是别的 awesome 列表链接，不是项目；`Commercial & Proprietary Services` 里 19 条使用 "permanent free tier" 一类措辞，属服务自荐入口，不是开源项目。
- 本索引只做「搬运 + 结构化」，**不评估项目质量**；`docs/choosing-backtesting.md` 里那六条自查（lookahead / survivorship / 成本与成交 / 组合规则 / 样本外 / 可复现）仍要自己过。

## 研究员用法

1. 勾「隐藏商业服务与归档项目」→ 只剩 659 条代码/文档类条目。
2. 搜 `backtest` 得 113 条，按分区切到 `Trading & Backtesting`（73 条），再点标签收窄（+`Python` → 65）。
3. 想看有什么新东西：排序切「最近改动」，2026-11-14 那批 12 条是上游最新一轮收录。
4. 找因子研究工具：分区 `Factor Analysis`（16 条）+ 排序「最近改动」，能看到 2026 年涌入的一批验证类工具（DSR/PBO/CSCV、多重检验、截面泄漏检测）排在经典 `alphalens` 前面。

## 来源与许可

- 数据来自 [wilsonfreitas/awesome-quant](https://github.com/wilsonfreitas/awesome-quant) 的 `README.md`。上游仓库没有附带 LICENSE 文件，条目内容、描述与链接的版权属于原作者及各项目作者；本项目只对公开列表做结构化整理、本地检索与链接引用。
- 本项目的脚本、模板与生成的索引文件以 MIT 许可发布，见 [LICENSE](LICENSE)。
- 发现条目错误（链接失效、描述过时、分类不当）请优先到**上游**提 PR —— 本地改动会在下一次 `refresh.sh` 时被覆盖。这个仓库只修解析和界面问题。
