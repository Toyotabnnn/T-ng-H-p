#!/usr/bin/env python3
"""
Dashboard thời tiết toàn Hà Nội (Streamlit).

Cài:   py -m pip install streamlit pandas plotly folium requests
Lấy dữ liệu:  py thoi_tiet_ha_noi.py      (tạo thoi_tiet_ha_noi_2026.csv, ha_noi_ranh_gioi.geojson)
Chạy:  py -m streamlit run streamlit_thoi_tiet.py

Vẫn đọc được file cũ thoi_tiet_2026.csv (một điểm Tằng My). Tab "Bản đồ" dùng ban_do_tang_my.py
(đặt cùng thư mục) cho lớp ranh giới xã Phúc Thịnh.
"""
import json
import os

import branca.colormap as bcm
import folium
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

try:
    import ban_do_tang_my as bd
    LOI_BD = None
except Exception as e:  # noqa: BLE001
    bd, LOI_BD = None, str(e)

THU_MUC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "weather")
CSV_XA = os.path.join(THU_MUC, "thoi_tiet_xa_2026.csv")          # 126 xã/phường (lay_thoi_tiet_xa.py)
GEOJSON_XA = os.path.join(THU_MUC, "ha_noi_xa_phuong.geojson")   # ranh giới 126 xã/phường mới
BANG_MAU_HC = ["#f6d186", "#a8d5ba", "#f4a6a6", "#a6c8f0", "#d7b8e8", "#f9e79f"]
CSV_HN = "thoi_tiet_ha_noi_2026.csv"
CSV_CU = os.path.join(THU_MUC, "thoi_tiet_2026.csv")
GEOJSON_HN = "ha_noi_ranh_gioi.geojson"
TOAN_HN = "Toàn Hà Nội (trung bình các điểm)"
MAU = {"Nắng": "#fbc02d", "Âm u": "#90a4ae", "Mưa": "#1e88e5"}



# ---------------------------------------------------------------- Hàm phụ
def vn(x, nd=0):
    """Định dạng số kiểu Việt Nam: 2.141 và 25,7."""
    t = f"{x:,.{nd}f}"
    return t.replace(",", "_").replace(".", ",").replace("_", ".")


@st.cache_data
def doc_du_lieu(nguon, mtime=0):
    df = pd.read_csv(nguon, encoding="utf-8-sig", parse_dates=["time"])
    if "nang_gio" not in df.columns and "sunshine_duration" in df.columns:
        df["nang_gio"] = (df["sunshine_duration"] / 3600).round(1)
    if "diem" not in df.columns:  # file cũ một điểm
        df["diem"] = "Tằng My (Phúc Thịnh)"
        df["lat"], df["lon"] = 21.1990, 105.8000
    return df.sort_values(["diem", "time"]).reset_index(drop=True)


@st.cache_data
def tai_xa_phuong():
    if os.path.exists(GEOJSON_XA):
        with open(GEOJSON_XA, encoding="utf-8") as f:
            return json.load(f)
    return None


@st.cache_data
def tai_ranh_gioi_ha_noi():
    if os.path.exists(GEOJSON_HN):
        with open(GEOJSON_HN, encoding="utf-8") as f:
            return json.load(f)
    return None


@st.cache_data(show_spinner="Đang tải ranh giới xã Phúc Thịnh từ OpenStreetMap...")
def tai_phuc_thinh():
    if bd is None:
        return None, "Thiếu ban_do_tang_my.py"
    try:
        if os.path.exists(bd.GEOJSON_TU_CHON):
            return bd.load_geojson_geometry(bd.GEOJSON_TU_CHON), None
        g, _ = bd.get_boundary("Xã Phúc Thịnh, Hà Nội, Việt Nam", must_contain=("Phúc Thịnh", "Hà Nội"))
        if g and 0.6 <= bd.area_km2(g) / bd.DIEN_TICH_PHUC_THINH_KM2 <= 1.4:
            return g, None
        return None, "Polygon OSM của xã Phúc Thịnh thiếu hoặc sai nên không vẽ."
    except Exception as e:  # noqa: BLE001
        return None, f"Lỗi tải ranh giới Phúc Thịnh: {e}"


# ---------------------------------------------------------------- Dữ liệu
st.sidebar.header("Dữ liệu")
tep = st.sidebar.file_uploader("Tải file CSV (tùy chọn)", type="csv")
if tep is not None:
    dfall = doc_du_lieu(tep)
elif os.path.exists(CSV_XA):
    dfall = doc_du_lieu(CSV_XA, os.path.getmtime(CSV_XA))
elif os.path.exists(CSV_HN):
    dfall = doc_du_lieu(CSV_HN, os.path.getmtime(CSV_HN))
elif os.path.exists(CSV_CU):
    dfall = doc_du_lieu(CSV_CU, os.path.getmtime(CSV_CU))
