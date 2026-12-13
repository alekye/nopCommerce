# 自建站对齐 Demo 站（Traction）配置清单

目标：`http://124.156.102.54/` 的前台布局与官方 Demo `https://traction.nop-templates.com/` 一致。

约束：
- 只能使用 **MySQL**，不导入 `NopTractionTheme_4.9_DemoDB.zip`（SQL Server 备份）
- 不改主题/插件代码，不动 MySQL 表结构
- 结论：**布局可以做到一致**，纯后台配置即可；只有「素材内容」和「销量数据」需要自备

参考：[install.md](./install.md)、[TASK.md](./TASK.md)、[../deploy/FAQ.md](../deploy/FAQ.md)

---

## 执行状态（2026-12-13 已完成大部分）

备份：服务器 `~/backup-before-align-2026-12-13-1020.sql`（全库 16 MB）

| 项 | 状态 | 说明 |
|---|---|---|
| P0-1 停用 Swiper | ✅ 完成 | 从 `widgetsettings.activewidgetsystemnames` 移除 |
| P0-2 AnywhereSlider | ✅ 完成 | `Traction Home Slider` → `home_page_main_slider`，2 张 1920×555 |
| P0-3 MegaMenu | ✅ 完成 | `Traction Main Menu` → `theme_header_menu`，Home/Products/Manufacturers/Contact us |
| P0-4 Model/Year 筛选 | ✅ 完成 | 4 个下拉，值存 `nopajaxfiltersprosettings.activespecificationattributes = 10:0,11:1` |
| P1-1 分类 | ✅ 完成 | 4 顶级 + 9 子级，含图片，首页显示 3 个 |
| P1-2 商品 | ✅ 完成 | **23 个**商品（非 24），价格/划线价/图片/规格/分类齐全 |
| P1-3 首页文案 | ✅ 完成 | 已改为 Demo 文案 |
| P1-4 Logo | ✅ 已一致 | 主题 Logo 无需更换 |
| P1-5 社交链接 | ✅ 完成 | 已填占位 URL（pinterest/vimeo/instagram），页脚图标已显示 |
| P2-1 底部横幅 | ✅ 完成 | `Traction Footer Banner` → `home_page_bottom_banner`（1000×260） |
| P2-2 制造商轮播 | ✅ 完成 | JCarousel `Manufacturers Carousel` → `home_page_manufacturers`，6 个品牌 |
| P2-3 商品轮播 | ✅ 完成（与 Demo 一致） | JCarousel `Home Featured Carousel`（HomePageFeaturedProducts）→ `home_page_bottom`；标题改为 **Our Offers**（`SS_JC_JCarousel.Title`）；首页推荐商品由 4 个增加到 **8 个**（`Product.ShowOnHomepage=1`：48/49/50/51/55/59/61/66），可见 4 个 → 自动滚动（`SS_ES_EntitySetting` EntityId=2：autoscroll=5、animationspeed=slow） |
| P2-4 商品角标 | ✅ 完成（与 Demo 一致） | 外观：纯色红三角底图 + 白色 18px 文字（Demo 的 8 张内置图都烤死了 “SALE”，Demo 也是换了无字红三角）。逻辑：用令牌 `-${old-price-new-price-difference-percentage}` + 真实条件（Product / PriceDifferencePercentage ≥ 1），前台每个商品显示**自己真实的折扣**（实测 -10/-13/-15/-20/-24/-25/-30/-31/-32/-36），无折扣商品不显示。**关键**：条件链必须保留「默认组」且其语句 `Value = 'Fail'`（`Pass` 会短路恒真；没有默认组会 NRE 被 nop 缓存吞成 null → 500） |
| P2-5 页脚菜单 | ✅ 完成（与 Demo 一致） | 页脚只显示 **1 组 = Information**（`Menu` Id=3，`MenuTypeId=10`=Footer，`Published=1`；Customer service / My account 仍停用）。6 项顺序与 Demo 相同：Sitemap、Shipping & returns、Privacy notice、Conditions of Use、About us、Contact us（4 项是 Topic 类型，标题取 `Topic.Title`）。页脚列顺序：Contacts → Information → New products → News，与 Demo 一致 |
| P2-6 移除 Poll | ✅ 完成 | Poll 已删除 |
| P3-1 主题设置 | ✅ 已一致 | preset c03、首页标签页开启 |
| P3-2 相对图片路径 | ✅ 已一致 | `useabsoluteimagepath = False` |
| P3-4 缓存清理 | ✅ 完成 | 多次重启验证 |
| 附加：货币 | ✅ 完成 | USD 为默认（`primarystorecurrencyid=1`，前台 `$`），另发布**人民币 CNY**（Id=5，汇率 6.43）；选择器短名 `USD` / `CNY`（改的是 `Currency.Name`），切 CNY 后价格显示 `¥`（如 ¥4,404.55 / ¥3,086.40）。注意：主题的 `home-page-new-products` 区块缓存键**不含货币**，切币后该区块可能仍显示另一币种价格，最长 60 分钟 |
| 附加：中文语言包 | ✅ 完成 | `deploy/nop-languages/language_pack.zh-CN.xml`（7140 条）已导入 Language Id=2（中文（中国））：更新 107 条、新增 7033 条，合计 9158 条；前台切中文后 UI 全中文，默认语言仍为 English |
| 附加：语言选择框宽度 | ✅ 完成 | 主题 `Themes/Traction/Content/css/1024.css` + `1024.rtl.css` 里 `.header-selectors-wrapper select { max-width: 62px }` 是给 Demo 短名（EN/RTL）设计的；`中文（中国）` 需要 72px 文字 → 被截断。已改为 `max-width: 120px`（选择框实际宽 62px → 104px）。服务器路径 `/home/ubuntu/tractionMall/data/nop-themes/Traction/Content/css/`，已留备份 `*.bak-20261213`；**主题升级会覆盖，需重新改** |
| 附加：轮播自动滚动 | ✅ 完成（厂商轮播） | JCarousel 的开关是**每个轮播独立**存在 `SS_ES_EntitySetting`（EntityType=35）里，不是 `Setting` 表：`autoscroll` 单位是**秒**（0=关闭），`animationspeed` 取值 `none/slow(300ms)/fast(150ms)`。厂商轮播（EntityId=1）已设 `autoscroll=5`、`animationspeed=slow`、`numberofvisibleitems=5`（原为 6=全部可见，即使开了 autoplay 也无位移），实测每 5 秒滚动一屏。商品轮播（EntityId=2）也已设 autoscroll=5/slow，但只有 4 个首页推荐商品 = 可见 4 个，无可滚动内容 |
| 附加：页脚 News 列高度 | ✅ 完成（与 Demo 一致） | 页脚 News 列读 `NewsItem.Short`，条数由 `newssettings.mainpagenewscount` 控制。原为 **3 条 × 每条 180 字**（正文被 CSS 裁到 2 行但仍撑高整列）→ 改为 **2 条**（与 Demo 相同）+ 每条摘要压到 65~70 字（正好 2 行、无裁切）。实测 `.news-body` 32/32（scroll=32，无溢出）、页脚总高 331px，Demo 为 312px（差 19px 是第二条标题 “nopCommerce new release!” 换行导致） |
| 附加：中文站页脚新闻 | ✅ 完成 | `News` 表有 `LanguageId`（FK → `Language`，**不能为 0**），原 3 条新闻都是 `LanguageId=1`（仅英文）→ `GetAllNewsAsync(languageId)` 是严格相等过滤，中文站查不到 → 页脚第 4 列变空（New products 一直都在，中文标题是「新商品」）。已为 `LanguageId=2` 新增 3 条中文新闻（Id 4/5/6）+ `UrlRecord` 中文 slug（`/guanyu-nopcommerce` 等），并把 zh 资源 `News` 由「新闻管理」改为「新闻」。现中英文各显示 2 条，`.news-body` 均 2 行不溢出 |
| 附加：中文站链接失效 | ✅ 完成 | 症状：切中文后点分类/商品无反应。原因：`UrlRecordService.GetActiveSlugAsync(entityId, entityName, languageId)` 只查 `LanguageId == languageId`，为空时回落 `LanguageId = 0`（语言中立）。我们的 13 分类 / 6 制造商 / 23 商品 slug 都是 `LanguageId = 1`（SQL 建数据时写的）→ 中文下 SeName 为空 → `href=""`。已把所有 `Category/Manufacturer/Product/BlogPost` 的 `UrlRecord.LanguageId` 由 1 改为 **0**（nop 自带的 47 个样例商品本来就是 0，说明这是官方约定），改后中英文链接共用同一批 slug。**以后用 SQL 造数据要注意这里必须写 0** |

