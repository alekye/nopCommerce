# 部署常见问题（FAQ）

本文件汇总 `124.156.102.54` 上 nopCommerce + MySQL Docker 部署过程中实际遇到并已定位的问题。
排查结论均来自线上只读检查，未修改服务器持久化配置。

---

## 环境速查

| 项目 | 值 |
|---|---|
| 主机 | `124.156.102.54`（腾讯云 Ubuntu） |
| 部署目录 | `/home/ubuntu/tractionMall` |
| 应用容器 | `mymall-nopcommerce-1`（`nopcommerceteam/nopcommerce:4.90.8`，容器内 root） |
| 数据库容器 | `mymall-mysql-1`（`mysql:8.0`，容器内 uid 999） |
| Docker 网络 | `mymall_mymall`（应用 `172.18.0.3`，MySQL `172.18.0.2`） |
| 端口 | 宿主 80 → 容器 80；宿主 `127.0.0.1:3306` → 容器 3306 |
| 数据目录 | `data/{mysql,nop-appdata,nop-images,nop-files,nop-plugins,nop-themes}` |
| 数据库 | `mymall`，账号 `nop / Mymall_N0p!Passw0rd`，root `Mymall_R00t!Passw0rd` |

一键连通性自检：

```bash
sudo docker ps
sudo docker exec mymall-nopcommerce-1 /bin/ash -c 'nc -z mysql 3306 && echo MYSQL_REACHABLE'
sudo docker exec mymall-mysql-1 mysql -unop -p'Mymall_N0p!Passw0rd' -e 'select 1'
```

---

## 问题 1：安装向导报 `Unable to connect to any of the specified MySQL hosts.`

### 现象

访问 `/install` 提交后提示：

```
Installation failed: Creating the database: Unable to connect to any of the specified MySQL hosts.
```

### 原因

安装向导的 **Server name 填错**（常见是填了 `localhost`、`127.0.0.1`、服务器公网 IP 或域名）。

- 应用和 MySQL 是两个容器，`localhost` 指的是应用容器自己，容器内没有 MySQL；
- MySQL 的 3306 只绑定了宿主回环 `127.0.0.1:3306`，从容器或公网都连不到宿主端口；
- 容器内 MySQL 的正确地址是 **服务名/容器名 `mysql`**（同网络别名，`172.18.0.2`）。

### 解决

安装向导按下表填写：

| 字段 | 值 |
|---|---|
| Data provider | `MySQL` |
| **Server name** | **`mysql`**（精确填写，不能有空格） |
| Database name | `mymall` |
| MySQL user | `nop` |
| Password | `Mymall_N0p!Passw0rd` |

### 验证方法

容器内能解析到 MySQL 且端口可达：

```bash
sudo docker exec mymall-nopcommerce-1 /bin/ash -c 'nslookup mysql; nc -z mysql 3306 && echo OK'
```

用安装页做对照实验（换成不存在的库名，避免误建库）：`Server=mysql` 会报「库不存在/无权限」，而 `Server=localhost` 才会报「无法连接任何 MySQL 主机」。

---

## 问题 2：勾选 `Create database if it does not exist` 后报 `Access denied for user 'nop'@'%' to database ...`

### 原因

`nop` 账号只有 `mymall` 库的权限：

```
GRANT ALL PRIVILEGES ON `mymall`.* TO `nop`@`%`
```

建库需要全局 `CREATE` 权限，因此填一个不存在的库名 + 勾选建库 → 必然 `Access denied`。

### 解决

- 保持 **Database name = `mymall`**（compose 首次初始化时已创建），该勾选可勾可不勾（库已存在会自动跳过建库）；
- 确实需要新库时，用 root 手工建库并授权：

```bash
sudo docker exec mymall-mysql-1 mysql -uroot -p'Mymall_R00t!Passw0rd' -e \
  "CREATE DATABASE IF NOT EXISTS mymall2 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
   GRANT ALL PRIVILEGES ON mymall2.* TO 'nop'@'%'; FLUSH PRIVILEGES;"
```

---

