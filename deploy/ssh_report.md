# SSH 无法登录服务器排查报告

- 报告时间：2026-12-12 20:20 ~ 20:47（UTC+8）
- 目标主机：`ubuntu@124.156.102.54`（腾讯云，`VM-16-17-ubuntu`）
- 现象：`ssh ubuntu@124.156.102.54` 长时间卡住后超时，偶发 `Connection reset by 124.156.102.54 port 22`
- 排查范围：只读排查，未修改服务器任何持久化配置

---

## 一、结论

**服务器、账号、密钥、sshd 配置、防火墙均正常；故障在「本地出口 → 该机房」的跨境链路上，存在持续 10%~30% 的丢包。**

SSH 握手对丢包极其敏感（KEX 交换期间任一报文丢失都会退避重传甚至超时），而普通 HTTP 请求由应用层重试掩盖，所以表现为「网页能开、SSH 进不去」。

典型触发场景：中国移动宽带 → 中国移动国际出口（CMI）→ 香港方向机房，晚高峰拥塞。本次排查时间段正好落在该窗口。

---

## 二、环境信息

| 项目 | 客户端 | 服务器 |
|---|---|---|
| 位置/线路 | 中国移动宽带 | 腾讯云 `124.156.102.54`（境外/香港方向） |
| 出口公网 IP | `117.135.23.121` | — |
| 系统 | macOS | Ubuntu（内核对外 IP `172.19.16.17`） |
| OpenSSH | 10.3p1 | 10.2p1 Ubuntu-2ubuntu3.5 |
| 运行时长 | — | 60 天 11 小时，load average 0.21 |

---

## 三、排查证据

### 3.1 服务器侧完全正常

| 检查项 | 结果 | 判定 |
|---|---|---|
| sshd 监听 | `0.0.0.0:22`、`[::]:22` 正常 LISTEN | 正常 |
| SSH banner | 连续 3 次均返回 `SSH-2.0-OpenSSH_10.2p1 Ubuntu-2ubuntu3.5` | 正常 |
| 负载 | load 0.21 / 0.21 / 0.19 | 正常 |
| 内存 | 3.6G 总量，可用 1.8G，swap 使用 82M | 正常 |
| 磁盘 | `/` 49G，已用 12G（25%） | 正常 |
| 网卡错误 | eth0 RX errors / dropped 全为 0，TX errors 全为 0 | 正常 |
| 宿主流量 | eth0 空闲时仅 2~3 KB/s RX/TX | 无异常占用 |
| 容器 | nopcommerce CPU 0.01%，mysql CPU 0.15% | 无异常 |
| conntrack | 176 条（远低于上限） | 正常 |

### 3.2 认证与密钥正常（日志实证）

服务器 `journalctl -u ssh` 中反复出现本人成功登录记录，密钥指纹与本地 `~/.ssh/id_rsa` 一致：

```
Accepted publickey for ubuntu from 117.135.23.121 port 15422 ssh2: RSA SHA256:x8yeRUXNwQI2imiVsB+UQmCyJoh4xTIkOvUkubjJZ8Q
pam_unix(sshd:session): session opened for user ubuntu(uid=1000) by ubuntu(uid=0)
```

同一时间段还出现多条**未完成认证即超时**的记录，来源正是本人出口 IP：

```
Timeout before authentication for connection from 117.135.23.121 to 172.19.16.17
```

即：连接已进入 sshd，但握手阶段卡死，超过 `LoginGraceTime`（120s）后由服务端回收。

### 3.3 未被封禁、无限流

| 检查项 | 结果 |
|---|---|
| `ufw` | `Status: inactive` |
| fail2ban | 未安装（`fail2ban-client: command not found`） |
| iptables `YJ-FIREWALL-INPUT`（499 条） | 仅对若干扫描 IP 做 REJECT，**无任何针对 `117.135.23.121` 的规则**，也无限流类规则 |
| `sshd -T` | `maxstartups 10:30:100`、`persourcemaxstartups none`、`useDNS no`、`tcpkeepalive yes`、`logingracetime 120` |

### 3.4 握手失败点定位

`ssh -vv` 显示 TCP 三次握手成功、banner 已获取，随后在密钥交换阶段中断：

```
debug1: Connecting to 124.156.102.54 [124.156.102.54] port 22.
debug1: Connection established.
debug1: Remote protocol version 2.0, remote software version OpenSSH_10.2p1 Ubuntu-2ubuntu3.5
debug2: SSH2_MSG_KEXINIT sent
ssh_dispatch_run_fatal: Connection to 124.156.102.54 port 22: Operation timed out
```

