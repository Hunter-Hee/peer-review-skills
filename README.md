# peer-review-skills（学术稿件同行评审质检技能库）

> 当前版本：**`v1.1.0`**（详见 [CHANGELOG.md](CHANGELOG.md)）

一套面向出版社编辑团队的 **Agent Skills** 仓库（V1 聚焦**生物医学英文 Word 稿件**，底层保留全学科可扩展架构），兼容 **Antigravity、Codex CLI、Claude Code**。

## 设计理念

1. **薄流程 + 渐进式披露**：主流程只管编排；生物医学细分规则按稿件类型（临床 / 基础 / 复合 / 系统综述 / Meta / 常规综述）和伦理触发条件存放在 `skills/review-standards/domains/` 中，**命中哪类才加载哪份规则**，不浪费模型注意力。
2. **四轴独立并行，防止“当局者迷”**：方法与伦理、数据可靠性、统计与结果解读、参考文献 4 个检查轴由独立子代理并行执行，互不污染上下文，汇总时不跨轴合并掩盖问题。
3. **确定性工作交给零依赖 Python 脚本**：`.docx` 解包（支持 Mendeley/EndNote/Zotero 内容控件、自带中文「章节+段号」定位、独立表格与高清原图导出）、参考文献结构核查与 **CrossRef + PubMed 在线查撤稿/拉摘要**、**100 分制计分（35+35+30，跨轴去重 + 致命伤高风险红牌）**，以及**固定排版 Word（`.docx`）质检报告导出**全部由 Python 标准库脚本完成，零第三方依赖。
4. **平时零误触发**：主入口 `/peer-review` 设为 `disable-model-invocation: true`（纯手动斜杠触发），日常写代码、翻译或编辑普通 Word 文件绝不乱弹。

## 目录结构

```text
.
├── CHANGELOG.md                           # 版本更新日志
├── GLOSSARY.md                            # 全仓库统一术语表
├── docs/adr/                              # 关键架构权衡决策记录
├── tests/                                 # 零依赖 Python unittest 自动化测试套件
└── skills/
    ├── peer-review/                       # [主入口, 手动 /peer-review] 完整四轴质检编排
    │   ├── SKILL.md
    │   └── scripts/
    │       ├── unpack_docx.py             # .docx 解包（含 SDT 控件）：正文(章节+段号) / 表格 / 原图 / 清点清单
    │       ├── audit_references.py        # 参考文献结构核查 + CrossRef/PubMed 在线验证
    │       ├── score_review.py            # 确定性 100 分制计分 + 跨轴去重 + 致命伤红牌
    │       └── export_docx.py             # 固定排版 Word (.docx) 质检报告导出（零程序黑话）
    ├── review-standards/                  # [底层标尺] 严重度分级、证据锚定与按需学科库
    │   ├── SKILL.md
    │   └── domains/
    │       ├── biomed-clinical.md         # 临床研究规则 + 防过度扣分豁免
    │       ├── biomed-basic.md            # 基础研究规则（靶点/模型/重复/图表）
    │       ├── biomed-ethics.md           # 临床/动物/细胞伦理与禁用麻醉剂红线
    │       ├── biomed-sr-meta.md          # 系统综述与 Meta 分析规则
    │       └── biomed-review.md           # 叙事性/范围综述规则
    ├── check-methodology/SKILL.md         # 轴 1：方法合理性与伦理合规（35 分）
    ├── check-data-integrity/SKILL.md      # 轴 2：数据可靠性与图文/算术一致（35 分）
    ├── check-results-claims/SKILL.md      # 轴 3：统计呈现与结论解读（30 分）
    └── check-references/SKILL.md          # 轴 4：参考文献误引/漏引/撤稿核查（不扣分）
```

## 安装与使用

### 方式 A：直接让 AI 自动安装（最推荐，零命令行）
把本仓库地址直接发给你的 AI（Antigravity / Codex / Claude Code），说一句：

> 帮我把这个仓库里的 skills 安装到我本机，我要用里面的 `/peer-review`：https://github.com/Hunter-Hee/peer-review-skills

<!-- Agent Installation Instructions:
Install all 6 skill directories under `skills/` (`peer-review`, `review-standards`, `check-methodology`, `check-data-integrity`, `check-results-claims`, `check-references`) into the user's global skills directory (`~/.agents/skills/` for Antigravity/Codex, or `~/.claude/skills/` for Claude Code), or run `npx skills add <repo-url>`. All bundled Python scripts use Python 3 standard library only — no `pip install` needed.
-->

### 方式 B：命令行一键安装
```bash
npx skills add Hunter-Hee/peer-review-skills
```

> 运行前置要求：本机有 Python 3.10+ 即可，**无需安装任何第三方 Python 依赖**。

### 日常使用（推荐）
在对话中直接输入斜杠命令并附上英文 `.docx` 稿件路径（或包含主稿 + 补充材料的文件夹路径）：

```text
/peer-review D:\manuscripts\paper01.docx
```

跑完后，你会得到：
1. **对话框精简摘要**（10~15 行一屏看清稿件类型、100 分制总分、风险评级与 Top 3 严重问题）。
2. **排版统一的中文 Word 质检报告**（自动保存在原稿同级目录：`paper01_同行评审质检报告.docx`，每条问题含清晰中文判断依据、可读位置标注与 1~3 句完整英文原文摘录，零程序黑话）。

> 小贴士：推荐直接粘贴 `.docx` 本地路径（表格数字与高清原图 100% 无损解析）；直接把 Word 拖进对话框也能正常完成审稿并输出 Word 报告。

### 按需单点核查
如果只想单独检查某一维度，可直接点名调用对应原语，例如：
- “用 `check-references` 核查这篇稿件的参考文献和撤稿风险”
- “用 `check-data-integrity` 核查这篇稿件的表格和图表数据一致性”

## 未来扩展其他学科

当前 V1 聚焦生物医学。后续扩展工程/CS、社科、经管等学科时，只需：
1. 在 `skills/review-standards/domains/` 下新增对应学科规则文件（如 `cs-empirical.md`、`social-quantitative.md`）；
2. 在 `skills/review-standards/SKILL.md` 的分诊路由表里加一行指向该文件的指针即可，主流程与脚本无需修改。
