#!/usr/bin/env python3
"""ClaudeSweeper - 系统地区/时区 + Clash Verge (Mihomo) 网络/DNS/UDP 防泄露审计与原子重载工具.

默认执行只读审计 (--audit)，绝不未经授权修改任何文件。
仅在用户明确同意修改并保存配置后，使用 --reload 执行预校验 + 零泄露原子热重载。
"""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path

BASE_DIR = Path.home() / "Library/Application Support/io.github.clash-verge-rev.clash-verge-rev"
SOCK_PATH = "/tmp/verge/verge-mihomo.sock"
MIHOMO_BIN = "/Applications/Clash Verge.app/Contents/MacOS/verge-mihomo-alpha"

REQUIRED_CLAUDE_RULES = [
    ("DomainSuffix", "claude.ai", "CLAUDE-PROXY"),
    ("DomainSuffix", "anthropic.com", "CLAUDE-PROXY"),
    ("DomainSuffix", "claude.com", "CLAUDE-PROXY"),
    ("DomainSuffix", "claudeusercontent.com", "CLAUDE-PROXY"),
    ("DomainSuffix", "claude.app", "CLAUDE-PROXY"),
    ("DomainSuffix", "claudemcpcontent.com", "CLAUDE-PROXY"),
    ("DomainSuffix", "clau.de", "CLAUDE-PROXY"),
    ("DomainSuffix", "api-iam.intercom.io", "CLAUDE-PROXY"),
    ("DomainSuffix", "nexus-websocket-a.intercom.io", "CLAUDE-PROXY"),
    ("DomainSuffix", "us5.datadoghq.com", "CLAUDE-PROXY"),
    ("DomainSuffix", "r.stripe.com", "CLAUDE-PROXY"),
    ("DomainSuffix", "us.sentry.io", "CLAUDE-PROXY"),
    ("DomainSuffix", "siftscience.com", "CLAUDE-PROXY"),
    ("DomainSuffix", "fcmtoken.googleapis.com", "CLAUDE-PROXY"),
    ("IPCIDR", "34.8.0.0/16", "CLAUDE-PROXY"),
    ("DomainKeyword", "claude", "CLAUDE-PROXY"),
    ("DomainKeyword", "clua.de", "CLAUDE-PROXY"),
    ("DomainKeyword", "clau.de", "CLAUDE-PROXY"),
    ("DomainKeyword", "anthropic", "CLAUDE-PROXY"),
    ("DomainKeyword", "authropic", "CLAUDE-PROXY"),
    ("ProcessName", "Claude", "CLAUDE-PROXY"),
    ("ProcessName", "claude", "CLAUDE-PROXY"),
    ("ProcessName", "Claude Helper", "CLAUDE-PROXY"),
    ("ProcessName", "Claude Helper (Renderer)", "CLAUDE-PROXY"),
    ("ProcessName", "Claude Helper (GPU)", "CLAUDE-PROXY"),
    ("ProcessName", "Claude Helper (Plugin)", "CLAUDE-PROXY"),
]

REQUIRED_CLAUDE_DNS_DOMAINS = [
    "+.claude.ai",
    "+.claude.com",
    "+.claude.app",
    "+.clau.de",
    "+.anthropic.com",
    "+.claudeusercontent.com",
    "+.claudemcpcontent.com",
    "+.api-iam.intercom.io",
    "+.nexus-websocket-a.intercom.io",
    "+.us5.datadoghq.com",
    "+.r.stripe.com",
    "+.us.sentry.io",
    "+.siftscience.com",
    "+.fcmtoken.googleapis.com",
]

CLAUDE_LEAK_KEYWORDS = (
    "claude",
    "anthropic",
    "intercom.io",
    "us5.datadoghq.com",
    "r.stripe.com",
    "us.sentry.io",
    "siftscience.com",
    "fcmtoken.googleapis.com",
    "34.8.",
)


