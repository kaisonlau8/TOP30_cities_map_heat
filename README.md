# 30城客户热力图

基于 Leaflet 的交互式地图应用，展示 TOP 30 城市各区客户分布热力图，并标注门店位置。

## 在线访问

| 地址 | 说明 |
|------|------|
| https://m-hero-top30-cities-map-heat.41box.com | 自定义域名（推荐） |
| https://kaisonlau8.github.io/TOP30_cities_map_heat/ | GitHub Pages 默认地址 |

## 功能特性

- **省份 / 城市选择**：支持 30 个城市；直辖市选择省份即可加载地图
- **区级热力图**：按客户数量渐变填色（浅黄 → 橙 → 深红），客户越多颜色越深
- **地图标注开关**：可独立控制区名、用户数、店名、门店标记（五角星）的显示
- **标签位置**：区名、用户数在区边界几何重心；门店标记与店名按门店坐标（高德定位，失败则区中心）
- **中文暗色底图**：高德地图中文标注 + CSS 暗色滤镜
- **自由缩放**：滚轮 / 双击 / 键盘缩放，左上角滑块支持 0.1 级连续缩放

## 项目结构

```
top-30-cities-heat-map/
├── index.html              # 主页面（单文件应用）
├── CNAME                   # GitHub Pages 自定义域名
├── .nojekyll               # 禁用 Jekyll 处理
├── data/
│   ├── app_data.json       # 前端使用的聚合数据（城市列表、用户、门店）
│   ├── top-30-cities-list.xlsx   # 30 城市清单
│   ├── user_list.xlsx      # 用户常住地原始数据
│   ├── user_city_district.csv    # 清洗后的省市区用户统计
│   └── store_list.xlsx     # 门店清单
├── geojson/                # 30 个城市区级边界 GeoJSON
└── scripts/
    ├── extract_district_geojson.py  # 从 ok_geo.csv 提取区级边界
    └── extract_geojson.py           # 旧版市级边界提取脚本
```

## 数据来源

| 数据 | 来源 | 说明 |
|------|------|------|
| 区划边界 | [AreaCity-JsSpider-StatsGov](https://github.com/xiangyuecn/AreaCity-JsSpider-StatsGov) | `ok_geo.csv`，GCJ-02 坐标系 |
| 用户数据 | `user_list.xlsx` | 按省市区聚合统计客户数 |
| 门店数据 | `store_list.xlsx` | 飞书「开业门店清单-有售后视图」快照；含高德定位经纬度 |
| 城市清单 | `top-30-cities-list.xlsx` | 30 个目标城市 |

## 本地运行

```bash
# 克隆仓库
git clone https://github.com/kaisonlau8/TOP30_cities_map_heat.git
cd TOP30_cities_map_heat

# 启动本地服务（需 Python 3）
python3 -m http.server 8080

# 浏览器访问
open http://localhost:8080
```

> 必须通过 HTTP 服务访问，直接打开 `index.html` 文件会因跨域限制无法加载 GeoJSON 数据。

## 更新数据

### 1. 更新用户统计

从 `user_list.xlsx` 重新生成 `user_city_district.csv`：

```python
import pandas as pd
import openpyxl

wb = openpyxl.load_workbook('data/user_list.xlsx')
ws = wb.active
rows = []
for row in ws.iter_rows(min_row=2, values_only=True):
    province = row[3] or ''
    city = row[4] or ''
    district = row[5] or ''
    if province and city and district:
        rows.append((province, city, district))

df = pd.DataFrame(rows, columns=['省', '市', '区'])
result = df.groupby(['省', '市', '区']).size().reset_index(name='用户数')
result.to_csv('data/user_city_district.csv', index=False, encoding='utf-8-sig')
```

### 2. 重新生成 app_data.json

```bash
python3 scripts/build_app_data.py   # 或参考仓库内数据处理逻辑
```

也可在 `data/app_data.json` 中直接修改对应城市的区县级用户数。

### 3. 更新区级边界（可选）

若 AreaCity 数据源有更新，下载 `ok_geo.csv.7z` 后执行：

```bash
python3 scripts/extract_district_geojson.py
```

### 4. 部署

推送到 `main` 分支后，GitHub Actions 会自动部署到 Pages：

```bash
git add -A
git commit -m "update: 更新数据"
git push origin main
```

## GitHub Pages 部署

- **部署方式**：GitHub Actions（`.github/workflows/pages.yml`）
- **触发条件**：推送到 `main` 分支
- **自定义域名**：`m-hero-top30-cities-map-heat.41box.com`（`CNAME` 文件）

### DNS 配置

| 类型 | 主机记录 | 记录值 |
|------|----------|--------|
| CNAME | m-hero-top30-cities-map-heat | `kaisonlau8.github.io` |

在仓库 **Settings → Pages** 中开启 **Enforce HTTPS**（DNS 生效后）。

## 30 城市列表

| 省份 | 城市 |
|------|------|
| 湖北 | 武汉 |
| 四川 | 成都 |
| 广东 | 深圳、广州、佛山、东莞 |
| 北京 | 北京 |
| 陕西 | 西安 |
| 上海 | 上海 |
| 浙江 | 杭州、金华、宁波 |
| 河南 | 郑州 |
| 重庆 | 重庆 |
| 新疆 | 乌鲁木齐 |
| 山东 | 青岛、济南 |
| 湖南 | 长沙 |
| 贵州 | 贵阳 |
| 天津 | 天津 |
| 福建 | 厦门 |
| 辽宁 | 沈阳 |
| 黑龙江 | 哈尔滨 |
| 吉林 | 长春 |
| 安徽 | 合肥 |
| 山西 | 太原 |
| 江苏 | 南京、无锡、苏州 |
| 河北 | 石家庄 |

## 技术栈

- [Leaflet](https://leafletjs.com/) 1.9.4 — 地图渲染
- 高德地图瓦片 — 中文底图
- 纯 HTML / CSS / JavaScript，无构建工具依赖

## 许可证

- 本项目代码：MIT
- 区划边界数据：遵循 [AreaCity-JsSpider-StatsGov](https://github.com/xiangyuecn/AreaCity-JsSpider-StatsGov) 开源协议
