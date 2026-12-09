# ClaudeSweeper · 克劳德清道夫

**Claude 环境检测与修正** — 面向 macOS 的端到端 Claude 运行环境体检、隔离审计、本机状态维护与零泄露网络配置修正 Agent Skill（内置 `claude-sweeper` 技能）。

![Platform](https://img.shields.io/badge/platform-macOS-lightgrey)
![Python](https://img.shields.io/badge/python-3.9%2B-blue)
![Clash Verge](https://img.shields.io/badge/Clash%20Verge-Mihomo%20TUN-purple)
![License](https://img.shields.io/badge/license-MIT-green)

---

## 核心特性

- **先只读、后确认、再写入**：默认只读体检，所有系统、代理或本机状态修改均须经过用户明确同意（Approval Gate），修改前自动完整备份。
- **7 阶段标准化运维流水线**：覆盖系统地区/时区、本机 Claude Code / Claude Desktop 状态、Clash Verge（Mihomo TUN）分流规则与 DNS/UDP 泄露核查，以及 `https://ip.net.coffee/claude/` 出口质量检测。
- **零泄露原子热重载**：修改 Clash Verge 配置前强制执行 YAML 干跑校验（`verge-mihomo-alpha -t`）与 JS 语法检查（`node --check`），通过本地 Unix Socket 执行 `PUT /configs?force=true` 原子热重载，**不关闭 TUN、不重启核心**，消除直连空窗期。
- **精细化隔离与防干扰**：
  - `CLAUDE-PROXY` 策略组剔除 `DIRECT`，覆盖官方 7 域名 + 7 第三方关联服务域名 + GCP 关联段 + 5 关键词 + 6 桌面进程名 + 14 组 `#CLAUDE-PROXY` DNS 策略；
  - 配套微信等国内纯 IP 大文件应用进程直连与国内 DoH 策略（含 iOS Shadowrocket `IP-ASN` 方案），互不干扰。
- **本机状态安全清理**（集成并致谢 [`suyuan2022/suyuan-skill/claude-cleanup`](https://github.com/suyuan2022/suyuan-skill/tree/423473db6b618c7e040f1a5a6879bc83e69e8b3b/claude-cleanup)）：窄白名单、完整备份校验、仅移入时间戳废纸篓（永不永久删除）、严格保护 `projects` / `sessions` / `skills` / `plugins` / `hooks` / `settings.json` 与遥测继承。

---

## 7 阶段流水线架构

```mermaid
flowchart TD
    S0["Stage 0: 安全与执行者预检<br/>(Claude Code 自身仅限只读)"] --> S1["Stage 1: 系统地区与时区核查<br/>(Locale / Languages / Timezone)"]
    S1 --> S2["Stage 2: 本机 Claude 状态只读审计<br/>(claude_cleanup.py --audit)"]
    S2 --> S3["Stage 3: Clash Verge / DNS / UDP / TUN 审计<br/>(clash_claude_guard.py --audit)"]
    S3 --> S4["Stage 4: 出口质量与分流检测<br/>(https://ip.net.coffee/claude/)"]
    S4 --> S5{"Stage 5: 用户确认门<br/>(Approval Gate)"}
    S5 -->|仅审计 / 无需修改| S7["Stage 7: 输出验收报告"]
    S5 -->|用户明确同意修复项| S6["Stage 6: 备份 → 受控修改 → 零泄露原子热重载<br/>(claude_cleanup.py / clash_claude_guard.py --reload)"]
    S6 --> S7
```

---

## 目录结构

```text
.
├── README.md
├── CHANGELOG.md
├── LICENSE
├── .gitignore
└── claude-sweeper/
    ├── SKILL.md                          # Agent Skill 主指令与 7 阶段流水线规范
    ├── references/
    │   └── clash-network-rules.md        # Clash Verge / DNS / UDP / WebRTC / 小火箭排障手册
    └── scripts/
        ├── claude_cleanup.py             # macOS 本机 Claude 状态审计、备份与废纸篓清理脚本
        └── clash_claude_guard.py         # 地区/时区 + Mihomo 规则/DNS/UDP 审计与原子重载脚本
```

---

## 快速开始

### 1. 作为 Agent Skill 安装

将 `claude-sweeper/` 目录复制到对应 Agent 的全局技能目录即可自动发现：

```bash
# Antigravity
cp -R claude-sweeper ~/.gemini/config/skills/claude-sweeper

# Claude Code / Codex（按需选用）
cp -R claude-sweeper ~/.agents/skills/claude-sweeper
```

安装后在对话中直接触发：
- `/claude-sweeper` — 执行完整 7 阶段体检与受控修正
- `/claude-sweeper 仅质量检测` — 只读体检（地区/时区 + 网络/DNS/UDP 审计 + `ip.net.coffee` 出口质量检测）

### 2. 命令行独立使用（Python 3.9+ 标准库，零外部依赖）

```bash
# 1) 只读审计：地区/时区 + Clash Verge 规则/DNS/UDP/TUN + 实时连接泄露扫描
python3 claude-sweeper/scripts/clash_claude_guard.py --audit

# 2) 只读审计：本机 Claude Code / Claude Desktop 缓存、日志、遥测与保护目录
python3 claude-sweeper/scripts/claude_cleanup.py --audit

# 3) 交互式本机状态清理（完整备份 + 最终 CONFIRM 确认 + 仅移入废纸篓）
python3 claude-sweeper/scripts/claude_cleanup.py

# 4) 修改 Clash Verge 配置后执行：YAML/JS 预校验 + 零泄露原子热重载 + 自动复检
python3 claude-sweeper/scripts/clash_claude_guard.py --reload
```

---

## 安全与合规声明

- 本项目**仅用于**本机环境排障与状态维护、保持代理与 DNS 出口一致性、防止配置切换时的意外流量/DNS/UDP 泄露。
- **不用于**规避封禁、支付检查、设备或 IP 信誉、浏览器指纹或任何平台风控。
- 严禁让正在运行的 Claude Code 自身直接修改 `~/.claude` 目录；涉及本机写盘操作请切换至普通终端或其他 Agent 执行。

---

## 致谢与许可

- 本机状态安全清理模块基于并致谢 [suyuan2022/suyuan-skill (`claude-cleanup`)](https://github.com/suyuan2022/suyuan-skill/tree/423473db6b618c7e040f1a5a6879bc83e69e8b3b/claude-cleanup)。
- 出口质量检测参考 [ip.net.coffee/claude](https://ip.net.coffee/claude/)。
- 本项目基于 [MIT License](./LICENSE) 开源。