class UnixHTTPConnection(http.client.HTTPConnection):
    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.connect(SOCK_PATH)


def mihomo_req(method: str, path: str, body=None):
    conn = UnixHTTPConnection("localhost", timeout=10)
    headers = {"Content-Type": "application/json"} if body is not None else {}
    payload = json.dumps(body) if body is not None else None
    conn.request(method, path, body=payload, headers=headers)
    resp = conn.getresponse()
    raw = resp.read().decode("utf-8", errors="replace")
    conn.close()
    return resp.status, raw


def find_active_profile_script() -> Path | None:
    profiles_yaml = BASE_DIR / "profiles.yaml"
    if not profiles_yaml.exists():
        return None
    text = profiles_yaml.read_text(encoding="utf-8", errors="replace")
    m_cur = re.search(r"^current:\s*(\S+)", text, re.MULTILINE)
    if not m_cur:
        return None
    cur_uid = m_cur.group(1)
    block = re.split(r"(?m)^- uid:\s*", text)
    for part in block[1:]:
        if part.startswith(cur_uid + "\n") or part.startswith(cur_uid + " "):
            m_script = re.search(r"^\s+script:\s*(\S+)", part, re.MULTILINE)
            if m_script:
                candidate = BASE_DIR / "profiles" / f"{m_script.group(1)}.js"
                if candidate.exists():
                    return candidate
    return None


