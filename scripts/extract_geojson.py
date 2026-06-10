#!/usr/bin/env python3
"""
从 ok_geo.csv 中提取指定城市的边界数据，转换为 GeoJSON 格式。
每个城市生成一个独立的 geojson 文件。
"""

import csv
import json
import os
import sys
import openpyxl

csv.field_size_limit(sys.maxsize)

# 读取城市清单（脚本位于 scripts/ 目录，数据文件位于项目根目录的 data/ 目录）
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
CITY_LIST_FILE = os.path.join(PROJECT_DIR, "data", "top-30-cities-list.xlsx")
OUTPUT_DIR = os.path.join(PROJECT_DIR, "geojson")
INPUT_CSV = os.path.join(PROJECT_DIR, "ok_geo.csv")

def load_city_list():
    """从 xlsx 文件中读取城市清单，返回 [(省份, 城市), ...]"""
    wb = openpyxl.load_workbook(CITY_LIST_FILE)
    ws = wb.active
    cities = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] and row[1]:
            cities.append((str(row[0]).strip(), str(row[1]).strip()))
    return cities

def parse_polygon(polygon_str):
    """
    解析 polygon 字段，返回 GeoJSON 兼容的坐标数组。
    格式："lng lat,...;lng lat,..." 
    多个地块用 ; 分隔，每个地块的坐标点用 , 分隔
    GeoJSON 要求坐标为 [lng, lat] 格式，且 Polygon 需要闭合环
    """
    if not polygon_str or polygon_str == "EMPTY":
        return None

    rings = []
    # 多个地块用 ; 分隔
    blocks = polygon_str.split(";")
    for block in blocks:
        if not block.strip():
            continue
        coords = []
        points = block.split(",")
        for point in points:
            point = point.strip()
            if not point:
                continue
            parts = point.split()
            if len(parts) >= 2:
                lng = float(parts[0])
                lat = float(parts[1])
                coords.append([lng, lat])
        if coords:
            # GeoJSON Polygon 环必须闭合（首尾坐标相同）
            if coords[0] != coords[-1]:
                coords.append(coords[0][:])
            rings.append(coords)

    if not rings:
        return None

    # 如果只有一个地块，是简单的 Polygon
    # 如果多个地块，也是 Polygon（MultiPolygon 在外层处理）
    return rings

def parse_geo(geo_str):
    """解析中心坐标字段，返回 [lng, lat]"""
    if not geo_str or geo_str == "EMPTY":
        return None
    parts = geo_str.strip().split()
    if len(parts) >= 2:
        return [float(parts[0]), float(parts[1])]
    return None

def strip_suffix(name):
    """去掉省份/城市的常见后缀"""
    # 按长度降序排列，优先匹配长后缀
    suffixes = [
        '壮族自治区', '维吾尔自治区', '回族自治区', '内蒙古自治区',
        '特别行政区', '自治区', '省', '市'
    ]
    for s in suffixes:
        if name.endswith(s):
            return name[:-len(s)]
    return name

def city_name_matches(ext_path, province, city):
    """
    检查 ext_path 是否匹配指定的省份和城市。
    ext_path 格式："广东省 深圳市" 或 "北京市 北京市"
    特殊处理：
    - 重庆：直辖市 deep=0 是省级，deep=1 分为"重庆城区"和"重庆郊县"
    - 新疆：ext_path 中是"新疆维吾尔自治区"
    """
    parts = ext_path.split()
    if len(parts) < 2:
        return False

    path_province = parts[0]
    path_city = parts[1]

    prov_match = strip_suffix(path_province) == strip_suffix(province) or path_province == province
    city_match = strip_suffix(path_city) == strip_suffix(city) or path_city == city

    return prov_match and city_match