### 插件数据写入要点（供后续排查）

- AnywhereSlider 实体类型 `EntityType = 15`；JCarousel `= 35`；MegaMenu `= 60`
- 滑块/轮播**必须同时存在** `SS_S_Schedule` 与 `SS_C_Condition`(+`SS_C_EntityCondition`/`Group`/`Statement`) 记录，否则前台不渲染（后台创建时自动生成，纯 SQL 创建需手工补）
- zone 绑定：`SS_MAP_EntityWidgetMapping(EntityType, EntityId, WidgetZone, DisplayOrder)`
- MegaMenu 条目类型：`Categories=0`、`Manufacturers=20`、`Picture=160`、`CustomLink=200`、`HomePage=300`、`ContactUs=310`
- Product Ribbons 有**两套页面设置表**：`SS_PR_ProductPageRibbon`（商品详情页）与 `SS_PR_CategoryPageRibbon`（商品框/分类页/首页），改样式两张都要改
- 角标图片存 DB：`Picture` + `PictureBinary`（`VirtualPath` 为 NULL），再在 `SS_PR_RibbonPicture` 登记，缩略图由页面请求时按需生成
- 角标文字位置靠 `TextStyle` 里的 `right/top` 微调（`.ribbon-image-text` 默认 `left:0;top:0`），不设就会和三角错位、被主题默认深色字盖住
- Slide 类型：`Picture=1`、`Content=5`

