# Traction 主题套件安装说明

适用环境：nopCommerce **4.90.8**（Docker 部署，MySQL）
部署目录：服务器 `124.156.102.54` 上的 `/home/ubuntu/tractionMall`

---

## 一、包内容说明

| 文件/目录 | 说明 |
|---|---|
| `NopTractionTheme_4.9.14.306.zip` | **安装用这个 zip**：含 `Plugins/` 14 个插件 + `Themes/Traction` + 根目录 `uploadedItems.json`（支持整包上传） |
| `NopTractionTheme_4.9_DemoDB.zip` | SQL Server 演示站**数据库**备份，**不适用于本项目（MySQL），不要导入**；它**不含演示图片文件**（4.x 的图片存在 `wwwroot/images`，库里只存路径），即使另有 SQL Server 还原也只会是「数据可用、图片全破」，只能当配置/数据参考 |
| `NopTractionTheme/` | 就是从 `NopTractionTheme_4.9_DemoDB.zip` 解压出来的目录（`.bak` + `installedPlugins.json` + 演示站登录信息），**与安装无关，整目录可忽略/删除** |
| `NopTractionTheme/NopTemplatesTraction_49.bak` | 同上，MSSQL 演示库备份 |
| `NopTractionTheme/installedPlugins.json` | 仅供演示库使用，正式安装不需要 |
| `NopTractionTheme_4.9.14.306/Theme Upgrade/` | 仅老版本升级用的 SQL 脚本，全新 4.90 忽略 |

版本兼容性：包内所有 `plugin.json` 的 `SupportedVersions` 均为 `4.90`，与当前的 4.90.8 匹配。

---

## 二、安装前备份

```bash
# 数据库
sudo docker exec mymall-mysql-1 mysqldump -u root -p'Mymall_R00t!Passw0rd' \
  --single-transaction --routines --triggers --databases mymall \
  > ~/backup-mymall-$(date +%F).sql

# 文件（App_Data + 插件 + 主题）
sudo tar czf ~/backup-data-$(date +%F).tar.gz -C /home/ubuntu/tractionMall data
```

---

## 三、后台上传整包（推荐方式）

1. 浏览器打开 `http://124.156.102.54/admin` 并登录。
2. 进入 **Configuration → Plugins**。
3. 点击 **Upload plugin or theme**。
4. 选择 `NopTractionTheme_4.9.14.306.zip`，再点 **Upload plugin or theme**。
   - zip 根目录包含 `uploadedItems.json`，nopCommerce 会把包内所有插件和主题一次性解压到 `Plugins/`、`Themes/`。
   - manifest 中列出但 zip 内不存在的项会被自动跳过，不会报错。
   - 成功后提示上传了 N 个插件、1 个主题。
5. 出现 **Restart application** 按钮时点击重启。
   - compose 配置为 `restart: unless-stopped`，容器停止后 Docker 会自动拉起。
   - 也可在服务器执行：`sudo docker restart mymall-nopcommerce-1`

> 不要通过这里上传 `NopTractionTheme_4.9_DemoDB.zip`（缺少 plugin.json/theme.json，会报错）。

---

## 四、按顺序安装插件

重启后进入 **Configuration → Plugins**，逐个点击 **Install**：

1. **Seven Spikes Core** —— 必须最先安装，其它插件都依赖它。
2. `SevenSpikes.Nop.Plugins.AjaxFilters` → 再装 `SevenSpikes.Nop.Plugins.AjaxFilters.Pro`（Pro 依赖前者）。
3. 其余插件（顺序不限）：
   - `SevenSpikes.Nop.Plugins.AjaxCart`
   - `SevenSpikes.Nop.Plugins.AnywhereSliders`
   - `SevenSpikes.Nop.Plugins.CloudZoom`
   - `SevenSpikes.Nop.Plugins.InstantSearch`
   - `SevenSpikes.Nop.Plugins.JCarousel`
   - `SevenSpikes.Nop.Plugins.MegaMenu`
   - `SevenSpikes.Nop.Plugins.NopQuickTabs`
   - `SevenSpikes.Nop.Plugins.PrevNextProduct`
   - `SevenSpikes.Nop.Plugins.ProductRibbons`
   - `SevenSpikes.Nop.Plugins.QuickView`
   - `SevenSpikes.Theme.Traction`
4. 每次 Install 都会提示「重启后生效」，可全部点完后统一重启一次：

```bash
sudo docker restart mymall-nopcommerce-1
```

> 若某个插件无法安装或 Install 按钮不可用，先确认 **Seven Spikes Core 已安装并生效**。

---

## 五、启用 Traction 主题

1. 进入 **Configuration → Settings → General settings**。
2. 在 **Default store theme** 下拉中选择 `Traction`，保存。
   - 多店铺环境下按店铺分别设置（使用 inline override）。
3. 刷新前台，确认主题已切换。

---

## 六、配置主题与插件

- **主题设置**：安装 `SevenSpikes.Theme.Traction` 后，后台出现 **Seven Spikes / Themes → Traction** 设置页（`/Admin/TractionThemeAdmin/Settings`）。
- **插件设置**：每个 7Spikes 插件在 **Configuration → Plugins** 列表中都有 **Configure**。
- **授权（License）**：7Spikes 插件带 License 校验。若后台提示未激活，按购买邮件中的授权信息，在 Seven Spikes Core 或对应插件页面绑定域名并激活。

---

## 七、备选方案：手动拷贝

若后台上传失败（如请求体过大），可通过 bind mount 直接放置文件：

- 宿主 `~/tractionMall/data/nop-plugins` → 容器 `/app/Plugins`
- 宿主 `~/tractionMall/data/nop-themes` → 容器 `/app/Themes`

在本地（Mac）上传：

```bash
scp -r MyTheme/NopTractionTheme_4.9.14.306/Plugins/* ubuntu@124.156.102.54:~/tractionMall/data/nop-plugins/
scp -r MyTheme/NopTractionTheme_4.9.14.306/Themes/*  ubuntu@124.156.102.54:~/tractionMall/data/nop-themes/
```

在服务器上修正属主并重启：

```bash
sudo chown -R 0:0 ~/tractionMall/data/nop-plugins ~/tractionMall/data/nop-themes
sudo docker restart mymall-nopcommerce-1
```

> 拷文件后仍需回到后台 **Configuration → Plugins** 逐个 Install：文件拷贝只让插件可见，注册到 `plugins.json`、建表/写设置必须走后台 Install。

---

## 八、常见问题

| 问题 | 处理 |
|---|---|
| 插件列表里看不到新插件 | 未重启应用；执行 `docker restart mymall-nopcommerce-1` |
| Core 之外插件无法安装 | 先安装 Seven Spikes Core |
| 上传 zip 报错 | 确认上传的是 `NopTractionTheme_4.9.14.306.zip`，不是 DemoDB；必要时改用手动拷贝 |
| 后台提示 License 无效 | 按购买邮件激活授权并绑定域名 |
| 前台仍是默认主题 | 在 General settings 保存 `Traction` 后强制刷新/清缓存 |
| 想恢复到安装前 | 还原数据库备份 + 恢复 `data/` 备份 |
