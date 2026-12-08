#!/usr/bin/env python3
"""
Lấy thời tiết 01/01/2026 -> nay cho 126 xã/phường mới của Hà Nội (tại điểm đại diện
nằm trong mỗi xã/phường) từ Open-Meteo.

Cần:   ha_noi_xa_phuong.geojson cùng thư mục
Chạy:  py lay_thoi_tiet_xa.py          (mất vài phút; chạy lại sẽ bỏ qua nhóm đã tải)
Ra:    thoi_tiet_xa_2026.csv

Lưu ý: Open-Meteo dùng lưới dữ liệu ~ 10-25 km, nên các xã sát nhau sẽ có số liệu giống nhau
(bản đồ thấy từng "mảng" màu). Đây là giới hạn của nguồn dữ liệu, không phải lỗi.
"""
import datetime as dt
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import requests

GEOJSON = "ha_noi_xa_phuong.geojson"
OUT = "thoi_tiet_xa_2026.csv"
START = dt.date(2026, 1, 1)
NHOM = 8  # số xã mỗi lần gọi API
DAILY_CO_BAN = ("temperature_2m_max,temperature_2m_min,temperature_2m_mean,precipitation_sum,"
                "sunshine_duration,wind_speed_10m_max,wind_gusts_10m_max")
DAILY = DAILY_CO_BAN + ",wind_speed_10m_mean,relative_humidity_2m_mean"
COT_MOI = ["wind_speed_10m_mean", "relative_humidity_2m_mean"]  # CSV cũ thiếu các cột này -> tải lại
URL_AQ = "https://air-quality-api.open-meteo.com/v1/air-quality"


def goi(url, params):
    for lan in range(6):
        r = requests.get(url, params=params, timeout=90)
        if r.status_code == 429:  # quá giới hạn: đợi rồi thử lại
            cho = 20 * (lan + 1)
            print(f"   (bị giới hạn tốc độ, đợi {cho}s)")
            time.sleep(cho)
            continue
        r.raise_for_status()
        j = r.json()
        return j if isinstance(j, list) else [j]
    raise RuntimeError("Open-Meteo từ chối nhiều lần, thử lại sau ít phút.")


def lay_nhom(xa):
    today = dt.date.today()
    cutoff = today - dt.timedelta(days=7)  # archive trễ ~5 ngày
    lat = ",".join(str(x["lat"]) for x in xa)
    lon = ",".join(str(x["lon"]) for x in xa)
    chung = {"latitude": lat, "longitude": lon, "daily": DAILY, "timezone": "Asia/Bangkok"}
    a = goi("https://archive-api.open-meteo.com/v1/archive",
            {**chung, "start_date": START.isoformat(), "end_date": cutoff.isoformat()})
    try:
        f = goi("https://api.open-meteo.com/v1/forecast", {**chung, "past_days": 8, "forecast_days": 1})
    except requests.HTTPError:  # nếu API forecast không nhận biến mới thì bỏ biến đó (cột để trống)
        f = goi("https://api.open-meteo.com/v1/forecast",
                {**chung, "daily": DAILY_CO_BAN, "past_days": 8, "forecast_days": 1})
    khung = []
    for x, ja, jf in zip(xa, a, f):
        d = pd.concat([pd.DataFrame(ja["daily"]), pd.DataFrame(jf["daily"])])
        d = d.drop_duplicates("time", keep="first")
        d["time"] = pd.to_datetime(d["time"])
        d = d[(d.time.dt.date >= START) & (d.time.dt.date <= today)].sort_values("time")
        d.insert(0, "diem", x["diem"])
        d.insert(1, "lat", x["lat"])
        d.insert(2, "lon", x["lon"])
        khung.append(d)
    return pd.concat(khung, ignore_index=True)