else:
    st.error("Không thấy thoi_tiet_xa_2026.csv. Chạy `py lay_thoi_tiet_xa.py` trước, hoặc tải file CSV lên ở thanh bên.")
    st.stop()

cot_can = {"time", "temperature_2m_max", "temperature_2m_min", "temperature_2m_mean", "precipitation_sum"}
if not cot_can.issubset(dfall.columns):
    st.error("CSV thiếu cột: " + ", ".join(sorted(cot_can - set(dfall.columns))))
    st.stop()

co_nang = "nang_gio" in dfall.columns and dfall["nang_gio"].notna().any()
co_gio = "wind_speed_10m_max" in dfall.columns
cot_gio_tb = "wind_speed_10m_mean" if "wind_speed_10m_mean" in dfall.columns else "wind_speed_10m_max"
co_gio_tb = cot_gio_tb in dfall.columns
co_am = "relative_humidity_2m_mean" in dfall.columns and dfall["relative_humidity_2m_mean"].notna().any()
co_pm = "pm2_5" in dfall.columns and dfall["pm2_5"].notna().any()
ds_diem = sorted(dfall.diem.unique())
xa_geo = tai_xa_phuong()
nhieu_diem = len(ds_diem) > 1

# ---------------------------------------------------------------- Bộ lọc
st.sidebar.header("Bộ lọc")
ngay_min, ngay_max = dfall.time.min().date(), dfall.time.max().date()
khoang = st.sidebar.date_input("Khoảng ngày", (ngay_min, ngay_max), min_value=ngay_min, max_value=ngay_max)
d1, d2 = khoang if isinstance(khoang, tuple) and len(khoang) == 2 else (ngay_min, ngay_max)

khu_vuc = TOAN_HN
if nhieu_diem:
    khu_vuc = st.sidebar.selectbox("Khu vực xem chi tiết", [TOAN_HN] + ds_diem)

st.sidebar.header("Ngưỡng phân loại")
nguong_mua = st.sidebar.number_input("Ngày mưa: tổng mưa ≥ (mm)", 0.1, 9.9, 1.0, 0.1)
nguong_nang = st.sidebar.number_input("Ngày nắng: giờ nắng ≥", 0.0, 12.0, 5.0, 0.5) if co_nang else None

CHI_TIEU = {"Nhiệt độ TB (°C)": "tb", "Lượng mưa TB (mm/ngày)": "mua_tb"}
if co_gio_tb:
    CHI_TIEU["Sức gió TB (km/h)"] = "gio_tb"
if co_am:
    CHI_TIEU["Độ ẩm không khí TB (%)"] = "am_tb"
if co_pm:
    CHI_TIEU["Bụi mịn PM2.5 TB (µg/m³)"] = "pm25_tb"
CHI_TIEU.update({"Tổng mưa (mm)": "mua", "Số ngày mưa": "ngay_mua", "Nhiệt độ cao nhất (°C)": "mx"})
if co_nang:
    CHI_TIEU.update({"Số ngày nắng": "ngay_nang", "Tổng giờ nắng": "gio_nang"})
chi_tieu = st.sidebar.selectbox("Tô màu bản đồ theo (xanh = thấp, đỏ = cao)", list(CHI_TIEU))

# ---------------------------------------------------------------- Phân nhóm điều kiện thời tiết
MAU_NHOM = ["#1a9850", "#a6d96a", "#fee08b", "#fdae61", "#d73027"]   # xanh (thấp) -> đỏ (cao)
# Ngưỡng cố định theo ý nghĩa thực tế: chênh nhỏ giữa hai xã không làm đổi màu
NGUONG_CO_DINH = {
    "tb": ([20, 24, 26, 28], ["Mát", "Dễ chịu", "Ấm", "Nóng", "Rất nóng"], "°C"),
    "mua_tb": ([2, 4, 6, 8], ["Rất ít mưa", "Ít mưa", "Mưa vừa", "Mưa nhiều", "Mưa rất nhiều"], "mm/ngày"),
    "gio_tb": ([8, 12, 16, 20], ["Rất nhẹ", "Nhẹ", "Vừa", "Khá mạnh", "Mạnh"], "km/h"),
    "am_tb": ([60, 70, 80, 90], ["Khô", "Hơi khô", "Vừa", "Ẩm", "Rất ẩm"], "%"),
    "pm25_tb": ([12, 35.5, 55.5, 150.5], ["Tốt", "Trung bình", "Kém", "Xấu", "Rất xấu"], "µg/m³"),
}
NHAN_TUONG_DOI = ["Thấp hơn nhiều", "Thấp hơn", "Gần mức TB", "Cao hơn", "Cao hơn nhiều"]