def main():
    cities = load_city_list()
    print(f"共读取到 {len(cities)} 个城市")

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 建立城市查找映射: 用城市名和省份名匹配
    target_cities = {}
    for province, city in cities:
        key = f"{province}_{city}"
        target_cities[key] = {"province": province, "city": city, "found": False}

    # 读取 CSV 并处理
    found_count = 0
    # 重庆特殊处理：需要合并"重庆城区"和"重庆郊县"
    chongqing_features = []
    chongqing_info = None

    with open(INPUT_CSV, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            deep = int(row['deep'])
            ext_path = row['ext_path']
            name = row['name']
            geo_str = row['geo']
            polygon_str = row['polygon']

            # 特殊处理：重庆是直辖市，deep=0 是省级边界，用省级边界作为重庆整体
            # deep=1 分为"重庆城区"和"重庆郊县"，需要合并
            if deep == 0 and '重庆' in ext_path:
                ck_key = f"重庆_重庆"
                if ck_key in target_cities and not target_cities[ck_key]['found']:
                    # 使用省级边界作为重庆整体
                    rings = parse_polygon(polygon_str)
                    center = parse_geo(geo_str)
                    if rings:
                        if len(rings) == 1:
                            geometry = {"type": "Polygon", "coordinates": rings}
                        else:
                            geometry = {"type": "MultiPolygon", "coordinates": [[ring] for ring in rings]}
                        feature = {
                            "type": "Feature",
                            "properties": {
                                "name": "重庆市",
                                "province": "重庆",
                                "city": "重庆",
                                "center": center,
                                "id": int(row['id']),
                                "pid": int(row['pid'])
                            },
                            "geometry": geometry
                        }
                        fc = {"type": "FeatureCollection", "features": [feature]}
                        output_file = os.path.join(OUTPUT_DIR, "重庆.geojson")
                        with open(output_file, 'w', encoding='utf-8') as out:
                            json.dump(fc, out, ensure_ascii=False)
                        target_cities[ck_key]['found'] = True
                        found_count += 1
                        print(f"  已导出: 重庆 重庆 -> {output_file}")
                continue

            # 只处理市级 (deep=1) 的边界数据
            if deep != 1:
                continue

            # 匹配城市
            matched_key = None
            for key, info in target_cities.items():
                if not info['found'] and city_name_matches(ext_path, info['province'], info['city']):
                    matched_key = key
                    break

            if matched_key is None:
                continue

            target_cities[matched_key]['found'] = True
            found_count += 1
            info = target_cities[matched_key]

            # 解析多边形
            rings = parse_polygon(polygon_str)
            center = parse_geo(geo_str)

            if rings is None:
                print(f"  警告: {info['province']} {info['city']} 没有边界数据，跳过")
                continue

            # 构建 GeoJSON Feature
            # 如果只有一个环，使用 Polygon；多个环也使用 Polygon（外环+孔洞或多地块）
            # 实际上，多个地块（如海岛、飞地）应该用 MultiPolygon
            if len(rings) == 1:
                geometry = {
                    "type": "Polygon",
                    "coordinates": rings
                }
            else:
                # 多个地块 -> MultiPolygon
                geometry = {
                    "type": "MultiPolygon",
                    "coordinates": [[ring] for ring in rings]
                }

            feature = {
                "type": "Feature",
                "properties": {
                    "name": name,
                    "province": info['province'],
                    "city": info['city'],
                    "center": center,
                    "id": int(row['id']),
                    "pid": int(row['pid'])
                },
                "geometry": geometry
            }

            feature_collection = {
                "type": "FeatureCollection",
                "features": [feature]
            }

            # 文件名使用城市名（去掉"市"后缀）
            safe_city_name = info['city']
            output_file = os.path.join(OUTPUT_DIR, f"{safe_city_name}.geojson")
            with open(output_file, 'w', encoding='utf-8') as out:
                json.dump(feature_collection, out, ensure_ascii=False)

            print(f"  已导出: {info['province']} {info['city']} -> {output_file}")

    # 检查是否有未找到的城市
    print(f"\n共找到并导出 {found_count}/{len(cities)} 个城市")
    not_found = [info for info in target_cities.values() if not info['found']]
    if not_found:
        print("以下城市未在数据中找到:")
        for info in not_found:
            print(f"  - {info['province']} {info['city']}")

if __name__ == "__main__":
    main()