---

## 1. 环境速查

| 项 | 值 |
|---|---|
| 站点 | `http://124.156.102.54/` |
| 后台 | `http://124.156.102.54/admin` |
| 应用容器 | `mymall-nopcommerce-1`（nopCommerce 4.90.8） |
| 数据库 | `mymall-mysql-1` / MySQL 8.0 / 库 `mymall` |
| 主题 | `Traction`（默认店铺主题） |
| SSH | `ssh ubuntu@124.156.102.54`（弱网加 `-o ProxyCommand='nc -X 5 -x 127.0.0.1:1086 %h %p'`） |

---

## 2. 当前基线（已核实，2026-12-12）

| 检查点 | Demo | 自建站 |
|---|---|---|
| `master-wrapper-page` 的 class | `home home-slider` | `home` |
| `.subheader-wrapper` | 绝对定位、半透明压在首图上 | 普通深色条 `#333` |
| 首页大图 | AnywhereSliders（Slick） | 自带 `Widgets.Swiper` |
| `SS_AS_AnywhereSlider` / `SS_AS_Slide` | 有数据 | **0 / 0** |
| 筛选项 `home-page-filter-selector` | 4 个（含 Model、Year） | 2 个 |
| 主菜单 | `<ul class="mega-menu">` | `<ul class="top-menu">` |
| `SS_MM_Menu` / `SS_MM_MenuItem` | 有数据 | **0 / 0** |
| `SS_JC_JCarousel` | 有数据 | **0** |
| `SS_PR_ProductRibbon` | 有数据（-30%/-20%） | **0** |
| 首页 Poll 区块 | 无 | **有** |
| 页脚菜单数量 | 1 组（6 项） | 3 组 |
| 首页商品标签 | Featured / Bestsellers / New | Featured / New |
| 主题设置 | preset `c03`、首页标签页开 | 已一致（`preset=c03`、`enableproductgridstabsonhomepage=True`、`logoimageid=89`） |
| 筛选插件设置 | `CategoryAndManufacturer` + Model/Year | `CategoryAndManufacturer`，无规格项 |

---

## 3. 待办清单

> 素材已就绪：Demo 公开图片已下载到 [demo-assets/](./demo-assets/MANIFEST.md)（46 张，占位用途，上线前替换为自有版权图片）。
>
> 所有写操作前先备份设置表：
> ```bash
> sudo docker exec mymall-mysql-1 mysqldump -uroot -p'Mymall_R00t!Passw0rd' \
>   --single-transaction mymall Setting > ~/backup-setting-$(date +%F-%H%M).sql
> ```

### P0 — 决定布局的 4 项（必须先做）

- [ ] **P0-1 停用 Swiper 首图**
  - 现状：`Widgets.Swiper` 在 `home_page_top` 输出 `swiper nop-slider`，位置在筛选条**下方**
  - 目标：首页不再有 Swiper，首图交给 AnywhereSliders
  - 操作：`Configuration → Widgets`，取消勾选 **Swiper widget** 并保存
  - 验收：源码中不再出现 `class="swiper nop-slider"`