## 问题 3：首页图片全是绝对地址，换域名/换端口访问后图片打不开

### 现象

- 页面里 `src="http://124.156.102.54/images/thumbs/..."`
- 同类地址中还混杂 `http://124.156.102.54:80/...`
- 通过 `www.hiprorey.cn` 访问，返回的图片地址仍指向 `124.156.102.54`

### 原因（两层）

1. 数据库设置 `mediasettings.useabsoluteimagepath = True`，图片 URL 由 `PictureService.GetImagesPathUrlAsync` 拼成 `storeLocation + "images/"`（见 `src/Libraries/Nop.Services/Media/PictureService.cs`）。
2. `storeLocation` = `http://` + **当前请求的 Host 头**（`WebHelper.GetStoreHost`），Host 带 `:80` 就生成带端口的 URL。
3. 商品图片模型被静态缓存，而缓存键**不包含 host**（`ProductModelFactory.PrepareProductOverviewPicturesModelAsync`，`NopModelCacheDefaults.ProductOverviewPicturesModelKey`）。于是第一个请求的 host/端口被固化进缓存，之后所有域名都拿到同一批绝对地址。

### 解决（改为相对地址，需重启生效）

后台没有这个开关（`MediaSettingsModel` 无该字段，AdminMapperConfiguration 对其 `Ignore()`），只能改数据库：

```bash
# 1) 改为相对路径
sudo docker exec mymall-mysql-1 mysql -uroot -p'Mymall_R00t!Passw0rd' mymall \
  -e "UPDATE Setting SET Value='False' WHERE Name='mediasettings.useabsoluteimagepath';"

# 2) 重启，清掉缓存里的旧绝对地址
sudo docker restart mymall-nopcommerce-1

# 3) 验证，期望 src="/images/thumbs/..."
curl -s http://124.156.102.54/ | grep -o 'src="[^"]*images[^"]*"' | head -3
```

### 副作用

| 影响 | 说明 |
|---|---|
| `og:image` / `twitter:image` | 变为相对路径，部分社交平台抓取可能失败 |
| Zettle / Omnisend 插件 | 安装时会把该设置强制改回 `True` |
| 邮件模板 / 站点地图 | 4.90 默认不引用图片 URL，无影响 |

### 不改设置的替代做法

统一只通过一个域名访问（不要混用 IP、`host:80`、多域名），并保证代理/负载均衡正确转发 `Host`。这只能避免现象，缓存跨 host 的隐患依旧存在。

---

## 问题 4：`ssh ubuntu@124.156.102.54` 卡住后超时 / `Connection reset`

### 原因

**本地到该机房的跨境链路丢包 10%~30%**，SSH 握手报文丢失后长时间退避，超过 `LoginGraceTime` 即被断开。服务器、账号、密钥、sshd、防火墙均正常（详见 [ssh_report.md](./ssh_report.md)）。

### 解决

```bash
# 弱网下提高握手成功率
ssh -o ConnectTimeout=20 -o ServerAliveInterval=15 -o ServerAliveCountMax=4 \
    -o KexAlgorithms=curve25519-sha256 ubuntu@124.156.102.54

# 应急：走云控制台 VNC / OrcaTerm（内网通道）
```

写入 `~/.ssh/config` 可长期生效；根治需要换线路（CN2 GIA/专线）或换国内节点。完整证据与复现命令见 [ssh_report.md](./ssh_report.md)。

### 走本地代理（1086 SOCKS5 / 1087 HTTP）

本机 `127.0.0.1:1086`（SOCKS5）与 `127.0.0.1:1087`（HTTP）都可代理 22 端口，SSH 通过 `ProxyCommand` 即可走代理。

**推荐：用 SOCKS5 1086**，OpenSSH 的 `nc` 原生支持，无需额外安装：

```bash
ssh -o ProxyCommand='nc -X 5 -x 127.0.0.1:1086 %h %p' ubuntu@124.156.102.54
```

写成固定配置（`~/.ssh/config`）：

