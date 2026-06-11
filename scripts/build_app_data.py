#!/usr/bin/env python3
"""从 Excel/CSV 数据生成前端使用的 app_data.json"""

import json
import os
import openpyxl
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "data")


def strip_city_suffix(city):
    for suffix in ['市', '地区', '自治州']:
        if city.endswith(suffix):
            return city[:-len(suffix)]
    return city


def load_city_list():
    wb = openpyxl.load_workbook(os.path.join(DATA_DIR, "top-30-cities-list.xlsx"))
    ws = wb.active
    cities = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] and row[1]:
            cities.append({"province": str(row[0]).strip(), "city": str(row[1]).strip()})

    province_map = {}
    for c in cities:
        province_map.setdefault(c["province"], []).append(c["city"])

    return [{"province": p, "cities": sorted(cs)} for p, cs in province_map.items()]


def load_user_data():
    df = pd.read_csv(os.path.join(DATA_DIR, "user_city_district.csv"), encoding="utf-8-sig")
    user_data = {}
    for _, row in df.iterrows():
        city_key = strip_city_suffix(row['市'])
        user_data.setdefault(city_key, {})[row['区']] = int(row['用户数'])
    return user_data


def load_store_data():
    wb = openpyxl.load_workbook(os.path.join(DATA_DIR, "store_list.xlsx"))
    ws = wb.active
    store_data = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row[2] or not row[3] or not row[4]:
            continue
        city_key = strip_city_suffix(str(row[3]).strip())
        store_data.setdefault(city_key, []).append({
            "name": str(row[1]).strip() if row[1] else "",
            "code": str(row[0]).strip() if row[0] else "",
            "district": str(row[4]).strip(),
            "province": str(row[2]).strip(),
        })
    return store_data


def main():
    output = {
        "cityList": load_city_list(),
        "userData": load_user_data(),
        "storeData": load_store_data(),
    }
    out_path = os.path.join(DATA_DIR, "app_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"已生成: {out_path}")
    print(f"  省份: {len(output['cityList'])}")
    print(f"  用户城市: {len(output['userData'])}")
    print(f"  门店城市: {len(output['storeData'])}")


if __name__ == "__main__":
    main()