- [ ] **P0-2 新建 AnywhereSlider（最关键）**
  - 现状：`SS_AS_AnywhereSlider` 0 条 → `home_page_main_slider` 为空 → 主题不加 `home-slider` 类
  - 目标：输出 `<div class="slider-wrapper"><div class="anywhere-slider anywhere-slick-slider">...`
  - 操作：`Seven Spikes → Anywhere Sliders → Add new`
    - 名称任意；放 2 张图（Traction 固定用 Slick 渲染，无需选类型）
    - **Widget zone = `home_page_main_slider`**
    - 图片建议 **1920 × 555**（与 Demo 一致），JPEG/WebP
    - 保存
  - 验收：首页源码出现 `class="master-wrapper-page home home-slider"`；`.subheader-wrapper` 计算样式为 `position:absolute; top:56px; background:rgba(0,0,0,.5)`
  - 说明：这一项同时解决两个原始问题（导航条样式 + 筛选条位置）

- [ ] **P0-3 新建 MegaMenu 主菜单**
  - 现状：`SS_MM_Menu` 0 条 → 主题回落默认 `MainMenu`，输出 `top-menu`
  - 目标：输出 `ul.mega-menu`，与 Demo 一致的 4 项结构（Home / Products / Manufacturers / Contact us）
  - 操作：`Seven Spikes → Mega Menu`，新建菜单并挂到 widget zone **`theme_header_menu`**
  - 验收：源码出现 `<ul class="mega-menu"`

- [ ] **P0-4 筛选补到 4 个下拉**
  - 现状：只有 Category + Manufacturer
  - 目标：Category / Manufacturer / Model / Year 四项，正好铺满四列网格
  - 操作：
    1. `Catalog → Attributes → Specification attributes` 新建 `Model`、`Year`
    2. 给相关商品赋值（否则下拉里没有选项）
    3. `Configuration → Plugins → Nop Ajax Filters Pro → Configure`，在 Specifications 网格中新增 `Model`、`Year`
  - 验收：`#AjaxFiltersProForm` 内 `home-page-filter-selector` 数量为 **4**

### P1 — 内容与素材

- [ ] **P1-1 首页三个分类块**
  - 现状：`Electronics` / `Apparel` / `Digital downloads`（样例数据）
  - 目标：Demo 的车类目与图片（`Autobody Parts` / `Suspension and Breaks` / `Engine and Drivetrain`）
  - 操作：`Catalog → Categories` 逐个编辑 → 上传分类图片 → 勾选 `Show on home page`（`Display order` 控制顺序）
  - 图片尺寸：**390 × 273**（主题 `categoryimageproportion = 70`）
  - 验收：首页 `category-grid home-page-category-grid` 下 3 个 `item-box`，图片清晰不变形

- [ ] **P1-2 商品与规格值**
  - 现状：samples 商品，无 `Model` / `Year` 值
  - 目标：筛选下拉里有可选项；首页 Featured/New 有图
  - 操作：为商品补 `Model`、`Year` 规格值；确保 Featured 商品有主图
  - 验收：`/AjaxFiltersProSearch/GetSpecification` 返回选项；首页商品图正常

- [ ] **P1-3 首页欢迎文案**
  - 操作：`Content management → Topics → HomepageText` 改为 Demo 文案
  - 验收：`topic-block-title` / `topic-block-body` 内容一致

- [ ] **P1-4 Logo**
  - 现状：`logoimageid = 89`（`Your store name` 样例图）
  - 操作：`Seven Spikes → Themes → Traction` 设置页上传 Demo 同款 Logo（230 px 宽以内）
  - 验收：`.header-logo img` 宽度 ≤ 230 px，与导航同高居中

- [ ] **P1-5 社交链接**
  - 操作：Traction 主题设置页填 `pinteresturl` / `vimeourl` / `instagramurl`
  - 验收：页脚 `.footer-middle` 出现 `social-sharing` 图标

### P2 — 首页附加区块

- [ ] **P2-1 底部横幅**
  - 操作：Anywhere Sliders 再建一个滑块，**Widget zone = `home_page_bottom_banner`**（图片建议 1000 × 250）
  - 验收：`div.home-page-banner` 内出现 `slider-wrapper` + `anywhere-slider`（Demo 就是这样）

- [ ] **P2-2 制造商轮播**
  - 操作：JCarousel 新建轮播，**Widget zone = `home_page_manufacturers`**（需先有 Manufacturer 数据与图片，图片建议 350 px）
  - 验收：`div.nop-jcarousel.manufacturer-grid` 出现

