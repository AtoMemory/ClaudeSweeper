# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0] - 2026-12-09

### Added
- **ClaudeSweeper Agent Skill (`claude-sweeper/SKILL.md`)**：建立 7 阶段标准化体检与受控修正流水线（Stage 0–7），内置用户确认门（Approval Gate）。
- **网络/DNS/UDP 防泄露守卫 (`claude-sweeper/scripts/clash_claude_guard.py`)**：
  - 零第三方依赖（Python 3.9+ 标准库），支持 `--audit` 只读审计与 `--reload` 预校验 + 零泄露原子热重载；
  - 集成 macOS 系统地区（`AppleLocale`、`AppleLanguages`）与时区（`/etc/localtime`）核查；
  - 核查 `CLAUDE-PROXY` 策略组隔离（不含 `DIRECT`）、26 条 Claude 核心及关联服务规则、14 组 `#CLAUDE-PROXY` DNS 策略、`tun.strict-route`、`dns-hijack`、节点 `udp=true`、订阅脚本 `nameserver-policy` 清空隐患与实时连接泄露扫描。
- **本机状态安全清理 (`claude-sweeper/scripts/claude_cleanup.py`)**：集成 `claude-cleanup` 的只读审计、完整备份校验、废纸篓移入清理与遥测继承机制。
- **排障参考手册 (`claude-sweeper/references/clash-network-rules.md`)**：收录 DNS 泄露、UDP/QUIC 泄露、WebRTC、IPv6 旁路、地区/时区与 `ip.net.coffee/claude/` 核验建议，以及微信等国内纯 IP 大文件应用直连方案（macOS Clash Verge + iOS Shadowrocket `IP-ASN`）。