def tao_nhom(cot, v):
    """Trả về (danh sách cạnh, danh sách nhãn) để chia các xã/phường thành 5 nhóm."""
    if cot in NGUONG_CO_DINH:
        edges, ten, don_vi = NGUONG_CO_DINH[cot]
        ghi_chu = "ngưỡng cố định"
    else:   # tổng/số ngày: so với mức trung bình của toàn thành phố (±3% và ±10%)
        m = float(v.mean())
        edges = [m * 0.90, m * 0.97, m * 1.03, m * 1.10]
        ten, don_vi, ghi_chu = NHAN_TUONG_DOI, "", "so với TB toàn thành phố"
    f = lambda x: vn(x, 1)
    dau = f"{{}}{(' ' + don_vi) if don_vi else ''}"
    khoang = [f"dưới {f(edges[0])}"] + [f"{f(a)} – {f(b)}" for a, b in zip(edges[:-1], edges[1:])] \
        + [f"từ {f(edges[-1])}"]
    nhan = [f"{t} ({k}{(' ' + don_vi) if don_vi else ''})" for t, k in zip(ten, khoang)]
    return edges, nhan, ghi_chu


def chon_nhom(edges, x):
    return sum(x >= e for e in edges)   # 0..4


def gan_nhan(x):
    x = x.copy()
    x["co_mua"] = x.precipitation_sum >= nguong_mua
    if co_nang:
        loai = pd.Series("Âm u", index=x.index)
        loai[x.nang_gio >= nguong_nang] = "Nắng"
        loai[x.co_mua] = "Mưa"
        x["loai_ngay"] = loai
    return x


da = dfall[(dfall.time.dt.date >= d1) & (dfall.time.dt.date <= d2)]
if da.empty:
    st.warning("Không có dữ liệu trong khoảng ngày đã chọn.")
    st.stop()
da = gan_nhan(da)

# số liệu theo khu vực đang xem
if khu_vuc == TOAN_HN:
    d = da.groupby("time").mean(numeric_only=True).reset_index()
    d = gan_nhan(d)
else:
    d = da[da.diem == khu_vuc].reset_index(drop=True)
d["thang"] = d.time.dt.month
so_ngay_thang = d.groupby("thang").size()
nhan_thang = {m: f"T{m}" + ("*" if n < 28 else "") for m, n in so_ngay_thang.items()}


def thong_ke_diem(x):
    g = x.groupby("diem")
    ts = g.agg(lat=("lat", "first"), lon=("lon", "first"),
               tb=("temperature_2m_mean", "mean"), mx=("temperature_2m_max", "max"),
               mn=("temperature_2m_min", "min"), mua=("precipitation_sum", "sum"),
               ngay_mua=("co_mua", "sum"))
    ts["mua_tb"] = g["precipitation_sum"].mean()
    if co_gio_tb:
        ts["gio_tb"] = g[cot_gio_tb].mean()
    if co_am:
        ts["am_tb"] = g["relative_humidity_2m_mean"].mean()
    if co_pm:
        ts["pm25_tb"] = g["pm2_5"].mean()
    if co_nang:
        ts["ngay_nang"] = g["loai_ngay"].apply(lambda s: (s == "Nắng").sum())
        ts["gio_nang"] = g["nang_gio"].sum()
    return ts.round(1)


# ---------------------------------------------------------------- Tiêu đề + KPI
st.title("🌦️ Thời tiết Hà Nội 2026" + ("" if khu_vuc == TOAN_HN else f" – {khu_vuc}"))
mo_ta = (f"{len(ds_diem)} {'xã/phường' if xa_geo else 'điểm đại diện'}, số liệu là trung bình" if khu_vuc == TOAN_HN and nhieu_diem
         else khu_vuc)
st.caption(f"{d.time.min():%d/%m/%Y} – {d.time.max():%d/%m/%Y} · {len(d)} ngày · {mo_ta} · "
           "Nguồn: Open-Meteo · Tháng có * chưa đủ ngày")

nong = d.loc[d.temperature_2m_max.idxmax()]
lanh = d.loc[d.temperature_2m_min.idxmin()]
uot = d.loc[d.precipitation_sum.idxmax()]

st.markdown("""<style>
.kpi-grid{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:12px;margin:4px 0 14px}
@media (max-width:1000px){.kpi-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media (max-width:560px){.kpi-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.kpi{border:1px solid rgba(128,128,128,.3);background:rgba(128,128,128,.10);border-radius:10px;
     padding:12px 14px;display:flex;flex-direction:column;justify-content:space-between;min-height:96px}
.kpi .l{font-size:.85rem;opacity:.7}
.kpi .v{font-size:clamp(1.15rem,1.9vw,1.6rem);font-weight:600;line-height:1.3;white-space:nowrap}
.kpi .s{font-size:.8rem;opacity:.7;min-height:1.1em}
</style>""", unsafe_allow_html=True)

