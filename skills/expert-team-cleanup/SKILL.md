---
name: expert-team-cleanup
description: 清理当前工作目录下 expert-team 遗留的过期工作产物——扫描各任务根目录的 .expert-team/artifacts/，把超过 7 天未更新、且任务已不活跃的专家报告归档到 .expert-team/archive/，并报告归档区可二次清理的旧批次。仅通过 /expert-team-cleanup 触发，模型不得自动调用，只可向用户建议；看到 .expert-team 目录、过期文件或用户抱怨目录变乱时，仅可作为建议时机，不构成自动调用依据。不适用：清理 out/、.zcode/ 等其他产物目录；直接删除未归档内容；全盘或 home 目录扫描。
---

# expert-team 过期产物清理

专家团的每份报告都会落在任务根目录的 `.expert-team/artifacts/` 下，任务收尾后不会自动消失。本 skill 负责把这些**已收尾任务**的过期产物收进归档区，保持工作目录干净。

**只归档、不直接删除。** 归档区的二次清理（purge）必须由用户明确点头。

## 触发边界

- 只响应 `/expert-team-cleanup`（或用户明确说“清理 expert-team 产物/归档旧报告”）。
- 扫描范围是**当前工作目录**（可用 `--root` 指定），不做全盘扫描；`--root` 指向 home 或 `/` 时脚本直接拒绝。
- 不碰 `.expert-team/` 之外的任何文件（`out/`、`.zcode/`、`combo_brief.md` 都不归本 skill 管）。

## 安全线

违反下列任一条都可能让用户丢掉正在用的报告，所以写成硬条件：

1. **活跃任务整目录跳过。** 台账 `expert_team_state.md`（在 `.expert-team/` 或其父目录）最近 7 天内有更新，或台账里出现 `状态：待派/进行中/返工中/BLOCKED` 标记，都判定为活跃——产物一个都不动，只在报告里列出。
2. **台账永不归档。** 它是产物与任务的唯一对应线索，体积极小，留着比删掉有价值。要清理由用户自己决定。
3. **默认 dry-run。** `scan`/`archive`/`purge` 不带 `--yes` 只输出将要做什么；`archive` 之后才算真正改动文件。
4. **`--force` 只用于用户明确说“这个任务我不要了，强制归档”**，不得自行加。
5. **不执行写类 git 命令。** 只用 `git ls-files` 只读检测产物是否被追踪，把归档带来的工作区变更告诉用户，提交与否由用户决定。

## 流程

脚本与本文同目录，纯标准库，用 `python3 -I` 运行。

### Step 1 扫描（只读）

```bash
python3 -I scripts/clean_expert_team.py scan
```

需要时加 `--root <目录>` 或 `--days <N>`（默认 7 天）。

### Step 2 汇报并等确认

把扫描结果压成一张表呈现给用户：每个 `.expert-team` 的判定（可归档 / 跳过及原因）、过期文件数、最旧文件时间、归档目标。**不要**把文件清单原样贴满屏，超过 5 个就只说数量和最早几个。然后问一句是否执行归档。

### Step 3 执行归档

用户确认后（这是本 skill 唯一会改动文件的步骤）：

```bash
python3 -I scripts/clean_expert_team.py archive --yes
```

产物移动到 `.expert-team/archive/<今天日期>/`，目录结构相对 `artifacts/` 保留，同名冲突自动加 `-2` 后缀。完成后把移动数量、归档路径、以及“哪些文件被 git 追踪（工作区会出现删除+新增）”告诉用户。

### Step 4 归档区二次清理（可选）

如果报告里显示归档区存在超过阈值（默认 30 天）的批次，且用户明确说“连归档一起清”：

```bash
python3 -I scripts/clean_expert_team.py purge --days 30          # 先看清单
python3 -I scripts/clean_expert_team.py purge --days 30 --yes    # 用户确认后执行
```

purge 只删除 `.expert-team/archive/` 内的内容，删空后的批次目录一并移除。**没有用户明确指令不得运行 `--yes`。**

## 判定口径

| 情况 | 判定 |
|---|---|
| 无台账，产物 mtime 超阈值 | 过期，可归档 |
| 有台账，台账 mtime 在阈值内 | 活跃，跳过 |
| 有台账，台账超阈值但含活跃状态标记 | 活跃（保守判定），跳过；用户坚持则 `--force` |
| 有台账，台账超阈值且无活跃标记 | 任务已收尾，过期产物可归档 |
| 产物 mtime 在阈值内 | 保留，不归档 |

## 输出示例

```text
[扫描] /home/me/proj（阈值 7 天，今天 2026-12-14）

[1/2] /home/me/proj/.expert-team
  产物 12 个，最旧 21 天前（2026-11-23）
  台账 19 天前更新，无活跃标记 → 任务已收尾
  可归档 9 个：1-coder-T1.md、2-reviewer-T1.md …（另 7 个）

[2/2] /home/me/proj/feature-x/.expert-team
  产物 4 个
  台账 1 天前更新 → 活跃任务，跳过

[汇总] 可归档 9 个文件，跳过 1 个活跃目录
[下一步] python3 -I scripts/clean_expert_team.py archive --yes
```

退出码：`0` 无待处理或已成功执行；`1` 有待处理项但停在 dry-run；`2` 参数/路径错误。

## 边界情况

- `.expert-team/` 下没有 `artifacts/`：报告目录存在但为空，不做任何事。
- 产物路径是符号链接：移动链接本身，不触碰链接目标。
- 工作目录不是 git 仓库：跳过 git 追踪检测，不报错。
- 归档目标已存在同名文件：加 `-2`、`-3` 后缀，绝不覆盖。