def lay_pm25(xa):
    """PM2.5 trung bình ngày (µg/m³) từ CAMS qua Open-Meteo Air Quality API.
    Dữ liệu có độ phân giải thô (~45 km) nên gom các xã về lưới 0,2° để đỡ gọi API."""
    luoi = {}
    for x in xa:
        k = (round(round(x["lat"] * 5) / 5, 1), round(round(x["lon"] * 5) / 5, 1))
        luoi.setdefault(k, []).append(x["diem"])
    khoa = list(luoi)
    today = dt.date.today()
    khoang, d = [], START
    while d <= today:  # cắt khoảng ngày thành đoạn ~100 ngày
        e = min(d + dt.timedelta(days=99), today)
        khoang.append((d, e))
        d = e + dt.timedelta(days=1)
    rows = []
    for i in range(0, len(khoa), 10):
        nhom = khoa[i:i + 10]
        print(f"   PM2.5: điểm lưới {i + 1}-{i + len(nhom)}/{len(khoa)}")
        for d1, d2 in khoang:
            res = goi(URL_AQ, {"latitude": ",".join(str(k[0]) for k in nhom),
                               "longitude": ",".join(str(k[1]) for k in nhom),
                               "hourly": "pm2_5", "start_date": d1.isoformat(),
                               "end_date": d2.isoformat(), "timezone": "Asia/Bangkok"})
            for k, j in zip(nhom, res):
                h = pd.DataFrame(j["hourly"])
                h["time"] = pd.to_datetime(h["time"]).dt.normalize()
                tb = h.groupby("time")["pm2_5"].agg(
                    lambda s: s.mean() if s.notna().sum() >= 12 else np.nan)
                for t, v in tb.items():
                    for diem in luoi[k]:
                        rows.append((diem, t, v))
            time.sleep(1)
        time.sleep(4)
    pm = pd.DataFrame(rows, columns=["diem", "time", "pm2_5"])
    pm["pm2_5"] = pm["pm2_5"].round(1)
    return pm


def main():
    with open(GEOJSON, encoding="utf-8") as fh:
        xa = [f["properties"] for f in json.load(fh)["features"]]
    da_co = set()
    cu = None
    if os.path.exists(OUT):
        cu = pd.read_csv(OUT, encoding="utf-8-sig", parse_dates=["time"])
        if not all(c in cu.columns for c in COT_MOI):
            print("CSV cũ thiếu cột độ ẩm/gió trung bình -> tải lại toàn bộ.")
            cu = None
        else:
            da_co = set(cu.diem.unique())
    can = [x for x in xa if x["diem"] not in da_co]
    print(f"{len(xa)} xã/phường, đã có {len(da_co)}, cần tải {len(can)}")
    kq = [cu] if cu is not None else []
    for i in range(0, len(can), NHOM):
        nhom = can[i:i + NHOM]
        print(f"[{min(i + NHOM, len(can))}/{len(can)}] {nhom[0]['diem']} ...")
        try:
            kq.append(lay_nhom(nhom))
        except Exception as e:  # noqa: BLE001
            print("  ! lỗi:", e, file=sys.stderr)
            break
        out = pd.concat(kq, ignore_index=True)
        out["nang_gio"] = (out["sunshine_duration"] / 3600).round(1)
        out.to_csv(OUT, index=False, encoding="utf-8-sig")  # lưu dần để chạy lại không mất
        time.sleep(8)
    if not os.path.exists(OUT):
        sys.exit("Chưa tải được dữ liệu nào.")

    out = pd.read_csv(OUT, encoding="utf-8-sig", parse_dates=["time"])
    if "pm2_5" not in out.columns or out["pm2_5"].isna().all():
        print("Tải bụi mịn PM2.5 ...")
        try:
            pm = lay_pm25(xa)
            out = out.drop(columns=["pm2_5"], errors="ignore").merge(pm, on=["diem", "time"], how="left")
            out.to_csv(OUT, index=False, encoding="utf-8-sig")
        except Exception as e:  # noqa: BLE001
            print("  ! Không tải được PM2.5 (bản đồ vẫn chạy, chỉ thiếu chỉ tiêu bụi mịn):", e, file=sys.stderr)
    print(f"Xong: {OUT} ({out.diem.nunique()} xã/phường, {out.time.nunique()} ngày)")


if __name__ == "__main__":
    main()