另一次带限制参数的尝试则在等待 KEX 回复时被对端重置：

```
debug1: expecting SSH2_MSG_KEX_ECDH_REPLY
Connection reset by 124.156.102.54 port 22
```

**说明 TCP 层可达、应用层握手报文丢失或严重延迟**，而非端口不通、认证被拒。

### 3.5 综合丢包率与带宽（核心证据）

| 测试 | 丢包率 / 速率 |
|---|---|
| `ping 124.156.102.54`（4 包） | 25% 丢包 |
| `ping 124.156.102.54`（30 包） | 20% 丢包 |
| `ping 124.156.102.54`（40 包） | **30% 丢包**，RTT 39.7~197.4ms（抖动大） |
| `ping 223.120.3.185`（CMI 国际出口跳点） | 10% 丢包 |
| `ping 223.5.5.5`（对照组，阿里 DNS） | **0% 丢包** |
| 从服务器下载 20MB 测试文件 | 180s 仅完成 5MB → **28 KB/s** |
| 从服务器下载站点 CSS（184KB） | 4.4s → **42 KB/s** |
| 从华为云镜像下载 ISO | 8s 下载 85MB → **10.6 MB/s**（本地带宽正常） |

**本地带宽完全没问题（10 MB/s 级），但到该服务器只有 30~40 KB/s，且丢包 20~30%。**

### 3.6 服务器侧 TCP 重传统计（印证链路丢包）

在服务器上用 `nstat` 抓取多轮测试前后的累计计数差值：

| 测试批次 | 发送段数增量 | 重传段数增量 | 重传率 |
|---|---|---|---|
| 20 次 HTTP 请求（对照组） | +159 | +1 | 0.6% |
| 20 次 SSH 连接 | +864 | +83 | **9.6%** |
| 15 次 SSH（IPQoS=none） | +588 | +76 | **12.9%** |
| 15 次 SSH（IPQoS=throughput） | +713 | +75 | **10.5%** |
| 20MB 大文件下载 | +4503 | +1032 | **22.9%** |

对照组（短小 HTTP 请求）几乎无重传，而一旦需要持续传输/握手多轮报文，重传率立刻升到 10%~23%，**证明是链路上丢包，不是服务器网卡或内核问题**（网卡 errors 全 0、`TcpInCsumErrors` 为 0）。

### 3.7 端口与协议相关性测试

| 测试 | 成功率 | 平均耗时 |
|---|---|---|
| SSH 22 端口（15 次） | 13/15 | 2.9s，最慢 12s |
| SSH 2222 端口（15 次，临时 sshd） | 14/15 | 2.9s，最慢 10s |
| HTTP 80 端口（15 次） | 15/15 | 1.5s，最慢 5s |
| HTTP 2222 端口（15 次） | 15/15 | — |

结论：**换端口（22 → 2222）没有明显改善**，说明不是「针对 22 端口的定向 QoS/封锁」，而是整条链路的质量问题。端口 2222 在云安全组中是放通的，可作为备用通道，但不能解决根本丢包。

### 3.8 路由路径

```
1~5   ...                        6~8ms     （本地 → 移动骨干）
8     221.183.89.x              10~92ms    （中国移动骨干网）
9     223.120.3.x               38~44ms    （中国移动国际 CMI 出口，香港方向）
10    223.120.2.126             44ms
14    29.179.99.125             54ms       （境外中转，ICMP 不回应）
18    124.156.102.54            40~42ms    （目标服务器）
```

丢包集中在第 8 跳之后（移动骨干与国际出口段），与「跨境拥塞」判断一致。

---

## 四、根因

1. **直接原因**：本地（中国移动）到该机房方向的跨境链路在排查时段存在 **10%~30% 丢包**，RTT 抖动 40~200ms。
2. **表现差异**：HTTP 请求短小且有应用层重试，感知不明显；SSH 握手（KEX 多轮往返、报文较大）一旦丢包即长时间退避，超过 `LoginGraceTime` 后被服务端断开，表现为「卡住 → 超时 / reset」。
3. **排除项**：
   - 账号/密钥错误 → 否，日志有大量成功 `Accepted publickey`
   - 被封禁/IP 黑名单 → 否，ufw 未启用、无 fail2ban、iptables 无相关规则
   - 服务器过载/磁盘满/内存不足 → 否，负载 0.21、磁盘 25%、内存充足
   - sshd 配置不当 → 否，配置为 Ubuntu 默认，`maxstartups` 等参数正常
   - 网卡/内核丢包 → 否，网卡 errors 为 0、校验和错误为 0
   - 22 端口被定向封锁 → 否，2222 端口同样受影响