kpi = [
    ("Nhiệt độ TB", f"{vn(d.temperature_2m_mean.mean(), 1)} °C", "trung bình ngày"),
    ("Nóng nhất", f"{vn(nong.temperature_2m_max, 1)} °C", f"{nong.time:%d/%m}"),
    ("Lạnh nhất", f"{vn(lanh.temperature_2m_min, 1)} °C", f"{lanh.time:%d/%m}"),
    ("Tổng mưa", f"{vn(d.precipitation_sum.sum())} mm", f"TB {vn(d.precipitation_sum.mean(), 1)} mm/ngày"),
    ("Số ngày mưa", f"{int(d.co_mua.sum())} ngày", f"≥ {vn(nguong_mua, 1)} mm"),
    ("Ngày mưa nhất", f"{vn(uot.precipitation_sum)} mm", f"{uot.time:%d/%m}"),
]
if co_nang:
    n_mua = d.loc[d.co_mua, "precipitation_sum"]
    kpi += [
        ("Ngày nắng", f"{int((d.loai_ngay == 'Nắng').sum())} ngày", f"{vn(100 * (d.loai_ngay == 'Nắng').mean())}% số ngày"),
        ("Ngày âm u", f"{int((d.loai_ngay == 'Âm u').sum())} ngày", ""),
        ("Tổng giờ nắng", f"{vn(d.nang_gio.sum())} giờ", ""),
        ("Giờ nắng TB/ngày", f"{vn(d.nang_gio.mean(), 1)} giờ", ""),
        ("Mưa TB ngày mưa", f"{vn(n_mua.mean() if len(n_mua) else 0, 1)} mm", "chỉ tính ngày mưa"),
        ("Ngày không mưa", f"{int((~d.co_mua).sum())} ngày", ""),
    ]
st.markdown('<div class="kpi-grid">' + "".join(
    f'<div class="kpi"><div class="l">{l}</div><div class="v">{v}</div><div class="s">{sub or "&nbsp;"}</div></div>'
    for l, v, sub in kpi) + "</div>", unsafe_allow_html=True)

if not co_nang:
    st.info("CSV hiện chưa có cột giờ nắng nên chưa vẽ được ngày nắng/âm u. "
            "Hãy chạy lại thoi_tiet_ha_noi.py để tạo CSV đầy đủ.")

# ---------------------------------------------------------------- Tabs
tab_ten = ["Bản đồ"]
if nhieu_diem:
    tab_ten.append("So sánh khu vực")
tab_ten += ["Theo ngày", "Theo tháng", "Phân bố mưa"]
if co_nang:
    tab_ten.append("Nắng / âm u")
if co_am or co_pm:
    tab_ten.append("Độ ẩm / bụi mịn")
if co_gio:
    tab_ten.append("Gió")
tab_ten.append("Dữ liệu")
tabs = dict(zip(tab_ten, st.tabs(tab_ten)))

ts = thong_ke_diem(da)
cot_ct = CHI_TIEU[chi_tieu]
th = da.assign(thang=da.time.dt.month)

