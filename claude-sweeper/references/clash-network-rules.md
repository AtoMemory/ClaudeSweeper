# ClaudeSweeper（克劳德清道夫） 网络、DNS、UDP 隔离与排障参考手册

本文档供 `claude-sweeper` skill 在审计、诊断和受控修复时参考。**所有修改配置文件或系统工具的操作，均须在向用户说明影响并获得明确同意后方可执行。**

---

## 1. 策略组防泄露原则

- **`CLAUDE-PROXY`**：`type: select`，成员列表仅允许代理节点 + `REJECT`，**绝不包含 `DIRECT`**。
- **`WHITELIST-PROXY`**：`type: select`，作为通用海外出口与 `MATCH` 兜底出口。
- **`profile.store-selected: true`**：确保热重载后节点选择不漂移。
- **`find-process-mode: always`** + **`tun.strict-route: true`** + **`tun.dns-hijack: [any:53]`**：确保进程流量、UDP 与 DNS 全量受 TUN 闭环管控。

---

## 2. Claude 完整分流规则（规则列表最顶部，最高优先级）

```yaml
# 官方域名后缀（7 条）
- DOMAIN-SUFFIX,claude.ai,CLAUDE-PROXY
- DOMAIN-SUFFIX,anthropic.com,CLAUDE-PROXY
- DOMAIN-SUFFIX,claude.com,CLAUDE-PROXY
- DOMAIN-SUFFIX,claudeusercontent.com,CLAUDE-PROXY
- DOMAIN-SUFFIX,claude.app,CLAUDE-PROXY
- DOMAIN-SUFFIX,claudemcpcontent.com,CLAUDE-PROXY
- DOMAIN-SUFFIX,clau.de,CLAUDE-PROXY

# 关联第三方服务 / 支付 / 客服 / 遥测 / 推送域名（7 条）
- DOMAIN-SUFFIX,api-iam.intercom.io,CLAUDE-PROXY
- DOMAIN-SUFFIX,nexus-websocket-a.intercom.io,CLAUDE-PROXY
- DOMAIN-SUFFIX,us5.datadoghq.com,CLAUDE-PROXY
- DOMAIN-SUFFIX,r.stripe.com,CLAUDE-PROXY
- DOMAIN-SUFFIX,us.sentry.io,CLAUDE-PROXY
- DOMAIN-SUFFIX,siftscience.com,CLAUDE-PROXY
- DOMAIN-SUFFIX,fcmtoken.googleapis.com,CLAUDE-PROXY

# IP 段（1 条）
- IP-CIDR,34.8.0.0/16,CLAUDE-PROXY,no-resolve

# 域名关键词兜底（5 条）
- DOMAIN-KEYWORD,claude,CLAUDE-PROXY
- DOMAIN-KEYWORD,clua.de,CLAUDE-PROXY
- DOMAIN-KEYWORD,clau.de,CLAUDE-PROXY
- DOMAIN-KEYWORD,anthropic,CLAUDE-PROXY
- DOMAIN-KEYWORD,authropic,CLAUDE-PROXY

# 桌面端进程名强制分流（6 条）
- PROCESS-NAME,Claude,CLAUDE-PROXY
- PROCESS-NAME,claude,CLAUDE-PROXY
- PROCESS-NAME,Claude Helper,CLAUDE-PROXY
- PROCESS-NAME,Claude Helper (Renderer),CLAUDE-PROXY
- PROCESS-NAME,Claude Helper (GPU),CLAUDE-PROXY
- PROCESS-NAME,Claude Helper (Plugin),CLAUDE-PROXY
```

---

## 3. DNS 一致性策略（`dns_config.yaml`）

### Claude 专属 `nameserver-policy`（14 组，绑定 `#CLAUDE-PROXY`）
全部使用 `https://1.1.1.1/dns-query#CLAUDE-PROXY` 与 `https://8.8.8.8/dns-query#CLAUDE-PROXY`：
- `+.claude.ai`, `+.claude.com`, `+.claude.app`, `+.clau.de`
- `+.anthropic.com`, `+.claudeusercontent.com`, `+.claudemcpcontent.com`
- `+.api-iam.intercom.io`, `+.nexus-websocket-a.intercom.io`
- `+.us5.datadoghq.com`, `+.r.stripe.com`, `+.us.sentry.io`, `+.siftscience.com`, `+.fcmtoken.googleapis.com`

### 关键避坑
- 单订阅脚本（如 `profiles/<uid>.js`）中**严禁**写 `"nameserver-policy": {}`，必须保留 `(config.dns && config.dns["nameserver-policy"]) || {}`。
- 全局脚本 `profiles/Script.js` 与当前订阅脚本的 Claude 规则必须同步。

---

## 4. 常见网络与环境问题诊断 & 修复建议（供用户确认）