```
Host 124.156.102.54
  HostName 124.156.102.54
  User ubuntu
  ConnectTimeout 20
  ServerAliveInterval 15
  ServerAliveCountMax 4
  ProxyCommand nc -X 5 -x 127.0.0.1:1086 %h %p
```

**HTTP 代理 1087 不能直接用 `nc -X connect`**：macOS 自带 `nc` 会把 `HTTP/1.1 200 Connection established` 误判为错误并退出。两种可用方式：

```bash
# 方式一：安装 nmap 自带的 ncat（推荐）
brew install nmap
ssh -o ProxyCommand='ncat --proxy 127.0.0.1:1087 --proxy-type http %h %p' ubuntu@124.156.102.54

# 方式二：直接用 1086 的 SOCKS5（同一条代理链路，无需装东西）
```

注意事项：

- 代理只改变**本机出口路径**，链路质量取决于代理节点的线路；代理同样是跨境时仍可能抖动，实测走代理握手更稳定、吞吐略低（20MB 传输：直连 10.2 MB/s，代理 6.8 MB/s）。
- `ProxyCommand` 对所有使用该 Host 的工具生效（`scp`、`rsync`、`git`、VS Code Remote-SSH）。
- 代理软件需保持运行；端口被占用或未启动时会报 `Connection closed by UNKNOWN port 65535`。

---

## 问题 5：主题/插件怎么安装

Traction 主题套件的完整安装步骤见 [../MyTheme/install.md](../MyTheme/install.md)（包内含 14 个插件目录：Seven Spikes Core + 12 个功能插件 + `SevenSpikes.Theme.Traction`，以及 `Themes/Traction` 主题）。要点：

1. 只用 `NopTractionTheme_4.9.14.306.zip`（`NopTractionTheme_4.9_DemoDB.zip` 是 SQL Server 演示库，不含图片，不要导入）；
2. 后台 **Configuration → Plugins → Upload plugin or theme** 上传整包，然后重启；
3. 按顺序 Install：**Seven Spikes Core 必须最先装**，再装其它插件与 `SevenSpikes.Theme.Traction`；
4. **Configuration → Settings → General settings → Default store theme** 选 `Traction`。

---

## 问题 6：容器重启、数据与备份

```bash
# 重启应用（上传/安装插件、改设置后需要）
sudo docker restart mymall-nopcommerce-1

# 查看日志
sudo docker logs --tail 100 -f mymall-nopcommerce-1
sudo docker logs --tail 100 mymall-mysql-1

# 数据库备份 / 恢复
sudo docker exec mymall-mysql-1 mysqldump -uroot -p'Mymall_R00t!Passw0rd' \
  --single-transaction --routines --triggers --databases mymall > ~/backup-mymall-$(date +%F).sql
sudo docker exec -i mymall-mysql-1 mysql -uroot -p'Mymall_R00t!Passw0rd' mymall < ~/backup-mymall-2026-12-12.sql

# 文件备份（App_Data + 图片 + 插件 + 主题）
sudo tar czf ~/backup-data-$(date +%F).tar.gz -C /home/ubuntu/tractionMall data
```

注意：

- `data/` 是 bind mount，删容器不会丢数据，但**属主必须保持** MySQL `999:999`、应用 `0:0`；
- 宿主机目录为空时会遮住镜像内文件，首次部署必须播种（`deploy.sh` 已自动处理 `App_Data`/`images`/`files`/`Plugins`/`Themes`）；
- 安装失败后 nopCommerce 会把 `App_Data/appsettings.json` 的连接串重置为空、`DataProvider` 回到 `sqlserver`，这是预期行为，重新安装填写即可。

---

## 排查原则

服务器为共享环境，排查默认**只读**：

- 允许：`docker ps/logs/inspect/exec` 只读查询、`mysql SELECT/SHOW`、`curl`、`ping`、`nstat`；
- 禁止：修改容器配置、删容器、改数据库内容、改 `data/` 属主或文件，除非用户明确要求。
- 做对照实验时使用**不存在的库名**（如 `nop_probe_missing_db`）避免误建库，结束后确认未残留。