# ---- Bản đồ
if xa_geo:
    with tabs["Bản đồ"]:
        c1, c2 = st.columns([4, 1])
        kieu = c2.radio("Kiểu tô màu", ["Theo nhóm", "Thang màu liên tục", "Hành chính (mỗi xã một màu)"])
        theo_nhom = kieu == "Theo nhóm"
        theo_ct = kieu != "Hành chính (mỗi xã một màu)"
        chia = c2.checkbox("Chia 6 khoảng màu", value=True, disabled=kieu != "Thang màu liên tục")
        hien_ten = c2.checkbox("Hiện tên xã/phường", value=False)
        c2.caption(f"Chỉ tiêu: **{chi_tieu}** (đổi ở ô *Tô màu bản đồ theo* ở thanh bên). "
                   "Màu **xanh = thấp, vàng = trung bình, đỏ = cao** (tính trong khoảng ngày đã chọn). "
                   "Rê chuột vào xã/phường để xem số liệu; viền đỏ là khu vực đang chọn.")

        v = ts[cot_ct]
        co_dl = v.dropna()
        if len(co_dl) < len(xa_geo["features"]):
            c1.warning(f"Mới có số liệu cho {len(co_dl)}/{len(xa_geo['features'])} xã/phường; "
                       "các xã còn lại tô xám. Chạy `py lay_thoi_tiet_xa.py` để lấy đủ.")
        cmap = None
        edges, nhan_nhom = None, None
        if theo_nhom and len(co_dl):
            edges, nhan_nhom, ghi_chu = tao_nhom(cot_ct, co_dl)
            dem = pd.Series([chon_nhom(edges, x) for x in co_dl]).value_counts()
            c2.markdown("**Các nhóm** (" + ghi_chu + ")")
            for i in range(5):
                c2.markdown(f"<span style='display:inline-block;width:12px;height:12px;background:{MAU_NHOM[i]};"
                            f"border:1px solid #666;margin-right:6px'></span>{nhan_nhom[i]}: **{int(dem.get(i, 0))}**",
                            unsafe_allow_html=True)
            if dem.nunique() == 1 or (dem > 0).sum() == 1:
                c2.info("Tất cả xã/phường cùng một nhóm: chênh lệch giữa các xã rất nhỏ.")
        if (not theo_nhom) and theo_ct and len(co_dl):
            lo, hi = float(co_dl.min()), float(co_dl.max())
            if hi - lo < 1e-9:
                hi = lo + 1
            # thấp = xanh lá, trung bình = vàng, cao = đỏ
            cmap = bcm.LinearColormap(["#1a9850", "#fee08b", "#d73027"], vmin=lo, vmax=hi)
            if chia and len(co_dl) >= 6:
                try:
                    cmap = cmap.to_step(6, data=sorted(co_dl.tolist()), method="quantiles")
                except Exception:  # noqa: BLE001
                    cmap = cmap.to_step(6)
            cmap.caption = chi_tieu

        feats = []
        for ft in xa_geo["features"]:
            p = dict(ft["properties"])
            gt = v.get(p["diem"], float("nan"))
            p["nhom"] = "—"
            if theo_nhom:
                if edges is not None and pd.notna(gt):
                    k = chon_nhom(edges, gt)
                    p["fill"], p["nhom"] = MAU_NHOM[k], nhan_nhom[k]
                else:
                    p["fill"] = "#cfcfcf"
            elif theo_ct:
                p["fill"] = cmap(gt) if (cmap is not None and pd.notna(gt)) else "#cfcfcf"
            else:
                p["fill"] = BANG_MAU_HC[p["mau"] % len(BANG_MAU_HC)]
            p["gt"] = vn(gt, 1) if pd.notna(gt) else "chưa có dữ liệu"
            feats.append({"type": "Feature", "geometry": ft["geometry"], "properties": p})

        m = folium.Map(location=[21.03, 105.80], zoom_start=10, tiles=None, control_scale=True)
        folium.TileLayer(
            "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
            attr="Esri Light Gray", name="Nền xám nhạt (Esri)").add_to(m)
        folium.TileLayer(
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Street Map", name="Đường phố (Esri)", show=False).add_to(m)
        folium.TileLayer(
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Imagery", name="Vệ tinh (Esri)", show=False).add_to(m)

        folium.GeoJson(
            {"type": "FeatureCollection", "features": feats},
            name="Xã/phường Hà Nội (mới)",
            style_function=lambda f: {
                "fillColor": f["properties"]["fill"], "fillOpacity": 0.85,
                "color": "#d32f2f" if f["properties"]["diem"] == khu_vuc else "#555555",
                "weight": 3 if f["properties"]["diem"] == khu_vuc else 0.6},
            highlight_function=lambda f: {"weight": 2.5, "color": "#000000", "fillOpacity": 0.95},
            tooltip=folium.GeoJsonTooltip(fields=["diem", "gt", "nhom"], aliases=["Xã/phường:", chi_tieu + ":", "Nhóm:"],
                                          sticky=True),
        ).add_to(m)
        if cmap is not None:
            cmap.add_to(m)
        if theo_nhom and nhan_nhom:
            hang = "".join(f'<div><span style="display:inline-block;width:12px;height:12px;background:{MAU_NHOM[i]};'
                           f'border:1px solid #666;margin-right:6px"></span>{nhan_nhom[i]}</div>' for i in range(5))
            m.get_root().html.add_child(folium.Element(
                '<div style="position:fixed;bottom:24px;left:12px;z-index:9999;background:rgba(255,255,255,.92);'
                'padding:8px 10px;border:1px solid #888;border-radius:6px;font-size:12px;color:#222">'
                f'<b>{chi_tieu}</b>{hang}</div>'))
        if hien_ten:
            for p in (f["properties"] for f in feats):
                folium.Marker([p["lat"], p["lon"]], icon=folium.DivIcon(
                    html=f'<div style="font-size:9px;white-space:nowrap;transform:translate(-50%,-50%);'
                         f'color:#222;text-shadow:0 0 2px #fff">{p["ten"]}</div>')).add_to(m)
        folium.LayerControl().add_to(m)
        with c1:
            st.iframe(m.get_root().render(), height=680)
        if len(co_dl) >= 20:
            t1, t2 = st.columns(2)
            xep_v = co_dl.sort_values()
            t1.markdown(f"**10 xã/phường thấp nhất** – {chi_tieu}")
            t1.dataframe(xep_v.head(10).rename("Giá trị").to_frame(), width="stretch")
            t2.markdown(f"**10 xã/phường cao nhất** – {chi_tieu}")
            t2.dataframe(xep_v.tail(10)[::-1].rename("Giá trị").to_frame(), width="stretch")
        if cot_ct == "pm25_tb":
            st.caption("PM2.5 lấy từ mô hình CAMS qua Open-Meteo (độ phân giải ~45 km), không phải số đo trạm "
                       "quan trắc nên các xã gần nhau thường cùng màu.")
        st.caption("Ranh giới: 126 xã/phường mới của Hà Nội (hiệu lực 01/07/2025, không còn quận/huyện), "
                   "nguồn thanglequoc/vietnamese-provinces-database. Thời tiết: Open-Meteo, lấy tại một điểm "
                   "trong mỗi xã nên các xã sát nhau có thể cùng màu.")

if not xa_geo:
    # ---- Bản đồ (kiểu chấm tròn, khi chưa có ranh giới xã/phường)
    with tabs["Bản đồ"]:
        c1, c2 = st.columns([3, 1])
        hien_pt = c2.checkbox("Hiện ranh giới xã Phúc Thịnh", value=False)
        c2.caption("Lớp này lấy từ OpenStreetMap nên có thể thiếu hoặc sai; app sẽ tự bỏ nếu diện tích lệch.")
        tam = [ts.lat.mean(), ts.lon.mean()]
        m = folium.Map(location=tam, zoom_start=9 if nhieu_diem else 13, tiles=None)
        folium.TileLayer(
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Street Map", name="Đường phố (Esri)").add_to(m)
        folium.TileLayer(
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri World Imagery", name="Vệ tinh (Esri)", show=False).add_to(m)
        folium.TileLayer("CartoDB positron", name="Nền sáng (Carto)", show=False).add_to(m)

        ranh = tai_ranh_gioi_ha_noi()
        if ranh:
            folium.GeoJson(ranh, name="Ranh giới Hà Nội",
                           style_function=lambda _: {"color": "#1565c0", "weight": 2.5, "fillOpacity": 0.04},
                           tooltip="Thành phố Hà Nội").add_to(m)
        else:
            c1.caption("Chưa có file ha_noi_ranh_gioi.geojson (chạy thoi_tiet_ha_noi.py) nên chưa vẽ ranh giới Hà Nội.")
        if hien_pt:
            g_pt, loi_pt = tai_phuc_thinh()
            if g_pt:
                folium.GeoJson({"type": "Feature", "geometry": g_pt, "properties": {}},
                               name="Xã Phúc Thịnh",
                               style_function=lambda _: {"color": "#ef6c00", "weight": 2, "fillOpacity": 0.12},
                               tooltip="Xã Phúc Thịnh").add_to(m)
            else:
                c2.warning(loi_pt)

        v = ts[cot_ct]
        lo, hi = float(v.min()), float(v.max())
        if hi - lo < 1e-9:
            hi = lo + 1
        cmap = bcm.linear.YlGnBu_09.scale(lo, hi) if cot_ct in ("mua", "ngay_mua", "gio_nang", "ngay_nang") \
            else bcm.linear.YlOrRd_09.scale(lo, hi)
        cmap.caption = chi_tieu
        cmap.add_to(m)

        th = da.assign(thang=da.time.dt.month)
        for ten, r in ts.iterrows():
            bang = th[th.diem == ten].groupby("thang").agg(
                tb=("temperature_2m_mean", "mean"), mua=("precipitation_sum", "sum"),
                nm=("co_mua", "sum")).round(1)
            dong = "".join(f"<tr><td>T{mm}</td><td>{x['tb']}</td><td>{x['mua']}</td><td>{int(x['nm'])}</td></tr>"
                           for mm, x in bang.iterrows())
            popup = (f"<b>{ten}</b><br><table border=1 cellpadding=3 style='border-collapse:collapse;font-size:12px'>"
                     "<tr><th>Tháng</th><th>°C TB</th><th>Mưa mm</th><th>Ngày mưa</th></tr>" + dong + "</table>")
            chon = ten == khu_vuc
            folium.CircleMarker(
                [r.lat, r.lon], radius=13 if chon else 10, color="#d32f2f" if chon else "#333",
                weight=3 if chon else 1, fill=True, fill_color=cmap(r[cot_ct]), fill_opacity=0.9,
                tooltip=f"{ten}: {vn(r[cot_ct], 1)} ({chi_tieu})", popup=folium.Popup(popup, max_width=380)).add_to(m)

        folium.LatLngPopup().add_to(m)
        folium.LayerControl().add_to(m)
        with c1:
            st.iframe(m.get_root().render(), height=640)
        st.caption("Màu theo chỉ tiêu đang chọn ở thanh bên; bấm vào chấm tròn để xem bảng theo tháng. "
                   "Vị trí các điểm là xấp xỉ, dùng làm đại diện cho khu vực.")

# ---- So sánh khu vực
if nhieu_diem:
    with tabs["So sánh khu vực"]:
        xep = ts[cot_ct].dropna().sort_values()
        tieu_de = f"{chi_tieu} theo khu vực"
        if len(xep) > 30:
            xep = pd.concat([xep.head(15), xep.tail(15)])
            tieu_de = f"{chi_tieu}: 15 khu vực thấp nhất và 15 cao nhất"
        f = go.Figure(go.Bar(x=xep.values, y=xep.index, orientation="h", marker_color="#1e88e5"))
        f.update_layout(title=tieu_de, height=max(380, 28 * len(xep)),
                        margin=dict(t=50), bargap=0.25)
        st.plotly_chart(f, width="stretch")

        opts = {"Tổng mưa (mm)": ("precipitation_sum", "sum"),
                "Nhiệt độ TB (°C)": ("temperature_2m_mean", "mean")}
        if co_nang:
            opts["Tổng giờ nắng"] = ("nang_gio", "sum")
        ten_ct = st.selectbox("Bản đồ nhiệt theo tháng", list(opts))
        cot, ham = opts[ten_ct]
        pv = th.pivot_table(index="diem", columns="thang", values=cot, aggfunc=ham).round(1)
        if len(pv) > 25:  # nhiều xã: chỉ vẽ 25 xã có chỉ tiêu cao nhất
            pv = pv.loc[ts[cot_ct].dropna().nlargest(25).index]
        f = go.Figure(go.Heatmap(z=pv.values, x=[f"T{mm}" for mm in pv.columns], y=pv.index,
                                 colorscale="YlGnBu" if ham == "sum" else "YlOrRd",
                                 colorbar=dict(title=ten_ct)))
        f.update_layout(title=f"{ten_ct} theo tháng và khu vực", height=max(380, 34 * len(pv)),
                        margin=dict(t=50))
        st.plotly_chart(f, width="stretch")

        bang = ts.drop(columns=["lat", "lon"]).rename(columns={
            "tb": "°C TB", "mx": "°C cao nhất", "mn": "°C thấp nhất", "mua": "Tổng mưa (mm)",
            "ngay_mua": "Ngày mưa", "ngay_nang": "Ngày nắng", "gio_nang": "Giờ nắng"})
        st.dataframe(bang, width="stretch")

# ---- Theo ngày
with tabs["Theo ngày"]:
    f = go.Figure()
    f.add_bar(x=d.time, y=d.precipitation_sum, name="Mưa (mm)", yaxis="y2", marker_color="rgba(33,150,243,.45)")
    f.add_scatter(x=d.time, y=d.temperature_2m_max, name="Tmax", line=dict(color="#d32f2f", width=1.5))
    f.add_scatter(x=d.time, y=d.temperature_2m_mean, name="Tmean", line=dict(color="#757575", width=1.5))
    f.add_scatter(x=d.time, y=d.temperature_2m_min, name="Tmin", line=dict(color="#1976d2", width=1.5))
    f.update_layout(height=450, hovermode="x unified", yaxis=dict(title="Nhiệt độ (°C)"),
                    yaxis2=dict(title="Mưa (mm)", overlaying="y", side="right", showgrid=False),
                    legend=dict(orientation="h", y=-0.15), margin=dict(t=30))
    st.plotly_chart(f, width="stretch")

# ---- Theo tháng
with tabs["Theo tháng"]:
    tm = d.groupby("thang").agg(
        tb=("temperature_2m_mean", "mean"), mx=("temperature_2m_max", "max"),
        mn=("temperature_2m_min", "min"), mua=("precipitation_sum", "sum"),
        ngay_mua=("co_mua", "sum")).round(1)
    nhan = [nhan_thang[mm] for mm in tm.index]
    a, b = st.columns(2)
    with a:
        f = go.Figure(go.Bar(x=nhan, y=tm.mua, marker_color="#1e88e5", name="Mưa (mm)"))
        f.update_layout(title="Tổng lượng mưa (mm)", height=350, margin=dict(t=50), bargap=0.25)
        st.plotly_chart(f, width="stretch")
    with b:
        f = go.Figure(go.Bar(x=nhan, y=tm.ngay_mua, marker_color="#64b5f6", name="Ngày mưa"))
        f.update_layout(title=f"Số ngày mưa (≥ {nguong_mua:g} mm)", height=350, margin=dict(t=50), bargap=0.25)
        st.plotly_chart(f, width="stretch")
    f = go.Figure()
    f.add_scatter(x=nhan, y=tm.mx, name="Cao nhất", line=dict(color="#d32f2f"))
    f.add_scatter(x=nhan, y=tm.tb, name="Trung bình", line=dict(color="#757575"))
    f.add_scatter(x=nhan, y=tm.mn, name="Thấp nhất", line=dict(color="#1976d2"))
    f.update_layout(title="Nhiệt độ theo tháng (°C)", height=380, margin=dict(t=50),
                    legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(f, width="stretch")

# ---- Phân bố mưa
with tabs["Phân bố mưa"]:
    p = d.precipitation_sum
    nhom = pd.cut(p, [-0.01, nguong_mua - 0.001, 10, 50, 1e9],
                  labels=[f"Không mưa (< {nguong_mua:g} mm)", "Mưa nhỏ", "Mưa vừa (10–50 mm)",
                          "Mưa to (≥ 50 mm)"]).value_counts().sort_index()
    a, b = st.columns(2)
    with a:
        f = go.Figure(go.Pie(labels=nhom.index, values=nhom.values, hole=0.5))
        f.update_layout(title="Số ngày theo mức mưa", height=380, margin=dict(t=50))
        st.plotly_chart(f, width="stretch")
    with b:
        f = go.Figure(go.Histogram(x=p[p >= nguong_mua], nbinsx=25, marker_color="#1e88e5"))
        f.update_layout(title="Phân bố lượng mưa các ngày mưa", xaxis_title="mm/ngày",
                        yaxis_title="Số ngày", height=380, margin=dict(t=50), bargap=0.12)
        st.plotly_chart(f, width="stretch")
    st.caption("Mức mưa nhỏ (từ ngưỡng đến 10 mm), vừa (10–50 mm), to (≥ 50 mm) là quy ước của dashboard.")

# ---- Nắng / âm u
if co_nang:
    with tabs["Nắng / âm u"]:
        cols = ["Nắng", "Âm u", "Mưa"]
        dem = d.groupby(["thang", "loai_ngay"]).size().unstack(fill_value=0).reindex(columns=cols, fill_value=0)
        f = go.Figure()
        for k in cols:
            f.add_bar(x=[nhan_thang[mm] for mm in dem.index], y=dem[k], name=k, marker_color=MAU[k])
        f.update_layout(barmode="stack", title="Số ngày nắng / âm u / mưa theo tháng",
                        yaxis_title="Số ngày", height=400, margin=dict(t=50), bargap=0.25)
        st.plotly_chart(f, width="stretch")
        gn = d.groupby("thang").nang_gio.sum().round(1)
        f = go.Figure(go.Scatter(x=[nhan_thang[mm] for mm in gn.index], y=gn.values,
                                 mode="lines+markers", line=dict(color="#f9a825")))
        f.update_layout(title="Tổng giờ nắng theo tháng", yaxis_title="giờ", height=350, margin=dict(t=50))
        st.plotly_chart(f, width="stretch")

# ---- Độ ẩm / bụi mịn
if co_am or co_pm:
    with tabs["Độ ẩm / bụi mịn"]:
        if co_am:
            f = go.Figure(go.Scatter(x=d.time, y=d.relative_humidity_2m_mean, mode="lines",
                                     line=dict(color="#039be5")))
            f.update_layout(title="Độ ẩm không khí trung bình ngày (%)", height=340, margin=dict(t=50),
                            yaxis_title="%", hovermode="x unified")
            st.plotly_chart(f, width="stretch")
        if co_pm:
            f = go.Figure(go.Scatter(x=d.time, y=d.pm2_5, mode="lines", line=dict(color="#8e24aa")))
            f.add_hline(y=15, line_dash="dot", line_color="#d32f2f",
                        annotation_text="Khuyến nghị WHO 2021 (24h): 15 µg/m³")
            f.update_layout(title="Bụi mịn PM2.5 trung bình ngày (µg/m³)", height=360, margin=dict(t=50),
                            yaxis_title="µg/m³", hovermode="x unified")
            st.plotly_chart(f, width="stretch")
            pm_t = d.groupby("thang").pm2_5.mean().round(1)
            f = go.Figure(go.Bar(x=[nhan_thang[mm] for mm in pm_t.index], y=pm_t.values, marker_color="#8e24aa"))
            f.update_layout(title="PM2.5 trung bình theo tháng (µg/m³)", height=320, margin=dict(t=50), bargap=0.25)
            st.plotly_chart(f, width="stretch")
            st.caption("Nguồn PM2.5: CAMS (Copernicus) qua Open-Meteo; dữ liệu mô hình, độ phân giải ~45 km.")

# ---- Gió
if co_gio:
    with tabs["Gió"]:
        f = go.Figure()
        f.add_scatter(x=d.time, y=d.wind_speed_10m_max, name="Gió tối đa (km/h)", line=dict(color="#00897b"))
        if "wind_gusts_10m_max" in d.columns:
            f.add_scatter(x=d.time, y=d.wind_gusts_10m_max, name="Gió giật (km/h)", line=dict(color="#e64a19", width=1))
        f.update_layout(height=400, hovermode="x unified", yaxis_title="km/h",
                        legend=dict(orientation="h", y=-0.15), margin=dict(t=30))
        st.plotly_chart(f, width="stretch")

# ---- Dữ liệu
with tabs["Dữ liệu"]:
    hien = da if (nhieu_diem and khu_vuc == TOAN_HN) else d.drop(columns=["thang"])
    st.dataframe(hien, width="stretch", hide_index=True)
    st.download_button("Tải CSV đang hiển thị", hien.to_csv(index=False).encode("utf-8-sig"),
                       "thoi_tiet_loc.csv", "text/csv")
