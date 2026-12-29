# Powertools Subagent Policy

一个用于 **Antigravity** 的全局本地插件：通过 **常驻规则（`rules/AGENTS.md`）+ `PreToolUse` Hook 硬拦截（`hooks.json`）**，将所有代码、研究、测试与通用子智能体委派统一强制路由至 **Powertools MCP** 外部子智能体（`agy-powertools_external`），并拦截原生子智能体工具调用（仅豁免内置 `browser` 与 `image-generator`）。

## 前置条件

- 已安装 **Antigravity**
- 已安装并启用 **[agy-powertools](https://github.com/WhiteBr1ck/agy-powertools)**，且在 Powertools 设置中开启外部子智能体（`externalSubagents: true`）
- 本机可用 `/usr/bin/python3`（用于执行 `PreToolUse` Hook 脚本；如系统路径不同，可调整 `hooks.json` 中的 Python 路径）

## 安装与更新

将本仓库克隆到 Antigravity 全局插件目录即可，插件默认启用、无需手动编辑 `config.json`：

```bash
git clone git@github.com:vivien8261/agy-powertools-subagent-policy.git \
  ~/.gemini/config/plugins/powertools-subagent-policy
```

或使用 HTTPS：

```bash
git clone https://github.com/vivien8261/agy-powertools-subagent-policy.git \
  ~/.gemini/config/plugins/powertools-subagent-policy
```

后续更新：

```bash
git -C ~/.gemini/config/plugins/powertools-subagent-policy pull --ff-only
```

## 核心策略（`rules/AGENTS.md`）

1. **主副代理分工（Orchestrator-First）**
   - 主 Agent 仅负责架构设计、任务拆解、契约/方案决策、结果审查整合及极简修改（1–3 行）。
   - 所有实质性编码、重构、测试、多文件排查与重复性工作均主动委派给 `agy-powertools_external`，独立切片优先并行派发（`async: true` + `external_wait_workers`）。
2. **步数预算与任务拆解**
   - 显式传递 `maxSteps`：常规单点排查/局部修改分配 `15–20` 步，深度调研/跨文件改造分配 `25–32` 步（Direct-API 硬上限为 `32`），避免省略参数回退到默认 `12` 步。
   - 提示词强制要求单步并行调用工具或批量命令检索，禁止逐文件串行试探。
   - 跨模块复杂排查拆分为 `2–3` 个互不重叠的窄子任务并行派发（以 `~20` 步内闭环为软目标）。
   - 约 `75%` 步数触发主动检查点（输出已核实结论 + 精确路径 + 剩余未核查清单）；触发截断后禁止强行下结论，应续步补齐或明示未核查范围。
3. **执行权限统一（`full-access`）**
   - 调用 `agy-powertools_external`（无论调研、排查还是修改代码）一律显式传入 `permission: "full-access"`，禁止传入 `read-only` 或 `workspace-exec`（只读意图通过提示词约束；仅当 Direct-API 目标明确拒绝 `full-access` 时回退至 `workspace-exec`）。
4. **防崩溃与防超时护栏（写入每次子代理提示词）**
   - **工作区优先软约束**：仅提醒优先在当前项目工作区内操作、不要随意修改无关系统或用户目录文件，临时文件优先放 `./.tmp/` 并在结束后清理，避免硬性路径禁令触发底层拦截。
   - **禁止无限制慢查询与长耗时命令**：数据库排查优先读模型和迁移文件，查询强制 `LIMIT` / `EXPLAIN` / 短超时；预期超过 `30` 秒的命令不直接执行，先向主 Agent 汇报方案。
   - **防超时丢进度**：多步骤复杂排查在关键节点将中间结论简要写入 `./.tmp/<task>-progress.md`。

## Hook 硬拦截矩阵（`hooks.json` + `scripts/guard-native-subagent.py`）

`PreToolUse` Hook 匹配 `^(invoke_subagent|define_subagent)$`，在工具调用层强制执行以下策略：

| 工具调用 | `TypeName` | 决策 | 说明 |
| --- | --- | --- | --- |
| `define_subagent` | 任意 | `deny` | 禁止创建原生自定义子智能体 |
| `invoke_subagent` | `browser` | `allow` | 豁免：内置交互式浏览器自动化 |
| `invoke_subagent` | `image-generator` | `allow` | 豁免：内置图像生成与编辑 |
| `invoke_subagent` | `self` / `research` / 其他 | `deny` | 强制拦截并提示改用 `agy-powertools_external` |

## 目录结构

```text
powertools-subagent-policy/
├── plugin.json                     # 插件清单
├── hooks.json                      # PreToolUse Hook 注册
├── rules/
│   └── AGENTS.md                   # 全局常驻规则
└── scripts/
    └── guard-native-subagent.py    # 原生子智能体硬拦截脚本
```

## 管理与卸载

- **启停**：在 Antigravity 的 **Customizations / Plugins** 中找到 **Powertools Subagent Policy** 一键启用或停用。
- **卸载**：直接删除插件目录即可：

```bash
rm -rf ~/.gemini/config/plugins/powertools-subagent-policy
```
