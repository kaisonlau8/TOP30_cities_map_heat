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
    """门店来自 data/store_list.xlsx（飞书「开业门店清单-有售后视图」快照 + 高德定位）。

    列：门店编码, 门店名称, 省份, 城市, 区, [门店地址], [经度], [纬度]
    有经纬度时前端按坐标落点；无坐标时仍按区中心兼容旧数据。
    """
    wb = openpyxl.load_workbook(os.path.join(DATA_DIR, "store_list.xlsx"))
    ws = wb.active
    headers = [str(c.value).strip() if c.value is not None else "" for c in next(ws.iter_rows(min_row=1, max_row=1))]
    # flexible header map
    idx = {h: i for i, h in enumerate(headers)}

    def col(*names):
        for n in names:
            if n in idx:
                return idx[n]
        return None

    i_code = col("门店编码", "code")
    i_name = col("门店名称", "name")
    i_prov = col("省份", "province")
    i_city = col("城市", "city")
    i_dist = col("区", "district")
    i_addr = col("门店地址", "address")
    i_lng = col("经度", "lng", "lon", "longitude")
    i_lat = col("纬度", "lat", "latitude")

    store_data = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if i_prov is None or i_city is None or i_dist is None:
            continue
        if not row[i_prov] or not row[i_city] or not row[i_dist]:
            continue
        city_key = strip_city_suffix(str(row[i_city]).strip())
        item = {
            "name": str(row[i_name]).strip() if i_name is not None and row[i_name] else "",
            "code": str(row[i_code]).strip() if i_code is not None and row[i_code] else "",
            "district": str(row[i_dist]).strip(),
            "province": str(row[i_prov]).strip(),
        }
        if i_addr is not None and row[i_addr]:
            item["address"] = str(row[i_addr]).strip()
        if i_lng is not None and i_lat is not None and row[i_lng] not in (None, "") and row[i_lat] not in (None, ""):
            try:
                item["lng"] = float(row[i_lng])
                item["lat"] = float(row[i_lat])
            except (TypeError, ValueError):
                pass
        store_data.setdefault(city_key, []).append(item)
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
    n_stores = sum(len(v) for v in output["storeData"].values())
    n_with_xy = sum(1 for v in output["storeData"].values() for s in v if "lng" in s and "lat" in s)
    print(f"已生成: {out_path}")
    print(f"  省份: {len(output['cityList'])}")
    print(f"  用户城市: {len(output['userData'])}")
    print(f"  门店城市: {len(output['storeData'])}")
    print(f"  门店数: {n_stores}（含坐标 {n_with_xy}）")


if __name__ == "__main__":
    main()