- [ ] **P2-3 首页商品轮播**
  - 操作：JCarousel 新建商品轮播，**Widget zone = `home_page_bottom`**（Demo 该区块位于标签页之后、底部横幅之前）
  - 验收：`div.nop-jcarousel.product-grid` 出现

- [ ] **P2-4 商品角标**
  - 操作：`Seven Spikes → Product Ribbons` 配置 `-30%` / `-20%` 之类角标，并绑定商品或分类
  - 验收：商品框右上角出现红色三角角标
  - **已实施（2026-12-13）**：
    1. 新增图片 `Picture 165` = `traction-ribbon-red-triangle`（80×60，纯色 #CC0033 右上三角、无文字），登记到 `SS_PR_RibbonPicture` Id=9
    2. `SS_PR_ProductPageRibbon`(Id=5) 与 `SS_PR_CategoryPageRibbon`(Id=6) 都要改（商品框/分类页读 Category 表，商品详情页读 Product 表；只改一张会导致前台仍是旧样式）
    3. `PictureId = 9`、`Position = top-right`、`ImageAltText = discount`，`Text = -${old-price-new-price-difference-percentage}`
    4. `TextStyle` 必须显式设置，否则文字是主题默认 `#333` 12px，压在深色三角上几乎看不见
        ```
        font-size: 18px;
        color: #fff;
        right: 5px;
        top: 5px;
        text-align: right;
        ```
    5. **条件链（决定「是否显示」和「显示什么数字」）**：
       - 保留默认组（`SS_C_ConditionGroup` 里语句全为 `ConditionType=0/Default` 的那一组），并把该语句 `Value` 设为 **`Fail`**
         - `Pass` → `ConditionChecker.CheckAsync` 直接短路 `return true` → 全站恒真
         - 整组删掉 → `defaultGroup == null` → `Where(x => x.Id != defaultGroup.Id)` NRE → 被 nop 4.9 `MemoryCacheManager.GetAsync` 吞掉返回 **null 模型** → `ProductRibbonsHtml.cshtml:3` NRE → HTTP 500
       - 再加真实条件组：`ConditionType=3`(Product) / `ConditionProperty=7`(PriceDifferencePercentage) / `OperatorType=7`(GreaterThanOrEqualTo) / `Value='1'`
    6. 改完必须重启应用容器清缓存（角标 HTML 被缓存，刷新浏览器不够）
  - 说明：插件内置的 8 张角标图（三角/圆/矩形 × 深浅）都把 “SALE” 烤进图里了，Demo 也是另换了一张无字红三角，所以这一步是「照 Demo 的做法换图」，不是配置错
  - **不是插件 bug**：反编译确认 4.9.14.306 的 `OperatorFactory` / `ProductConditionTypeChecker` / `TokenManager` 逻辑都正常；唯一「坑」是 nop 缓存吞 NRE + 视图不判空，属数据配置问题

- [ ] **P2-5 页脚菜单精简为 1 组**
  - 现状：3 组（样例 Information / Customer service / My account）
  - 操作：删除多余两组，保留 1 组 6 项（Home / Products / Manufacturers / Contact us / Blog / About）
  - 验收：`.footer-upper` 下只有 1 个 `footer-menu`

- [ ] **P2-6 移除首页 Poll 区块**
  - 现状：自建站有 `section.home-page-polls`，Demo 没有
  - 操作：`Configuration → Polls` 删除或取消展示（或主题设置关闭）
  - 验收：首页源码不再出现 `home-page-polls`

### P3 — 全局设置核对

- [ ] **P3-1 主题设置**
  - 核对：`preset = c03`、`enableproductgridstabsonhomepage = True`、图片比例 100 / 70（均已符合，无需改动）
  - 入口：`/Admin/TractionThemeAdmin/Settings`

- [ ] **P3-2 图片相对路径**
  - 核对：`mediasettings.useabsoluteimagepath = False`（当前已为 `False`，保持）
  - 否则换域名后图片全指向旧地址