def check_system_locale_and_timezone(warnings: list[str]):
    print("--- [1/4] 系统地区与时区核查 ---")
    tz = "unknown"
    try:
        tz_path = os.readlink("/etc/localtime")
        if "zoneinfo/" in tz_path:
            tz = tz_path.split("zoneinfo/", 1)[1]
        else:
            tz = tz_path
    except Exception:
        pass

    locale = "unknown"
    try:
        locale = subprocess.check_output(
            ["defaults", "read", "-g", "AppleLocale"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        pass

    langs = ""
    try:
        raw_langs = subprocess.check_output(
            ["defaults", "read", "-g", "AppleLanguages"], text=True, stderr=subprocess.DEVNULL
        )
        found = re.findall(r'"([^"]+)"', raw_langs)
        langs = ", ".join(found[:3])
    except Exception:
        pass

    cn_tz = tz in ("Asia/Shanghai", "Asia/Chongqing", "Asia/Harbin", "Asia/Urumqi", "PRC")
    cn_locale = locale.endswith("_CN") or "_CN@" in locale

    if cn_tz:
        warnings.append(f"系统时区为 {tz}（中国大陆时区），建议按需调整为 Asia/Taipei 或与出口一致的时区")
        print(f"[WARN] 系统时区: {tz} (建议核对是否需要调整)")
    else:
        print(f"[OK]   系统时区: {tz}")

    if cn_locale:
        warnings.append(f"系统地区 Locale 为 {locale}（含 CN 地区标识），建议在系统设置 -> 通用 -> 语言与地区中调整")
        print(f"[WARN] 系统地区: AppleLocale={locale} | Languages=[{langs}]")
    else:
        print(f"[OK]   系统地区: AppleLocale={locale} | Languages=[{langs}]")


def check_tun_dns_udp_config(issues: list[str], warnings: list[str], claude_node: str | None):
    print("\n--- [3/4] TUN / DNS 泄露 / UDP & IPv6 核查 ---")
    cfg_path = BASE_DIR / "clash-verge.yaml"
    cfg_text = cfg_path.read_text(encoding="utf-8", errors="replace") if cfg_path.exists() else ""

    # TUN strict-route & dns-hijack
    if "strict-route: true" in cfg_text and "enable: true" in cfg_text:
        print("[OK]   TUN 接管与 strict-route: true 已开启（防止 UDP/IPv6 旁路直出）")
    else:
        issues.append("TUN 未启用或未开启 strict-route: true，存在 UDP/IPv6 旁路泄露风险")
        print("[FAIL] TUN 未启用或缺少 strict-route: true")

    if "any:53" in cfg_text:
        print("[OK]   TUN dns-hijack: any:53 已开启（防止 53 端口 DNS 泄露）")
    else:
        issues.append("TUN 未配置 dns-hijack: any:53，存在明文 DNS 泄露风险")
        print("[FAIL] 缺少 dns-hijack: any:53")

    if "enhanced-mode: fake-ip" in cfg_text:
        print("[OK]   DNS enhanced-mode: fake-ip 已开启")
    else:
        warnings.append("DNS 未使用 fake-ip 模式，请确认本地 DNS 不会泄漏真实域名解析")
        print("[WARN] DNS 非 fake-ip 模式")

    # Check DNS config file for 14 Claude policies
    dns_file = BASE_DIR / "dns_config.yaml"
    if dns_file.exists():
        dns_text = dns_file.read_text(encoding="utf-8", errors="replace")
        missing_dns = [d for d in REQUIRED_CLAUDE_DNS_DOMAINS if d not in dns_text]
        if missing_dns:
            issues.append(f"dns_config.yaml 缺少 {len(missing_dns)} 条 Claude DNS 策略")
            print(f"[FAIL] dns_config.yaml 缺少 Claude DNS 策略: {missing_dns}")
        else:
            print(f"[OK]   dns_config.yaml 已配置全部 {len(REQUIRED_CLAUDE_DNS_DOMAINS)} 组 Claude #CLAUDE-PROXY DNS 策略")
    else:
        issues.append("未找到 dns_config.yaml")
        print("[FAIL] 未找到 dns_config.yaml")

    # Check active profile script for nameserver-policy wipeout
    active_script = find_active_profile_script()
    if active_script:
        stext = active_script.read_text(encoding="utf-8", errors="replace")
        if re.search(r'"nameserver-policy"\s*:\s*\{\s*\}', stext):
            issues.append(f"{active_script.name} 存在 'nameserver-policy': {{}} 清空隐患")
            print(f"[FAIL] 当前订阅脚本 {active_script.name} 存在清空 nameserver-policy 的隐患")
        else:
            print(f"[OK]   当前订阅脚本 {active_script.name} 未清空 nameserver-policy")

    # Check UDP capability on current CLAUDE-PROXY node via Mihomo API
    if claude_node and claude_node not in ("DIRECT", "REJECT"):
        try:
            st, raw = mihomo_req("GET", f"/proxies/{http.client.urlsplit(claude_node).path}")
        except Exception:
            st, raw = 0, ""
        # Safer URL-encoding lookup via /proxies
        st_all, raw_all = mihomo_req("GET", "/proxies")
        if st_all == 200:
            all_p = json.loads(raw_all).get("proxies", {})
            node_info = all_p.get(claude_node, {})
            udp_ok = node_info.get("udp", False)
            if udp_ok:
                print(f"[OK]   CLAUDE-PROXY 节点支持 UDP 转发 (udp=true，降低 UDP/QUIC 回退泄露风险)")
            else:
                warnings.append(f"CLAUDE-PROXY 节点 ({claude_node}) 未开启 udp=true，建议开启 UDP 或在规则中拦截 UDP/443 QUIC 防止回退泄露")
                print(f"[WARN] CLAUDE-PROXY 节点未开启 udp=true")


def run_audit() -> int:
    issues: list[str] = []
    warnings: list[str] = []
    print("=== ClaudeSweeper 综合只读审计 ===\n")

    # 1. System locale & timezone
    check_system_locale_and_timezone(warnings)

    # 2. Mihomo & proxy groups & rules
    print("\n--- [2/4] Clash Verge / Mihomo 策略组与规则核查 ---")
    if not os.path.exists(SOCK_PATH):
        print(f"[FAIL] Mihomo Unix Socket 不存在: {SOCK_PATH}")
        return 1

    try:
        st, raw = mihomo_req("GET", "/version")
        ver = json.loads(raw)
        print(f"[OK]   Mihomo 运行中: version={ver.get('version')} (meta={ver.get('meta')})")
    except Exception as e:
        print(f"[FAIL] 无法连接 Mihomo Socket: {e}")
        return 1

    claude_node = None
    for grp in ("CLAUDE-PROXY", "WHITELIST-PROXY"):
        st, raw = mihomo_req("GET", f"/proxies/{grp}")
        if st != 200:
            issues.append(f"缺少策略组 {grp}")
            print(f"[FAIL] 策略组 {grp} 不存在 (HTTP {st})")
            continue
        info = json.loads(raw)
        now = info.get("now")
        members = info.get("all", [])
        if grp == "CLAUDE-PROXY":
            claude_node = now
        if grp == "CLAUDE-PROXY" and "DIRECT" in members:
            issues.append("CLAUDE-PROXY 包含 DIRECT，存在误直连泄露风险")
            print(f"[FAIL] {grp}: 包含 DIRECT! members={members}")
        elif now == "DIRECT":
            issues.append(f"{grp} 当前指向 DIRECT")
            print(f"[FAIL] {grp}: 当前出口为 DIRECT")
        else:
            print(f"[OK]   {grp}: now={now} | members={len(members)} (无 DIRECT)")

    st, raw = mihomo_req("GET", "/rules")
    live_rules = json.loads(raw).get("rules", []) if st == 200 else []
    live_set = {(r.get("type"), r.get("payload"), r.get("proxy")) for r in live_rules}
    missing_rules = [r for r in REQUIRED_CLAUDE_RULES if r not in live_set]
    if missing_rules:
        issues.append(f"运行中规则缺少 {len(missing_rules)} 条 Claude 规则")
        print(f"[FAIL] 运行中规则缺少 {len(missing_rules)} 条 Claude 规则:")
        for r in missing_rules:
            print(f"       - {r[0]},{r[1]},{r[2]}")
    else:
        print(f"[OK]   运行中规则已完整加载全部 {len(REQUIRED_CLAUDE_RULES)} 条 Claude 规则")

    if ("ProcessName", "WeChat", "DIRECT") in live_set:
        print("[OK]   微信进程直连规则 (ProcessName,WeChat -> DIRECT) 已生效")
    else:
        warnings.append("未检测到 ProcessName,WeChat -> DIRECT，微信发大文件/图片可能误走代理")
        print("[WARN] 未检测到 ProcessName,WeChat -> DIRECT")

    # 3. TUN / DNS / UDP config checks
    check_tun_dns_udp_config(issues, warnings, claude_node)

    # 4. Active connections leak scan
    print("\n--- [4/4] 实时连接与 UDP/TCP 泄露扫描 ---")
    st, raw = mihomo_req("GET", "/connections")
    conns = json.loads(raw).get("connections", []) if st == 200 else []
    leaks = []
    claude_conns = 0
    for c in conns:
        m = c.get("metadata", {})
        hay = f"{m.get('process', '')} {m.get('host', '')} {m.get('destinationIP', '')}".lower()
        if any(k in hay for k in CLAUDE_LEAK_KEYWORDS):
            claude_conns += 1
            chains = c.get("chains", [])
            if "CLAUDE-PROXY" not in chains and "REJECT" not in chains:
                leaks.append((m.get("network"), m.get("process"), m.get("host"), m.get("destinationIP"), chains))
    if leaks:
        issues.append(f"检测到 {len(leaks)} 条 Claude 相关连接未走 CLAUDE-PROXY")
        print(f"[FAIL] 检测到 {len(leaks)} 条疑似泄露连接:")
        for net, p, h, ip, ch in leaks:
            print(f"       - [{net}] proc={p} host={h} ip={ip} chains={ch}")
    else:
        print(f"[OK]   实时连接扫描完成（Claude 相关连接 {claude_conns} 条，0 条泄露）")

    print("\n=== 审计汇总 ===")
    if issues:
        print(f"[严重/必改] 发现 {len(issues)} 项问题:")
        for i, item in enumerate(issues, 1):
            print(f"  {i}. {item}")
    if warnings:
        print(f"[建议/关注] 发现 {len(warnings)} 项提醒:")
        for i, item in enumerate(warnings, 1):
            print(f"  {i}. {item}")
    if not issues and not warnings:
        print("全部检查通过：系统地区/时区、规则、DNS、UDP/TUN 与实时流量均处于纯净隔离状态。")
    print("\n下一步建议：访问 https://ip.net.coffee/claude/ 核验出口 IP 纯净度与分流一致性。")
    return 2 if issues else 0


def run_reload() -> int:
    cfg_path = BASE_DIR / "clash-verge.yaml"
    if not cfg_path.exists():
        print(f"[FAIL] 配置文件不存在: {cfg_path}")
        return 1

    print("=== 1. 预校验 YAML 配置（干跑测试，不影响运行中的代理）===")
    if not os.path.exists(MIHOMO_BIN):
        print(f"[FAIL] 未找到 Mihomo 二进制: {MIHOMO_BIN}")
        return 1
    res = subprocess.run(
        [MIHOMO_BIN, "-t", "-d", str(BASE_DIR), "-f", str(cfg_path)],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        print("[FAIL] YAML 预校验失败，已中止重载（运行中代理未受影响）：")
        print(res.stdout, res.stderr)
        return 1
    print("[OK]   YAML 预校验通过")

    if shutil.which("node"):
        print("=== 2. 预校验覆写脚本 JS 语法 ===")
        scripts = [BASE_DIR / "profiles/Script.js"]
        active = find_active_profile_script()
        if active:
            scripts.append(active)
        for sp in scripts:
            if sp.exists():
                r = subprocess.run(["node", "--check", str(sp)], capture_output=True, text=True)
                if r.returncode != 0:
                    print(f"[FAIL] JS 语法错误: {sp}\n{r.stderr}")
                    return 1
        print("[OK]   JS 语法校验通过")

    print("=== 3. 记录重载前节点选择并执行原子热重载 ===")
    pre_claude = json.loads(mihomo_req("GET", "/proxies/CLAUDE-PROXY")[1]).get("now")
    pre_general = json.loads(mihomo_req("GET", "/proxies/WHITELIST-PROXY")[1]).get("now")

    st, body = mihomo_req("PUT", "/configs?force=true", {"path": str(cfg_path)})
    if st != 204:
        print(f"[FAIL] 原子重载失败 (HTTP {st}): {body}")
        return 1
    print("[OK]   原子重载成功 (HTTP 204，TUN 全程保持在线)")

    post_claude = json.loads(mihomo_req("GET", "/proxies/CLAUDE-PROXY")[1]).get("now")
    post_general = json.loads(mihomo_req("GET", "/proxies/WHITELIST-PROXY")[1]).get("now")
    print(f"       CLAUDE-PROXY:    {pre_claude} -> {post_claude}")
    print(f"       WHITELIST-PROXY: {pre_general} -> {post_general}")

    if post_claude != pre_claude or post_claude == "DIRECT":
        print("[FAIL] CLAUDE-PROXY 节点发生漂移！请立即检查。")
        return 2

    print("\n=== 4. 重载后自动复检 ===")
    return run_audit()


def main():
    parser = argparse.ArgumentParser(description="ClaudeSweeper 地区/时区/网络/DNS/UDP 审计与无泄露热重载工具")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--audit", action="store_true", help="只读审计地区、时区、规则、DNS、UDP 与实时连接（默认）")
    group.add_argument("--reload", action="store_true", help="预校验后执行原子热重载并复检防泄露状态")
    args = parser.parse_args()

    if args.reload:
        sys.exit(run_reload())
    sys.exit(run_audit())


if __name__ == "__main__":
    main()