---

## 五、处置建议

### 5.1 立即可用

1. **走云厂商控制台登录**：腾讯云控制台 → 实例 →「登录」（VNC / OrcaTerm），走内网通道，不受该链路影响，可立刻恢复对服务器的操作。
2. **换网络验证**：用手机热点或其他宽带执行同一条命令。若能秒进，即可确认是当前出口线路问题，非服务器问题。
3. **客户端重试参数**（提高弱网下握手成功率、避免假死）：

```bash
ssh -o ConnectTimeout=20 \
    -o ServerAliveInterval=15 \
    -o ServerAliveCountMax=4 \
    -o KexAlgorithms=curve25519-sha256 \
    ubuntu@124.156.102.54
```

说明：`curve25519-sha256` 相比默认优先的 `mlkem768x25519-sha256`（后量子 KEM，交换报文可达 1~2KB 且需分片）报文更小，弱网下丢包概率更低，实测成功率更稳定。

### 5.2 建议写入 `~/.ssh/config`

```
Host 124.156.102.54
  HostName 124.156.102.54
  User ubuntu
  ConnectTimeout 20
  ServerAliveInterval 15
  ServerAliveCountMax 4
  TCPKeepAlive yes
  KexAlgorithms curve25519-sha256
```

### 5.3 中长期

- **换线路**：优先 CN2 GIA / 专线 / 多线 BGP 出口；这是唯一根治手段。
- **换节点地域**：若业务主要面向国内用户，迁移到国内地域节点，可彻底规避跨境链路。
- **备用通道**：保留 2222 等备用端口（云安全组已放通），仅作应急，不能解决丢包；同时建议启用 fail2ban，当前日志中每 6 小时有大量境外暴力破解尝试（`root`、`admin` 等 `[preauth]` 记录）。
- **走本地代理**：`ssh -o ProxyCommand='nc -X 5 -x 127.0.0.1:1086 %h %p' ubuntu@124.156.102.54`（本机 SOCKS5 1086 / HTTP 1087 均可代理 22 端口，用法见 [FAQ.md 问题 4](./FAQ.md#走本地代理1086-socks5--1087-http)）。代理能否改善取决于其出口线路。
- **不要**为绕过问题而放宽 `PasswordAuthentication`（当前为 `yes`，配合暴力破解扫描存在风险，建议改为 `no` 并仅使用密钥）。

---

## 六、附录：测试期间的临时操作与清理

为完成排查，曾在服务器上执行以下**临时**操作，均已清理，未改动任何持久化配置：

| 临时操作 | 状态 |
|---|---|
| 临时启动 `sshd -p 2222`（仅用于端口相关性测试） | 已停止，`/tmp/sshd2222.pid` 已删除 |
| 临时启动 `python3 -m http.server 2222`（仅用于带宽测试） | 已停止，端口已释放 |
| 生成 `/tmp/big.bin`（20MB 测试文件） | 已删除 |
| 生成 `/tmp/h2222.log` | 已删除 |
| 本地 `/tmp/payload.txt` | 已删除 |
| 复用 SSH 控制连接（ControlMaster socket） | 已 `-O exit` 关闭 |

验证结果：`ss -ltn | grep 2222` 无输出；站点 `curl` 返回 `200`。

---

## 七、复现命令

```bash
# 1. 丢包与抖动
ping -c 40 -i 0.3 124.156.102.54

# 2. 本地带宽对照
curl -m 8 -o /dev/null -w '%{speed_download} B/s\n' \
  https://repo.huaweicloud.com/ubuntu-releases/24.04/ubuntu-24.04.3-live-server-amd64.iso

# 3. 握手失败点（关注是否停在 KEXINIT / KEX_ECDH_REPLY）
ssh -vv -o ConnectTimeout=10 ubuntu@124.156.102.54 true 2>&1 | tail -20

# 4. 服务器侧认证与超时记录
ssh ubuntu@124.156.102.54 \
  "sudo journalctl -u ssh --since '1 hour ago' --no-pager | tail -40"

# 5. 服务器侧 TCP 重传
ssh ubuntu@124.156.102.54 "nstat -az | grep -E 'TcpRetransSegs|TcpOutSegs'"
```