- [ ] **P3-3 7Spikes 授权（按域名，无 key）**
  - 机制：4.9 版插件没有 license key，安装后由 `ILicenseValidationService` 用**当前站点域名**调用 nop-templates 接口校验；授权与「订单 + 域名」绑定
  - 需要你在 nop-templates.com 账户操作（我无法代登录）：
    1. 登录购买时使用的账户
    2. 进入 `Account → My Downloadable Products`，找到 Traction / 插件包
    3. 在授权中配置域名：填 `124.156.102.54`
    4. 保存后等 5~10 分钟，回后台打开任一 7Spikes 插件 `Configure` 页
  - 后台会显示 License 卡片（Domain / Status / License Type / Expiry）：
    - 绿色 `Active` → 已完成
    - 红色 + `You can configure domain from here` → 域名未绑定
    - 红色 + `Renew your license here` → 授权过期，需续费
  - **常见坑：多数授权不接受 IP**。若表单拒收 `124.156.102.54`：
    1. 给站点配域名（A 记录指向 `124.156.102.54`）
    2. 后台把 `Store.Url` 与 `Hosts` 改成该域名（当前为 `http://124.156.102.54/`、`yourstore.com,www.yourstore.com`）
    3. 再绑定该域名
  - 前置核对（已通过）：应用容器可解析并连通 `www.nop-templates.com:443`
  - 与 `adminareasettings.licensterms`（`acceptedLicenseTerms=false`）无关，那是 nopCommerce 自身的条款提示
  - 验收：插件设置页 License 卡片为绿色 Active，无 trial 提示

- [ ] **P3-4 缓存清理**
  - `sudo docker restart mymall-nopcommerce-1`
  - 主题设置改完后若样式不生效，同时清 `data/nop-images/thumbs`（缩略图会自动重建）

---

## 4. 验收清单（可直接复制）

```bash
# 1) home-slider 类（P0-1 + P0-2）
curl -s http://124.156.102.54/ | grep -o 'class="master-wrapper-page[^"]*"'
# 期望：class="master-wrapper-page home home-slider"

# 2) 筛选下拉数量（P0-4）
curl -s http://124.156.102.54/ | grep -c 'home-page-filter-selector"'
# 期望：4

# 3) MegaMenu（P0-3）
curl -s http://124.156.102.54/ | grep -o '<ul class="mega-menu"'
# 期望：命中一行

# 4) Swiper 已停用（P0-1）
curl -s http://124.156.102.54/ | grep -c 'swiper nop-slider'
# 期望：0

# 5) Poll 已移除（P2-6）
curl -s http://124.156.102.54/ | grep -c 'home-page-polls'
# 期望：0
```

浏览器再确认（DevTools）：

| 元素 | 期望计算样式 |
|---|---|
| `.subheader-wrapper` | `position: absolute; top: 56px; background: rgba(0,0,0,.5)` |
| `.home-page-filters-wrapper` | `margin-top: -74px`（压在首图底部） |
| `.home-page-filter-selectors` | 四列网格，四个下拉等高 |
| `.anywhere-slider` | 1920 宽，左右箭头圆形按钮 |

---

## 5. 纯配置做不到的 3 件事（需接受或另作处理）

1. **Bestsellers 标签页**
   Demo 显示 FEATURED / BESTSELLERS / NEW 三个标签，自建站只有两个。
   Bestsellers 来自订单销量统计；当前库有样例商品但无有效订单 → 区块为空 → 标签自动隐藏。
   处理：真实跑几笔订单，或接受只显示两个标签（不建议为此改代码）。

2. **Demo 的图片与商品主体**
   DemoDB 不含图片文件，车图、配件图都在演示站服务器上。
   处理：自行准备同类图片（尺寸见上文）；结构可以一致，图片内容不会一致。

3. **7Spikes 授权域名**
   授权绑定 `traction.nop-templates.com`，换到 `124.156.102.54` 必须重新绑定购买时获得的 key。

---

## 6. 建议执行顺序

1. P0-1 → P0-2 → P0-3 → P0-4（约 30 分钟，布局立刻对齐）
2. 重启 → 跑第 4 节 5 条验收命令
3. P1 内容（素材多，耗时最长，可按需推进）
4. P2 附加区块（可选，逐块验收）
5. P3 核对 + 清缓存

---

## 7. 回滚

```bash
# 还原设置表（用第 3 节开头导出的备份）
sudo docker exec -i mymall-mysql-1 mysql -uroot -p'Mymall_R00t!Passw0rd' mymall < ~/backup-setting-YYYY-MM-DD-HHMM.sql
sudo docker restart mymall-nopcommerce-1
```

插件数据如需回滚：`SS_AS_Slide`、`SS_AS_AnywhereSlider`、`SS_MM_Menu`、`SS_MM_MenuItem`、`SS_JC_JCarousel`、`SS_PR_*` 同样在备份范围内，可按表恢复。

> 原则：每次只改一个 P0 项并立刻验收，避免多项同时改动后无法定位问题。
