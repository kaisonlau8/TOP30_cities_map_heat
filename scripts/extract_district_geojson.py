#!/usr/bin/env python3
"""
从 ok_geo.csv 中提取30个城市所有区的边界数据，转换为 GeoJSON 格式。
每个城市生成一个 geojson 文件，包含该城市所有区的区级边界。
"""

import csv
import json
import os
import sys
import openpyxl

csv.field_size_limit(sys.maxsize)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
CITY_LIST_FILE = os.path.join(PROJECT_DIR, "data", "top-30-cities-list.xlsx")
OUTPUT_DIR = os.path.join(PROJECT_DIR, "geojson")
INPUT_CSV = os.path.join(PROJECT_DIR, "ok_geo.csv")

def strip_suffix(name):
    suffixes = [
        '壮族自治区', '维吾尔自治区', '回族自治区', '内蒙古自治区',
        '特别行政区', '自治区', '省', '市'
    ]
    for s in suffixes:
        if name.endswith(s):
            return name[:-len(s)]
    return name

def load_city_list():
    wb = openpyxl.load_workbook(CITY_LIST_FILE)
    ws = wb.active
    cities = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] and row[1]:
            cities.append((str(row[0]).strip(), str(row[1]).strip()))
    return cities

def parse_polygon(polygon_str):
    if not polygon_str or polygon_str == "EMPTY":
        return None
    rings = []
    for block in polygon_str.split(";"):
        if not block.strip():
            continue
        coords = []
        for point in block.split(","):
            point = point.strip()
            if not point:
                continue
            parts = point.split()
            if len(parts) >= 2:
                coords.append([float(parts[0]), float(parts[1])])
        if coords:
            if coords[0] != coords[-1]:
                coords.append(coords[0][:])
            rings.append(coords)
    return rings if rings else None

def parse_geo(geo_str):
    if not geo_str or geo_str == "EMPTY":
        return None
    parts = geo_str.strip().split()
    return [float(parts[0]), float(parts[1])] if len(parts) >= 2 else None

def path_matches(ext_path, province, city):
    parts = ext_path.split()
    if len(parts) < 2:
        return False
    prov_match = strip_suffix(parts[0]) == strip_suffix(province) or parts[0] == province
    city_match = strip_suffix(parts[1]) == strip_suffix(city) or parts[1] == city
    return prov_match and city_match

def main():
    cities = load_city_list()
    print(f"共读取到 {len(cities)} 个城市")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 读取所有行
    print("正在读取数据...")
    all_rows = []
    with open(INPUT_CSV, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for row in reader:
            all_rows.append(row)
    print(f"共读取 {len(all_rows)} 行")

    # 构建id->row的索引
    row_by_id = {}
    for row in all_rows:
        row_by_id[int(row['id'])] = row

    # 找到30个城市对应的ID集合（用于收集区的pid）
    # 对于非直辖市: city_row(deep=1) 的id 就是区级的pid
    # 对于直辖市:   province_row(deep=0) 下有多个deep=1行（如北京有"北京市"，重庆有"重庆城区"+"重庆郊县"）
    #             区级的pid是这些deep=1行的id

    for province, city in cities:
        key = f"{province}_{city}"
        is_municipality = (province == city)  # 直辖市

        # 找出该城市所有区级数据应匹配的pid列表
        district_pids = set()

        if is_municipality:
            # 找到省级行
            province_id = None
            for row in all_rows:
                if int(row['deep']) == 0 and strip_suffix(row['ext_path']) == strip_suffix(province):
                    province_id = int(row['id'])
                    break
            if province_id is None:
                print(f"  警告: 未找到 {province} 省级数据")
                continue
            # 找到所有pid=province_id的deep=1行
            for row in all_rows:
                if int(row['pid']) == province_id and int(row['deep']) == 1:
                    district_pids.add(int(row['id']))
        else:
            # 找到市级行
            city_id = None
            for row in all_rows:
                if int(row['deep']) == 1 and path_matches(row['ext_path'], province, city):
                    city_id = int(row['id'])
                    break
            if city_id is None:
                print(f"  警告: 未找到 {province} {city} 市级数据")
                continue
            district_pids.add(city_id)

        # 收集所有区级(deep=2)数据
        features = []
        for row in all_rows:
            if int(row['deep']) == 2 and int(row['pid']) in district_pids:
                rings = parse_polygon(row['polygon'])
                center = parse_geo(row['geo'])
                if rings is None:
                    continue

                if len(rings) == 1:
                    geometry = {"type": "Polygon", "coordinates": rings}
                else:
                    geometry = {"type": "MultiPolygon", "coordinates": [[ring] for ring in rings]}

                feature = {
                    "type": "Feature",
                    "properties": {
                        "name": row['name'],
                        "id": int(row['id']),
                        "pid": int(row['pid']),
                        "center": center,
                        "ext_path": row['ext_path']
                    },
                    "geometry": geometry
                }
                features.append(feature)

        fc = {"type": "FeatureCollection", "features": features}
        output_file = os.path.join(OUTPUT_DIR, f"{city}.geojson")
        with open(output_file, 'w', encoding='utf-8') as out:
            json.dump(fc, out, ensure_ascii=False)
        print(f"  已导出: {province} {city} -> {output_file} ({len(features)} 个区)")

if __name__ == "__main__":
    main()
