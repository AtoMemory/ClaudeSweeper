---
name: claude-sweeper
description: >-
  在 macOS 上维护纯净、隔离、可验证的 Claude 运行环境，按标准化 7 阶段流水线执行：
  (1) 核查电脑地区与时区；(2) 本机 Claude Code / Desktop 状态只读审计、备份与可选清理；
  (3) Clash Verge（Mihomo TUN）规则、DNS 泄露、UDP/QUIC/IPv6 泄露审计；
  (4) 通过 https://ip.net.coffee/claude/ 检测出口 IP 质量与分流一致性；
  (5) 给出问题诊断与修复建议，仅在用户明确同意后修改相关工具或配置文件，并执行零泄露原子热重载与最终复检。
  不用于规避封禁或平台风控。
---

# ClaudeSweeper（克劳德清道夫）

一套面向 macOS 的 **端到端纯净 Claude 环境体检与维护流水线**，融合本机状态卫生（继承 \`claude-cleanup\`）、系统地区/时区核查、Clash Verge（Mihomo TUN）网络与 DNS/UDP 防泄露审计，以及 \`https://ip.net.coffee/claude/\` 出口质量检测。

> **合规边界与授权红线**：
> 1. **先只读、后确认、再写入**：Stage 1–4 全程只读，**未经用户明确同意，严禁修改任何系统设置、代理配置、浏览器或本机文件**。
> 2. **合规声明**：本 skill 仅用于本机排障与维护、核验代理/DNS/UDP 一致性、防止切换配置时的意外流量泄露；不用于规避封禁、支付检查、设备或 IP 信誉、浏览器指纹或任何平台风控。

---

## ClaudeSweeper（克劳德清道夫） 标准流水线（Stage 0 → Stage 7）

\`\`\`text
Stage 0: 执行环境与安全边界检查（若执行者为 Claude Code，仅限只读审计）
   ↓
Stage 1: 系统地区与时区核查（Locale / Languages / Timezone）
   ↓
Stage 2: 本机 Claude 状态只读审计（scripts/claude_cleanup.py --audit）
   ↓
Stage 3: 网络 / DNS / UDP / TUN 隔离审计（scripts/clash_claude_guard.py --audit）
   ↓
Stage 4: 出口质量与分流一致性检测（打开 https://ip.net.coffee/claude/）
   ↓
Stage 5: 【确认门 Approval Gate】输出诊断清单 + 修复建议，等待用户逐项确认
   ↓  （仅执行用户明确同意的项目）
Stage 6: 受控执行（先备份 → 本机清理/配置修改 → 零泄露原子热重载）
   ↓
Stage 7: 最终复检与验收报告（重跑只读审计 + 可选复测 ip.net.coffee）
\`\`\`

> 若用户只要求执行其中某一模块（例如“只检查网络”或“只清理本机缓存”），可按需跳至对应阶段，但仍须保留“先只读审计 → 确认门 → 备份后写入 → 复检”的安全闭环。

---

## 各阶段操作细则

### Stage 0：安全与执行者预检
- 如果当前执行者是 Claude Code 本身：**只允许执行只读审计（Stage 1–4）**，严禁让正在使用 \`~/.claude\` 的 Claude Code 修改该目录，提醒用户切换到普通终端或其他 Agent 执行写入。

### Stage 1 & Stage 3：地区/时区 + 网络/DNS/UDP 综合只读审计
运行随附只读脚本 [scripts/clash_claude_guard.py](./scripts/clash_claude_guard.py)：
\`\`\`bash
python3 scripts/clash_claude_guard.py --audit
\`\`\`
脚本一次完成以下只读核查：
1. **系统地区与时区**：\`readlink /etc/localtime\`、\`AppleLocale\`、\`AppleLanguages\`（识别是否存在 \`CN\` 地区或大陆时区）。
2. **策略组与规则**：核验 \`CLAUDE-PROXY\` 不含 \`DIRECT\`、26 条 Claude 规则完整加载、微信等国内大文件应用进程直连已生效。
3. **DNS / UDP / TUN 泄露核查**：核验 \`tun.strict-route: true\`、\`dns-hijack: any:53\`、\`fake-ip\`、\`dns_config.yaml\` 中 14 组 \`#CLAUDE-PROXY\` DNS 策略、订阅脚本无清空 \`nameserver-policy\` 隐患、当前节点 \`udp=true\` 状态。
4. **实时连接泄露扫描**：扫描 Mihomo \`/connections\`，确认 0 条 Claude 相关连接（TCP/UDP）绕过 \`CLAUDE-PROXY\`。

### Stage 2：本机 Claude 状态只读审计
运行随附脚本 [scripts/claude_cleanup.py](./scripts/claude_cleanup.py)：
\`\`\`bash
python3 scripts/claude_cleanup.py --audit
\`\`\`
核查 \`~/.claude\`、\`~/.claude.json\`、可再生缓存/日志、Claude Desktop 持久数据、遥测继承键（\`DISABLE_TELEMETRY\`、\`DISABLE_ERROR_REPORTING\`、\`CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC\`）、精简模式与时区。

### Stage 4：出口 IP 质量与分流检测（\`https://ip.net.coffee/claude/\`）
使用内置浏览器（如 \`browser\` subagent，或引导用户在常用浏览器中打开）访问：
- \`https://ip.net.coffee/claude/\`

收集并核对：
- 默认出口 IP 与 Cloudflare 出口 IP 是否一致（确认无分流漂移）；
- 出口 IP 归属地、ASN、住宅/机房属性与纯净度/风险评分；
- 结合 Stage 1 的系统地区与时区做一致性交叉提示。

### Stage 5：诊断汇总与用户确认门（Approval Gate）
将 Stage 1–4 发现的所有问题按类别整理成清晰报告，对照 [references/clash-network-rules.md](./references/clash-network-rules.md) 给出**具体、可执行的指导建议**，包括但不限于：
- **DNS 泄露**：补齐 \`dns-hijack: any:53\`、\`nameserver-policy\`、或调整浏览器安全 DNS 设置；
- **UDP / QUIC 泄露**：开启节点 \`udp: true\`、\`tun.strict-route: true\`，或对不支持 UDP 的节点增加 \`UDP/443 REJECT\` 回落 TCP；
- **WebRTC / IPv6 旁路**：给出浏览器 WebRTC 策略建议或 IPv6 一致性调整方案；
- **地区与时区**：说明当前值与建议值（时区修改需用户在原生 \`sudo\` 提示中自行输入开机密码）；
- **本机清理项**：明确区分自动安全清理（仅移入时间戳废纸篓）与风险操作（身份轮换、钥匙串、Desktop 登录态/应用、最小提示词模式），并承诺绝对保护 \`projects\`/\`sessions\`/\`skills\`/\`plugins\`/\`hooks\`/\`settings.json\` 与遥测继承。

**必须等待用户明确同意后，才可进入 Stage 6 执行对应修改。**

### Stage 6：受控执行与零泄露切换
1. **本机状态清理**（若用户同意）：在真实终端运行 \`python3 scripts/claude_cleanup.py\`，由用户审核完整清单并输入一次 \`CONFIRM\` 后执行；禁止管道代答、禁止自动杀进程、禁止临时拼接 \`rm\`。
2. **网络/工具配置修改**（若用户同意）：
   - 修改前先将涉及的文件（\`Script.js\`、当前订阅脚本、\`dns_config.yaml\`、\`clash-verge.yaml\` 等）备份到时间戳目录；
   - 保持全局脚本与当前订阅脚本规则同步，严禁在脚本中清空 \`nameserver-policy\`；
   - 使用原子热重载脚本生效（**绝不关闭 TUN、绝不重启 Mihomo**，零直连空窗期）：
     \`\`\`bash
     python3 scripts/clash_claude_guard.py --reload
     \`\`\`
     脚本会自动完成 YAML 干跑校验（\`verge-mihomo-alpha -t\`）→ JS 语法校验（\`node --check\`）→ Unix Socket \`PUT /configs?force=true\` 原子重载 → 自动复检节点未漂移。

### Stage 7：最终复检与验收报告
执行完毕后，向用户输出简洁验收报告：
- **系统环境**：当前地区与时区状态；
- **本机侧**：备份路径、废纸篓批次、实际变更项与遥测继承结果（若执行）；
- **网络侧**：\`CLAUDE-PROXY\` 绑定节点、26 条规则 + 14 组 DNS 策略 + UDP/TUN 状态、实时连接 0 泄露确认；
- **出口质量**：\`https://ip.net.coffee/claude/\` 检测摘要与后续观察建议。