| 问题类型 | 检测信号 | 根因说明 | 推荐修复方案（须用户同意后执行） |
| :--- | :--- | :--- | :--- |
| **DNS 泄露** | `dns-hijack` 缺失、`nameserver-policy` 未覆盖 Claude 14 组域名、浏览器自带 DoH 走国内、或 `ip.net.coffee` 显示 DNS 出口与代理地区不符 | 本地系统/ISP DNS 或浏览器内置 DoH 绕过了代理通道 | ① 开启 `tun.dns-hijack: [any:53]` 与 `enhanced-mode: fake-ip`；② 补全 `dns_config.yaml` 中 14 组 `#CLAUDE-PROXY` 策略；③ 引导用户在浏览器中关闭“使用安全 DNS”或将其设为由系统/代理接管 |
| **UDP / QUIC 泄露** | 代理节点 `udp: false`、未开 `tun.strict-route: true`、或实时连接中 UDP 流量落入 `DIRECT` | 浏览器 HTTP/3 (QUIC, UDP/443) 在节点不支持 UDP 时可能超时回退或绕过代理 | ① 在节点配置中开启 `udp: true` 并开启 `tun.strict-route: true`；② 若节点本身不支持 UDP，经用户同意后在规则顶部增加 `AND,((NETWORK,UDP),(DST-PORT,443)),REJECT` 强制回落至 TCP 走代理 |
| **WebRTC 本地 IP 泄露** | 浏览器 WebRTC 检测暴露局域网/公网真实 IP | 浏览器直接通过 STUN/UDP 探测本机网卡 | 指导用户在 Chrome/Edge 安装或开启 WebRTC 限制（`disable_non_proxied_udp`），或使用 Safari/Firefox `media.peerconnection.ice.default_address_only` |
| **IPv6 旁路泄露** | 本机有公网 IPv6 但代理节点/链条不支持 IPv6 | IPv6 流量绕过代理直接从本地网卡发出 | 确认代理链支持 IPv6；若节点不支持，经用户同意在 `clash-verge.yaml` / `dns_config.yaml` 中关闭 `ipv6: false` 或在系统网络中设为仅链路本地 |
| **系统地区与时区不一致** | `readlink /etc/localtime` 为 `Asia/Shanghai` 或 `AppleLocale` 为 `*_CN` | 系统地区/时区与预期使用环境不一致 | 经用户同意后，时区由用户在原生 `sudo systemsetup -settimezone Asia/Taipei`（或目标时区）中确认修改；地区指引用户在“系统设置 → 通用 → 语言与地区”修改 |
| **出口 IP 质量不佳** | `https://ip.net.coffee/claude/` 显示机房高风险 IP、Tor/黑名单、或默认出口与 Cloudflare 出口地区不一致 | 节点出口 IP 信誉差，或分流配置导致双出口不一致 | 建议用户切换 `CLAUDE-PROXY` 至纯净度更高的节点，并核查 `ip.net.coffee` 双出口是否归属同一节点 |

---

## 5. 出口质量检测（`https://ip.net.coffee/claude/`）

使用浏览器打开 `https://ip.net.coffee/claude/`，重点记录并核对以下 4 项指标：
1. **默认出口 IP vs Cloudflare 出口 IP**：确认两者一致且均对应 `CLAUDE-PROXY` 当前选定节点（无分流漂移）。
2. **IP 归属地 & ASN**：核对国家/地区与节点预期一致。
3. **IP 类型与纯净度 / Trust Score**：判断住宅 IP 还是机房 IP、是否存在高风险/Tor 标记。
4. **与本机环境交叉核对**：结合 Stage 1 的电脑地区与时区，给出客观评估与可选建议。

---

## 6. 配套：微信等国内大文件应用防干扰规则

### macOS Clash Verge
- 进程直连：`WeChat`、`WeChatAppEx`、`WeChatAppEx Helper*` → `DIRECT`
- 国内 DoH `nameserver-policy`：`+.wechat.com`、`+.weixin.qq.com`、`+.weixin.qq.com.cn`、`+.wx.qq.com`、`+.weixinbridge.com`、`+.qpic.cn`、`+.qlogo.cn`、`+.servicewechat.com` → `doh.pub` / `dns.alidns.com`

### iOS 小火箭（Shadowrocket）
```ini
IP-ASN,132203,DIRECT,no-resolve
IP-ASN,139341,DIRECT,no-resolve
IP-ASN,45090,DIRECT,no-resolve
DOMAIN-SUFFIX,wechat.com,DIRECT
DOMAIN-SUFFIX,weixin.qq.com,DIRECT
DOMAIN-SUFFIX,weixin.qq.com.cn,DIRECT
DOMAIN-SUFFIX,wx.qq.com,DIRECT
DOMAIN-SUFFIX,weixinbridge.com,DIRECT
DOMAIN-SUFFIX,qpic.cn,DIRECT
DOMAIN-SUFFIX,qlogo.cn,DIRECT
DOMAIN-SUFFIX,servicewechat.com,DIRECT
```

---

## 7. 零泄露原子热重载协议

修改 Clash Verge 配置后，严禁关闭 TUN 或重启 Mihomo 核心（会产生直连空窗期）：
1. **备份**所有待改文件至时间戳目录；
2. **预校验**：`verge-mihomo-alpha -t` + `node --check`；
3. **原子热重载**：`python3 scripts/clash_claude_guard.py --reload`（通过 Unix Socket 执行 `PUT /configs?force=true`，并自动复检节点无漂移、规则完整、0 泄露）。
