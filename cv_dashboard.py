"""
Dashboard năng lực xử lý dữ liệu (Bài 1 -> 5) - Streamlit + Plotly
Chạy:  py -m pip install -r requirements.txt
       py -m streamlit run app.py
"""
import json
import re
import textwrap
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).resolve().parent.parent / "data"
MISSING = "*Chưa cập nhật*"

# ===========================================================================
# CẤU HÌNH NHÓM KỸ NĂNG  (sửa tự do)
#   kw  : từ khoá bằng chứng tìm trong Skills.csv / Technologies dự án / khoá học
#   desc: mô tả kỹ năng, hiển thị trong Tooltip của biểu đồ Radar (Bài 5)
# ===========================================================================
GROUPS = {
    "Data Collection": {
        "icon": "📥",
        "desc": "Thu thập dữ liệu từ nhiều nguồn: web, API và các bộ dữ liệu có sẵn.",
        "skills": {
            "Web Scraping": {"kw": ["web scraping", "scrapy", "beautifulsoup"],
                             "desc": "Thu thập dữ liệu từ trang web bằng requests, BeautifulSoup, Scrapy."},
            "API": {"kw": ["api"], "desc": "Gọi và xử lý dữ liệu từ REST API (ví dụ OpenF1 API)."},
            "Data Acquisition": {"kw": ["csv", "google drive", "data acquisition"],
                                 "desc": "Nhập và tổng hợp dữ liệu từ CSV, Drive và nhiều nguồn khác."},
        },
    },
    "Data Cleaning": {
        "icon": "🧹",
        "desc": "Làm sạch, biến đổi và kiểm tra chất lượng dữ liệu trước khi phân tích.",
        "skills": {
            "Missing Values": {"kw": ["pandas", "power query"],
                               "desc": "Phát hiện và xử lý giá trị thiếu: loại bỏ, điền, nội suy."},
            "Data Transformation": {"kw": ["power query", "pandas", "numpy"],
                                    "desc": "Chuẩn hoá, đổi kiểu, gộp bảng và biến đổi dữ liệu."},
            "Data Validation": {"kw": ["power query"],
                                "desc": "Kiểm tra tính hợp lệ, trùng lặp và nhất quán của dữ liệu."},
        },
    },
    "Data Analysis": {
        "icon": "🔍",
        "desc": "Khám phá dữ liệu, thống kê mô tả và tìm mối quan hệ giữa các biến.",
        "skills": {
            "EDA": {"kw": ["pandas", "excel", "numpy"],
                    "desc": "Khám phá phân phối, xu hướng và điểm bất thường của dữ liệu."},
            "Statistical Analysis": {"kw": ["statistics", "numpy"],
                                     "desc": "Thống kê mô tả, kiểm định giả thuyết, phân tích phân phối."},
            "Correlation": {"kw": ["statistics", "pandas"],
                            "desc": "Đo mức độ tương quan giữa các biến số."},
        },
    },
    "Data Visualization": {
        "icon": "📊",
        "desc": "Trực quan hoá dữ liệu bằng biểu đồ và dashboard tương tác.",
        "skills": {
            "Power BI": {"kw": ["power bi"], "desc": "Xây dựng báo cáo và dashboard tương tác bằng Power BI."},
            "DAX": {"kw": ["dax"], "desc": "Viết measure và cột tính toán bằng DAX."},
            "Matplotlib": {"kw": ["matplotlib"], "desc": "Vẽ biểu đồ tĩnh trong Python."},
            "Seaborn": {"kw": ["seaborn"], "desc": "Biểu đồ thống kê trên nền Matplotlib."},
            "Plotly": {"kw": ["plotly"], "desc": "Biểu đồ tương tác trong Python."},
        },
    },
    "Database": {
        "icon": "🗄️",
        "desc": "Truy vấn, quản trị và thiết kế cơ sở dữ liệu quan hệ, kho dữ liệu.",
        "skills": {
            "SQL": {"kw": ["sql"], "desc": "Truy vấn, join và tổng hợp dữ liệu bằng SQL / T-SQL."},
            "MySQL": {"kw": ["mysql"], "desc": "Làm việc với hệ quản trị CSDL MySQL."},
            "PostgreSQL": {"kw": ["postgres"], "desc": "Làm việc với hệ quản trị CSDL PostgreSQL."},
            "Data Warehouse": {"kw": ["kho dữ liệu", "data warehouse"],
                               "desc": "Thiết kế kho dữ liệu và mô hình hoá dữ liệu phân tích."},
        },
    },
    "Machine Learning": {
        "icon": "🤖",
        "desc": "Xây dựng mô hình học máy: hồi quy, phân loại và phân cụm.",
        "skills": {
            "Regression": {"kw": ["regression", "hồi quy"], "desc": "Dự đoán giá trị liên tục."},
            "Classification": {"kw": ["classification", "phân loại"], "desc": "Dự đoán nhãn / lớp."},
            "Clustering": {"kw": ["clustering", "phân cụm"], "desc": "Gom nhóm dữ liệu không nhãn."},
        },
    },
}


def wrap(text, width=42):
    """Ngắt dòng cho tooltip Plotly (dùng <br>)."""
    return "<br>".join(textwrap.wrap(str(text), width)) if text else ""


# ===========================================================================
# ĐỌC DỮ LIỆU
# ===========================================================================
def read_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / name, sep=";", encoding="utf-8-sig", dtype=str).fillna("")


@st.cache_data
def load_data():
    skills = read_csv("Skills.csv")
    skills["months"] = skills["Experience_months"].str.replace(",", ".").astype(float)
    projects = read_csv("projects.csv")
    projects["start"] = pd.to_datetime(projects["Start_date"], format="%d/%m/%Y", errors="coerce")
    projects["end"] = pd.to_datetime(projects["End_date"], format="%d/%m/%Y", errors="coerce")
    projects["months"] = ((projects["end"] - projects["start"]).dt.days / 30).clip(lower=0)
    courses = read_csv("coursess.csv")
    return skills, projects, courses


def evidence(keywords, skills, projects, courses):
    kw = [k.lower() for k in keywords]
    hit = lambda text: any(k in text.lower() for k in kw)
    s = skills[skills["Skill_name"].apply(hit)]
    p = projects[(projects["Technologies"] + " " + projects["Project_name"]).apply(hit)]
    c = courses[(courses["cert_name"] + " " + courses["cert_category"]).apply(hit)]
    months = s["months"].max() if len(s) else 0.0
    if months == 0 and len(p):
        months = p["months"].sum()
    return float(months), len(p), len(c)


def proficiency(months, n_proj, n_course) -> int:
    """0-100: kinh nghiệm (tối đa 50, đạt 12 tháng) + dự án (30) + khoá học (20)."""
    score = min(months, 12) / 12 * 50 + min(n_proj, 3) * 10 + min(n_course, 2) * 10
    return round(min(score, 100))


@st.cache_data
def build_table() -> pd.DataFrame:
    skills, projects, courses = load_data()
    rows = []
    for g, info in GROUPS.items():
        for sk, meta in info["skills"].items():
            m, p, c = evidence(meta["kw"], skills, projects, courses)
            rows.append(dict(group=g, skill=sk, desc=meta["desc"], months=round(m, 1),
                             projects=p, courses=c, level=proficiency(m, p, c)))
    return pd.DataFrame(rows)


# ===========================================================================
# GIAO DIỆN CHUNG
# ===========================================================================
table = build_table()
profile = pd.read_json(DATA / "profile.json", typ="series")

ALL = "Tất cả nhóm"
st.session_state.setdefault("group", list(GROUPS)[0])


def pick(g):
    st.session_state["group"] = g


st.title("📈 Tổng quan năng lực xử lý dữ liệu")
st.caption(f"{profile['full_name']} · {profile['job_title']}")

# ===========================================================================
# HỒ SƠ CÁ NHÂN: THÔNG TIN, HỌC VẤN, CHỨNG CHỈ
# ===========================================================================
@st.cache_data
def load_education():
    return json.loads((DATA / "education.json").read_text(encoding="utf-8-sig"))


def semester_key(sem):
    parts = sem.split()
    if len(parts) != 2 or not parts[1].isdigit():   # "Chưa xếp học kỳ" xuống cuối
        return 9999, 9
    return int(parts[1]), {"Spring": 0, "Summer": 1, "Fall": 2}.get(parts[0], 3)


edu = load_education()
_, projects_df, courses_df = load_data()
subjects = pd.DataFrame(edu["subjects"])
subjects["semester"] = subjects["semester"].replace("", "Chưa xếp học kỳ").fillna("Chưa xếp học kỳ")
done = subjects[subjects["status"] == "Passed"]
gpa_avg = done["gpa"].mean()   # chỉ tính môn đã qua, bỏ môn chưa có điểm

with st.container(border=True):
    st.subheader("👤 Hồ sơ cá nhân")
    tab_info, tab_edu, tab_cert = st.tabs(["Giới thiệu", "Học vấn", "Chứng chỉ"])

    with tab_info:
        show_contact = st.toggle("Hiển thị thông tin liên hệ", value=True, key="show_contact")

        # Ảnh đại diện: URL, tên file trong data/images, hoặc tự tìm data/images/avatar.*
        avatar = None
        av = (profile.get("avatar_url") or "").strip()
        if av.startswith("http"):
            avatar = av
        elif av and (DATA / "images" / av).exists():
            avatar = str(DATA / "images" / av)
        else:
            # tìm avatar.* (không phân biệt hoa/thường) trong thư mục images rồi tới thư mục gốc
            for img_dir in (DATA / "images", DATA):
                if avatar or not img_dir.exists():
                    continue
                for f in sorted(img_dir.iterdir()):
                    if f.is_file() and f.stem.lower() == "avatar" and f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                        avatar = str(f)
                        break

        c_img, c_txt = st.columns([1, 3])
        with c_img:
            if avatar:
                st.image(avatar, width="stretch")
            else:
                st.markdown("<div style='font-size:110px;text-align:center'>🧑‍💻</div>", unsafe_allow_html=True)
                st.caption("Chưa có ảnh. Bỏ ảnh vào `data/images/avatar.jpg`.")
        with c_txt:
            st.markdown(f"## {profile['full_name']}")
            st.markdown(f"**{profile['job_title']}**")
            dob = pd.to_datetime(profile["date_of_birth"], errors="coerce")
            if show_contact:
                st.markdown(
                    f"🎂 **Ngày sinh:** {dob.strftime('%d/%m/%Y') if pd.notna(dob) else MISSING}  \n"
                    f"📞 **Điện thoại:** {profile['phone'] or MISSING}  \n"
                    f"✉️ **Email:** {profile['email'] or MISSING}  \n"
                    f"📍 **Địa chỉ:** {profile['address'] or MISSING}")
            else:
                st.caption("Thông tin liên hệ đang ẩn. Bật công tắc ở trên để xem.")
            links = [("GitHub", profile.get("github_url")), ("LinkedIn", profile.get("linkedin_url")),
                     ("Portfolio", profile.get("portfolio_url"))]
            links = [(n, u) for n, u in links if u]
            if links:
                for c, (n, u) in zip(st.columns(len(links) + 2), links):
                    c.link_button(n, u, width="stretch")

        st.markdown("**Giới thiệu bản thân**")
        st.write(profile["about_me"] or MISSING)
        st.markdown("**Mục tiêu nghề nghiệp**")
        st.write(profile["career_objective"] or MISSING)

    with tab_edu:
        end = edu["end_date"] or "nay"
        st.markdown(f"**{edu['school']}** · {edu['degree']} · Ngành {edu['major']}  \n"
                    f"Thời gian: {edu['start_date']} → {end}")
        sems_all = sorted(subjects["semester"].unique(), key=semester_key)
        pick_sem = st.selectbox("Lọc theo học kỳ", ["Tất cả", *sems_all], key="edu_sem")
        view_sub = subjects if pick_sem == "Tất cả" else subjects[subjects.semester == pick_sem]
        view_sub = view_sub.assign(_k=view_sub["semester"].map(semester_key)).sort_values("_k").drop(columns="_k")
        view_sub = view_sub[["subject_name", "gpa", "semester", "status"]]
        view_sub.columns = ["Môn học", "GPA", "Học kỳ", "Trạng thái"]
        view_sub["GPA"] = view_sub["GPA"].fillna(0)   # chưa có điểm hiển thị 0
        st.dataframe(view_sub, hide_index=True, width="stretch",
                     column_config={"GPA": st.column_config.ProgressColumn("GPA", min_value=0, max_value=4,
                                                                          format="%.2f")})
        st.caption("GPA tích lũy tính theo trung bình có trọng số tín chỉ (xem mục Dashboard bên dưới). "
                   "Môn đang học / chưa học chưa có điểm nên không tính.")

    with tab_cert:
        cats = sorted(courses_df["cert_category"].unique())
        chosen = st.multiselect("Lọc theo nhóm chứng chỉ", cats, key="cert_cat")
        cv = courses_df if not chosen else courses_df[courses_df["cert_category"].isin(chosen)]
        cv = cv.assign(_d=pd.to_datetime(cv["issue_date"], format="%d/%m/%Y", errors="coerce")) \
               .sort_values("_d", ascending=False)
        st.markdown(f"**{len(cv)} / {len(courses_df)} chứng chỉ**")
        out = cv[["cert_name", "issuing_organization", "cert_category", "completion_progress",
                  "issue_date", "expiry_date", "credential_url"]]
        out.columns = ["Tên khoá học", "Đơn vị cấp", "Nhóm", "Tiến độ", "Ngày cấp", "Hết hạn", "Chứng chỉ"]
        st.dataframe(out, hide_index=True, width="stretch",
                     column_config={"Chứng chỉ": st.column_config.LinkColumn("Chứng chỉ", display_text="Xem")})

# ===========================================================================
# DASHBOARD THỐNG KÊ: KPI, HỌC TẬP, KỸ NĂNG, NĂNG LỰC, CHỨNG CHỈ và DỰ ÁN
# ===========================================================================
PAL = ["#2563eb", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4", "#ec4899", "#84cc16"]

# Nhóm kỹ năng theo dõi sự phát triển. Mỗi kỹ năng có danh sách từ khoá bằng chứng
# (tìm trong Skills.csv, công nghệ/lĩnh vực dự án, tên + nhóm khoá học). Sửa tự do.
DEV_GROUPS = {
    "Programming": {"icon": "💻", "skills": {
        "Python": ["python"], "R": ["rstudio", "r programming", "ngôn ngữ r"], "SQL": ["sql"]}},
    "Data Processing": {"icon": "🧹", "skills": {
        "Pandas": ["pandas"], "NumPy": ["numpy"],
        "Data Cleaning": ["data cleaning", "preprocessing", "power query"]}},
    "Data Analysis": {"icon": "🔍", "skills": {
        "EDA": ["eda", "data analysis", "phân tích dữ liệu"], "Statistics": ["statistics", "thống kê"],
        "Data Mining": ["data mining", "khai phá"], "Excel": ["excel"]}},
    "Data Visualization": {"icon": "📊", "skills": {
        "Power BI": ["power bi"], "Matplotlib": ["matplotlib"], "Seaborn": ["seaborn"], "Plotly": ["plotly"]}},
    "Database": {"icon": "🗄️", "skills": {
        "SQL Server": ["sql server", "t-sql"], "MySQL": ["mysql"], "PostgreSQL": ["postgres"],
        "Data Warehouse": ["data warehouse", "kho dữ liệu"]}},
    "Machine Learning": {"icon": "🤖", "skills": {
        "Regression": ["regression", "hồi quy"], "Classification": ["classification", "phân loại"],
        "Clustering": ["clustering", "phân cụm"]}},
}

# Nhóm năng lực nổi bật (mục 4). Tiêu chí: kỹ năng (40%) + chứng chỉ (20%) + dự án (20%) + môn học (20%).
# Tiêu chí nào không cấu hình từ khoá sẽ bị bỏ qua và trọng số được chia lại.
COMPETENCIES = {
    "Lập trình và xử lý dữ liệu": dict(
        icon="💻", skills=["Python", "SQL", "Pandas", "NumPy", "Data Cleaning"],
        cert=["python", "sql", "numpy", "data cleaning", "kho dữ liệu", "data warehouse"],
        proj=["python", "sql", "pandas", "numpy", "power query"],
        subj=["lập trình", "xử lý dữ liệu", "sql", "numpy", "pandas", "tin học", "kho dữ liệu"]),
    "Phân tích và khai phá dữ liệu": dict(
        icon="🔍", skills=["EDA", "Statistics", "Data Mining", "Excel"],
        cert=["data analysis", "phân tích dữ liệu"], proj=["data analysis", "statistics", "phân tích"],
        subj=["phân tích dữ liệu", "xác suất", "thống kê"]),
    "Trực quan hoá dữ liệu": dict(
        icon="📊", skills=["Power BI", "Matplotlib", "Seaborn", "Plotly"],
        cert=["visualization", "trực quan", "power bi"], proj=["power bi", "visualization", "dax"],
        subj=["trực quan", "câu chuyện dữ liệu"]),
    "Xây dựng mô hình Machine Learning": dict(
        icon="🤖", skills=["Regression", "Classification", "Clustering"],
        cert=["machine learning", "học máy"], proj=["machine learning", "regression", "classification"],
        subj=["machine learning", "học máy"]),
    "Nghiên cứu và giải quyết vấn đề": dict(
        icon="🧠", skills=["EDA", "Statistics"], cert=[], proj=["*"],
        subj=["dự án", "kỹ năng học tập", "xác suất", "câu chuyện dữ liệu", "nhập môn xử lý dữ liệu"]),
    "Làm việc nhóm và quản lý dự án": dict(
        icon="🤝", skills=[], cert=[], proj=["team"],
        subj=["kỹ năng làm việc", "kỹ năng phát triển bản thân", "dự án", "khởi sự"]),
}
COMP_LABEL = {"skills": "Kỹ năng chuyên môn", "certs": "Chứng chỉ", "projects": "Dự án",
              "subjects": "Kết quả môn học"}
COMP_ADVICE = {"skills": "luyện thêm và áp dụng kỹ năng này vào dự án thực tế",
               "certs": "bổ sung khoá học / chứng chỉ liên quan",
               "projects": "tham gia thêm dự án có nội dung liên quan",
               "subjects": "nâng điểm hoặc học thêm các môn liên quan"}


def _hit(text, kws):
    t = str(text).lower()
    return any(re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", t) for k in kws)


@st.cache_data
def build_evidence():
    """Bằng chứng theo thời gian cho từng kỹ năng: (nhóm, kỹ năng) -> dòng Skills.csv, dự án, khoá học."""
    sk, pr, co = load_data()
    used_col = next((c for c in sk.columns if "used" in c.lower()), None)
    last = pd.to_datetime(sk[used_col], format="%d/%m/%Y", errors="coerce") if used_col else pd.NaT
    sk = sk.assign(last_used=last)
    co = co.assign(issue=pd.to_datetime(co["issue_date"], format="%d/%m/%Y", errors="coerce"))
    out = {}
    for g, info in DEV_GROUPS.items():
        for name, kws in info["skills"].items():
            rows = [(r.last_used - pd.Timedelta(days=r.months * 30.4), float(r.months), r.last_used)
                    for r in sk.itertuples() if _hit(r.Skill_name, kws) and pd.notna(r.last_used)]
            prj = [(r.start, r.end) for r in pr.itertuples()
                   if _hit(f"{r.Project_name} {r.Technologies} {r.Project_category}", kws)]
            crs = [r.issue for r in co.itertuples()
                   if pd.notna(r.issue) and _hit(f"{r.cert_name} {r.cert_category}", kws)]
            out[(g, name)] = dict(rows=rows, projects=prj, courses=crs)
    return out


def months_at(e, t):
    if e["rows"]:
        return max(min(max((t - s).days / 30.4, 0), m) for s, m, _ in e["rows"])
    return sum(max((min(t, b) - a).days, 0) / 30.4 for a, b in e["projects"] if t > a)


def last_at(e, t):
    ds = [l for _, _, l in e["rows"] if l <= t] + [b for _, b in e["projects"] if b <= t] \
         + [d for d in e["courses"] if d <= t]
    return max(ds) if ds else None


def level_at(e, t):
    m = months_at(e, t)
    n_p = sum(1 for _, b in e["projects"] if b <= t)
    n_c = sum(1 for d in e["courses"] if d <= t)
    return proficiency(m, n_p, n_c), m, n_p, n_c


def usage_at(e, t):
    """Mức độ thường xuyên sử dụng 0-100 = 60% độ gần đây (120 ngày) + 40% khối lượng kinh nghiệm (12 tháng)."""
    last = last_at(e, t)
    if last is None:
        return 0
    rec = max(0.0, 1 - (t - last).days / 120) * 100
    return round(0.6 * rec + 0.4 * min(months_at(e, t), 12) / 12 * 100)


def snapshot(ev, t_end, t_start):
    rows = []
    for (g, s), e in ev.items():
        lv, m, n_p, n_c = level_at(e, t_end)
        lv0 = level_at(e, t_start)[0]
        last = last_at(e, t_end)
        rows.append(dict(group=g, skill=s, level=lv, level0=lv0, delta=lv - lv0, usage=usage_at(e, t_end),
                         months=round(m, 1), projects=n_p, courses=n_c,
                         last=last.strftime("%d/%m/%Y") if last is not None else "Chưa có"))
    return pd.DataFrame(rows)


def sem_num(s):
    k = semester_key(s)
    return k[0] * 10 + k[1]


def wgpa(df):
    cr = df["credits_eff"]
    return float((df["gpa"] * cr).sum() / cr.sum()) if len(df) and cr.sum() else 0.0


def kpi_card(col, icon, label, value, desc, color):
    col.markdown(
        f"<div style='border-left:6px solid {color};background:rgba(128,128,128,.10);padding:14px 16px;"
        f"border-radius:10px;margin-bottom:10px'>"
        f"<div style='font-size:13px;opacity:.85'>{icon} {label}</div>"
        f"<div style='font-size:32px;font-weight:700;color:{color};line-height:1.25'>{value}</div>"
        f"<div style='font-size:12px;opacity:.75'>{desc}</div></div>", unsafe_allow_html=True)


def hl(names, w=45):
    return wrap(", ".join(names), w)


st.divider()
st.header("📊 Dashboard thống kê và đánh giá")

# ---------------- Dữ liệu đã chuẩn hoá ----------------
subj_all = subjects.copy()
if "credits" not in subj_all.columns:
    subj_all["credits"] = float("nan")
subj_all["credits"] = pd.to_numeric(subj_all["credits"], errors="coerce")
subj_all["year"] = subj_all["semester"].str.extract(r"(\d{4})")[0]

courses_raw = courses_df.assign(issue=pd.to_datetime(courses_df["issue_date"], format="%d/%m/%Y", errors="coerce"))
courses_raw["progress"] = pd.to_numeric(courses_raw["completion_progress"].str.replace("%", ""), errors="coerce")
projects_raw = projects_df.copy()
projects_raw["techs"] = projects_raw["Technologies"].apply(
    lambda s: [t.strip() for t in s.split(",") if t.strip()])
ev = build_evidence()

_mins = [courses_raw["issue"].min(), projects_raw["start"].min()] + [s for e in ev.values() for s, _, _ in e["rows"]]
_maxs = [courses_raw["issue"].max(), projects_raw["end"].max()] + [l for e in ev.values() for _, _, l in e["rows"]]
data_min = min(x for x in _mins if pd.notna(x))
data_max = max(x for x in _maxs if pd.notna(x))
d0 = data_min.date()
d1 = max(date.today(), data_max.date())


def reset_filters():
    for k in ("f_years", "f_sems", "f_groups", "f_fields", "f_techs"):
        st.session_state[k] = []
    st.session_state["f_range"] = (d0, d1)


# ---------------- 6. Bộ lọc (thanh bên) ----------------
with st.sidebar:
    st.subheader("Bộ lọc Dashboard")
    f_years = st.multiselect("Năm học", sorted(subj_all["year"].dropna().unique()), key="f_years")
    f_sems = st.multiselect("Học kỳ", sorted(subj_all["semester"].unique(), key=semester_key), key="f_sems")
    rng = st.date_input("Khoảng thời gian theo dõi", value=(d0, d1), min_value=date(2023, 1, 1),
                        max_value=date(2030, 12, 31), key="f_range", format="DD/MM/YYYY")
    f_groups = st.multiselect("Nhóm kỹ năng", list(DEV_GROUPS), key="f_groups")
    f_fields = st.multiselect("Lĩnh vực dự án", sorted(projects_raw["Project_category"].unique()), key="f_fields")
    f_techs = st.multiselect("Công nghệ dự án", sorted({t for ts in projects_raw["techs"] for t in ts}),
                             key="f_techs")
    credits_default = st.number_input("Tín chỉ mặc định / môn", 1, 10, 3, key="credits_default",
                                      help="Dùng khi môn chưa có trường 'credits' trong education.json.")
    st.button("Đặt lại bộ lọc", on_click=reset_filters, width="stretch")
    st.divider()

if isinstance(rng, (tuple, list)):
    r0, r1 = rng[0], (rng[1] if len(rng) > 1 else d1)
else:
    r0 = r1 = rng
t0, t1 = pd.Timestamp(r0), pd.Timestamp(r1)
chosen_groups = f_groups or list(DEV_GROUPS)

# ---------------- Áp dụng bộ lọc ----------------
sub_f = subj_all.copy()
if f_years:
    sub_f = sub_f[sub_f["year"].isin(f_years)]
if f_sems:
    sub_f = sub_f[sub_f["semester"].isin(f_sems)]
sub_f["credits_eff"] = sub_f["credits"].fillna(credits_default)
graded = sub_f[(sub_f["status"] == "Passed") & sub_f["gpa"].notna()].copy()

proj_f = projects_raw[(projects_raw["start"] <= t1) & (projects_raw["end"] >= t0)].copy()
if f_fields:
    proj_f = proj_f[proj_f["Project_category"].isin(f_fields)]
if f_techs:
    proj_f = proj_f[proj_f["techs"].apply(lambda ts: any(t in ts for t in f_techs))]
proj_f["status"] = [
    "Hoàn thành" if e <= t1 else ("Đang thực hiện" if st_ <= t1 else "Chưa bắt đầu")
    for st_, e in zip(proj_f["start"], proj_f["end"])]

cert_f = courses_raw[(courses_raw["issue"] >= t0) & (courses_raw["issue"] <= t1)].copy()
cert_f["state"] = ["Đã đạt" if x >= 100 else "Đang theo học" for x in cert_f["progress"]]

snap = snapshot(ev, t1, t0)
snap_f = snap[snap["group"].isin(chosen_groups)].copy()

active = []
if f_years: active.append("năm " + ", ".join(f_years))
if f_sems: active.append("học kỳ " + ", ".join(f_sems))
if f_groups: active.append("nhóm KN: " + ", ".join(f_groups))
if f_fields: active.append("lĩnh vực: " + ", ".join(f_fields))
if f_techs: active.append("công nghệ: " + ", ".join(f_techs))
st.caption(f"🔎 Khoảng thời gian: {t0:%d/%m/%Y} → {t1:%d/%m/%Y} · "
           + ("Bộ lọc: " + " · ".join(active) if active else "Chưa lọc thêm (xem thanh bên trái để lọc)"))

# =========================================================================
# 1. KPI CÁ NHÂN
# =========================================================================
st.subheader("1. Tổng quan KPI cá nhân")
kpi_area = st.container()

gpa_now = wgpa(graded)
credits_done = float(graded["credits_eff"].sum())
n_est = int(graded["credits"].isna().sum())
n_cert = int((cert_f["state"] == "Đã đạt").sum())
n_proj = len(proj_f)
n_proj_done = int((proj_f["status"] == "Hoàn thành").sum())
n_skill = int((snap_f["level"] > 0).sum())
n_skill_ok = int((snap_f["level"] >= 50).sum())
credits_prog = float(sub_f["credits_eff"].sum())

with st.expander("🎯 Điều chỉnh mục tiêu (dùng để tính tỷ lệ hoàn thành)"):
    g1, g2, g3, g4, g5 = st.columns(5)
    tg_gpa = g1.number_input("GPA mục tiêu", 0.0, 4.0, 3.2, 0.1, key="tg_gpa")
    tg_cred = g2.number_input("Tín chỉ mục tiêu", 1, 500, max(1, int(credits_prog)), key="tg_cred",
                              help="Mặc định = tổng tín chỉ của các môn trong chương trình (đang lọc).")
    tg_cert = g3.number_input("Số chứng chỉ", 1, 100, 12, key="tg_cert")
    tg_proj = g4.number_input("Số dự án", 1, 100, 4, key="tg_proj")
    tg_skill = g5.number_input("Số kỹ năng ≥ 50 điểm", 1, 100, 8, key="tg_skill")

goals = pd.DataFrame([
    ("GPA", gpa_now, tg_gpa), ("Tín chỉ hoàn thành", credits_done, tg_cred),
    ("Chứng chỉ đạt được", n_cert, tg_cert), ("Dự án hoàn thành", n_proj_done, tg_proj),
    ("Kỹ năng đạt ≥ 50 điểm", n_skill_ok, tg_skill)], columns=["Mục tiêu", "Hiện tại", "Mục tiêu đặt ra"])
goals["Tiến độ (%)"] = (goals["Hiện tại"] / goals["Mục tiêu đặt ra"]).clip(upper=1).mul(100).round(0)
goal_rate = float(goals["Tiến độ (%)"].mean())

with kpi_area:
    k = st.columns(3)
    kpi_card(k[0], "🧠", "Tổng số kỹ năng", n_skill, f"Kỹ năng đã có bằng chứng / {len(snap_f)} kỹ năng theo dõi", "#2563eb")
    kpi_card(k[1], "📁", "Tổng số dự án", n_proj, f"{n_proj_done} hoàn thành · {n_proj - n_proj_done} đang thực hiện", "#10b981")
    kpi_card(k[2], "🏅", "Tổng số chứng chỉ", n_cert, f"Đã đạt trong khoảng thời gian đang chọn", "#f59e0b")
    k = st.columns(3)
    kpi_card(k[0], "🎓", "GPA tích lũy", f"{gpa_now:.2f}", f"Trên thang 4.0 · {len(graded)} môn đã qua", "#8b5cf6")
    kpi_card(k[1], "📚", "Số tín chỉ", f"{credits_done:.0f}",
             "Tổng tín chỉ đã hoàn thành" + (f" ({n_est} môn ước tính {credits_default} TC)" if n_est else ""), "#06b6d4")
    kpi_card(k[2], "🎯", "Tỷ lệ hoàn thành mục tiêu", f"{goal_rate:.0f}%", "Trung bình 5 mục tiêu học tập và kỹ năng", "#ef4444")

with st.expander("Chi tiết tiến độ từng mục tiêu"):
    st.dataframe(goals, hide_index=True, width="stretch",
                 column_config={"Tiến độ (%)": st.column_config.ProgressColumn(
                     "Tiến độ (%)", min_value=0, max_value=100, format="%d%%"),
                     "Hiện tại": st.column_config.NumberColumn(format="%.2f")})

# =========================================================================
# 2. KẾT QUẢ HỌC TẬP
# =========================================================================
st.subheader("2. Thống kê và đánh giá kết quả học tập")
good_thr = st.number_input("Ngưỡng điểm 'tốt' (thang 4.0)", 0.0, 4.0, 3.2, 0.05, key="good_thr")
n_pass = int((sub_f["status"] == "Passed").sum())
n_study = int((sub_f["status"] == "Studying").sum())
n_not = int((sub_f["status"] == "Not started").sum())
n_fail = len(sub_f) - n_pass - n_study - n_not
good_rate = float((graded["gpa"] >= good_thr).mean() * 100) if len(graded) else 0.0

m = st.columns(5)
m[0].metric("GPA", f"{gpa_now:.2f} / 4.0")
m[1].metric("Tín chỉ hoàn thành", f"{credits_done:.0f}")
m[2].metric("Môn đạt / chưa đạt", f"{n_pass} / {n_fail}")
m[3].metric("Đang học · chưa học", f"{n_study} · {n_not}")
m[4].metric("Tỷ lệ môn đạt kết quả tốt", f"{good_rate:.0f}%", help=f"Môn có điểm ≥ {good_thr}")


def sem_stats(df):
    rows = []
    for sem, g in df.groupby("semester"):
        cr = g["credits_eff"]
        rows.append(dict(semester=sem, gpa=wgpa(g), n=len(g), credits=float(cr.sum()),
                         gcr=float((g["gpa"] * cr).sum()), good=float((g["gpa"] >= good_thr).mean() * 100),
                         subjects=list(g["subject_name"])))
    out = pd.DataFrame(rows)
    if len(out):
        out = out.assign(_k=out["semester"].map(sem_num)).sort_values("_k").drop(columns="_k").reset_index(drop=True)
    return out


if graded.empty:
    st.info("Không có môn nào đã có điểm trong bộ lọc hiện tại.")
else:
    ss = sem_stats(graded)
    ss["cum"] = ss["gcr"].cumsum() / ss["credits"].cumsum()
    cd = [[r.n, f"{r.credits:.0f}", f"{r.good:.0f}%", hl(r.subjects)] for r in ss.itertuples()]
    t_sem, t_trend, t_subj, t_donut, t_heat, t_cmp = st.tabs(
        ["GPA theo học kỳ", "Xu hướng GPA", "Điểm từng môn", "Đạt / chưa đạt", "Heatmap", "So sánh 2 học kỳ"])

    with t_sem:
        f = go.Figure(go.Bar(
            x=ss["semester"], y=ss["gpa"].round(2), marker_color="#2563eb", customdata=cd,
            text=ss["gpa"].round(2), textposition="outside",
            hovertemplate=("<b>%{x}</b><br>GPA: <b>%{y}</b> / 4.0<br>Số môn: %{customdata[0]} · "
                           "Tín chỉ: %{customdata[1]}<br>Tỷ lệ môn tốt: %{customdata[2]}<br>"
                           "%{customdata[3]}<extra></extra>")))
        f.update_layout(title="So sánh GPA giữa các học kỳ", yaxis=dict(range=[0, 4.3], title="GPA"),
                        hoverlabel=dict(align="left"), height=380, margin=dict(t=50, b=40))
        st.plotly_chart(f, width="stretch", key="st_bar")

    with t_trend:
        f = go.Figure()
        f.add_trace(go.Scatter(x=ss["semester"], y=ss["gpa"].round(2), mode="lines+markers", name="GPA từng học kỳ",
                               line=dict(color="#2563eb", width=3), customdata=cd,
                               hovertemplate=("<b>%{x}</b><br>GPA học kỳ: <b>%{y}</b><br>Số môn: %{customdata[0]}"
                                              "<br>%{customdata[3]}<extra></extra>")))
        f.add_trace(go.Scatter(x=ss["semester"], y=ss["cum"].round(2), mode="lines+markers", name="GPA tích lũy",
                               line=dict(color="#f59e0b", width=3, dash="dash"),
                               hovertemplate="<b>%{x}</b><br>GPA tích lũy: <b>%{y}</b><extra></extra>"))
        f.update_layout(title="Xu hướng GPA theo thời gian", yaxis=dict(range=[0, 4.3], title="GPA"),
                        legend=dict(orientation="h", y=-0.2), hoverlabel=dict(align="left"),
                        height=380, margin=dict(t=50, b=60))
        st.plotly_chart(f, width="stretch", key="st_line")

    with t_subj:
        f = go.Figure()
        for i, sem in enumerate(ss["semester"]):
            g = graded[graded["semester"] == sem].sort_values("gpa")
            f.add_trace(go.Bar(
                y=g["subject_name"], x=g["gpa"], orientation="h", name=sem, marker_color=PAL[i % len(PAL)],
                customdata=g[["semester", "credits_eff"]].values,
                hovertemplate=("Môn: <b>%{y}</b><br>Học kỳ: %{customdata[0]}<br>Điểm: <b>%{x}</b> / 4.0<br>"
                               "Tín chỉ: %{customdata[1]:.0f}<extra></extra>")))
        f.update_layout(title="Điểm trung bình từng môn học", xaxis=dict(range=[0, 4.2], title="GPA"),
                        yaxis=dict(categoryorder="total ascending"), legend=dict(orientation="h", y=-0.08),
                        hoverlabel=dict(align="left"), height=max(380, 26 * len(graded) + 120), margin=dict(t=50))
        st.plotly_chart(f, width="stretch", key="st_subj")

    with t_donut:
        lab = {"Passed": "Đạt", "Studying": "Đang học", "Not started": "Chưa học"}
        stt = sub_f.assign(label=sub_f["status"].map(lab).fillna("Chưa đạt"))
        grp = stt.groupby("label")["subject_name"].apply(list)
        order = [x for x in ["Đạt", "Chưa đạt", "Đang học", "Chưa học"] if x in grp.index]
        f = go.Figure(go.Pie(
            labels=order, values=[len(grp[x]) for x in order], hole=0.55,
            marker=dict(colors=[{"Đạt": "#10b981", "Chưa đạt": "#ef4444", "Đang học": "#f59e0b",
                                 "Chưa học": "#9ca3af"}[x] for x in order]),
            customdata=[hl(grp[x]) for x in order], sort=False,
            hovertemplate="<b>%{label}</b><br>%{value} môn (%{percent})<br>%{customdata}<extra></extra>"))
        f.update_layout(title="Tỷ lệ môn đạt và chưa đạt", hoverlabel=dict(align="left"), height=400,
                        annotations=[dict(text=f"{n_pass}/{len(sub_f)}<br>môn đạt", showarrow=False, font_size=18)])
        st.plotly_chart(f, width="stretch", key="st_donut")

    with t_heat:
        hm = graded.pivot_table(index="subject_name", columns="semester", values="gpa", aggfunc="mean")
        hm = hm[sorted(hm.columns, key=semester_key)]
        rows_order = list(dict.fromkeys(
            graded.assign(_k=graded["semester"].map(sem_num)).sort_values(["_k", "subject_name"])["subject_name"]))
        hm = hm.loc[rows_order]
        f = go.Figure(go.Heatmap(
            z=hm.values, x=list(hm.columns), y=list(hm.index), zmin=2, zmax=4, colorscale="RdYlGn",
            xgap=2, ygap=2, colorbar=dict(title="GPA"),
            hovertemplate="Học kỳ: <b>%{x}</b><br>Môn: <b>%{y}</b><br>Điểm: <b>%{z}</b><extra></extra>"))
        f.update_layout(title="Điểm số theo môn học và học kỳ", yaxis=dict(autorange="reversed"),
                        hoverlabel=dict(align="left"), height=max(420, 24 * len(hm) + 120), margin=dict(t=50))
        st.plotly_chart(f, width="stretch", key="st_heat")

    with t_cmp:
        all_graded = subj_all[(subj_all["status"] == "Passed") & subj_all["gpa"].notna()].copy()
        all_graded["credits_eff"] = all_graded["credits"].fillna(credits_default)
        sem_list = sorted(all_graded["semester"].unique(), key=semester_key)
        if len(sem_list) < 2:
            st.info("Cần ít nhất 2 học kỳ có điểm để so sánh.")
        else:
            ca, cb = st.columns(2)
            sa = ca.selectbox("Học kỳ A", sem_list, index=len(sem_list) - 2, key="cmp_a")
            sb = cb.selectbox("Học kỳ B", sem_list, index=len(sem_list) - 1, key="cmp_b")
            ga, gb = all_graded[all_graded["semester"] == sa], all_graded[all_graded["semester"] == sb]
            x = st.columns(4)
            x[0].metric(f"GPA {sb}", f"{wgpa(gb):.2f}", f"{wgpa(gb) - wgpa(ga):+.2f} so với {sa}")
            x[1].metric("Số môn", len(gb), f"{len(gb) - len(ga):+d}")
            x[2].metric("Tín chỉ", f"{gb['credits_eff'].sum():.0f}", f"{gb['credits_eff'].sum() - ga['credits_eff'].sum():+.0f}")
            gr = lambda d: float((d["gpa"] >= good_thr).mean() * 100) if len(d) else 0.0
            x[3].metric("Tỷ lệ môn tốt", f"{gr(gb):.0f}%", f"{gr(gb) - gr(ga):+.0f}%")
            f = go.Figure()
            for sem, g, col in ((sa, ga, "#2563eb"), (sb, gb, "#f59e0b")):
                g = g.sort_values("gpa")
                f.add_trace(go.Bar(y=g["subject_name"], x=g["gpa"], orientation="h", name=sem, marker_color=col,
                                   hovertemplate=f"Học kỳ: <b>{sem}</b><br>Môn: <b>%{{y}}</b><br>Điểm: <b>%{{x}}</b> / 4.0<extra></extra>"))
            f.update_layout(title=f"So sánh điểm từng môn: {sa} và {sb}", xaxis=dict(range=[0, 4.2], title="GPA"),
                            legend=dict(orientation="h", y=-0.1), hoverlabel=dict(align="left"),
                            height=max(380, 28 * (len(ga) + len(gb)) + 120), margin=dict(t=50))
            st.plotly_chart(f, width="stretch", key="st_cmp")

# =========================================================================
# 3. PHÁT TRIỂN KỸ NĂNG
# =========================================================================
st.subheader("3. Phân tích mức độ phát triển kỹ năng")
st.caption("Lịch sử phát triển được ước tính từ Skills.csv (số tháng kinh nghiệm, ngày dùng gần nhất), "
           "ngày kết thúc dự án và ngày cấp chứng chỉ. Mức độ sử dụng = 60% độ gần đây (120 ngày) + 40% khối lượng kinh nghiệm.")

used = snap_f[snap_f["level"] > 0]
best = used.sort_values("delta", ascending=False).head(3)
weak = used.sort_values("level").head(3)
hb, hw = st.columns(2)
with hb:
    st.markdown("**🚀 Kỹ năng tiến bộ nhiều nhất**")
    best = best[best["delta"] > 0]
    if best.empty:
        st.info("Chưa có kỹ năng tăng điểm trong khoảng thời gian này.")
    for r in best.itertuples():
        st.success(f"**{r.skill}** ({r.group}): {r.level0} → {r.level} điểm ({r.delta:+d})")
with hw:
    st.markdown("**🛠️ Kỹ năng cần cải thiện**")
    if weak.empty:
        st.info("Chưa có kỹ năng nào có dữ liệu.")
    for r in weak.itertuples():
        st.warning(f"**{r.skill}** ({r.group}): {r.level}/100 · sử dụng {r.usage}/100 · dùng gần nhất {r.last}")
gaps = snap_f[snap_f["level"] == 0]["skill"].tolist()
if gaps:
    st.caption("Chưa có bằng chứng: " + ", ".join(gaps))

tab_cnt, tab_use, tab_rad, tab_time, tab_grow = st.tabs(
    ["Số lượng theo nhóm", "Mức độ sử dụng", "Radar nhóm", "Phát triển theo thời gian", "So sánh các nhóm"])

grp_df = snap_f.groupby("group").agg(
    total=("skill", "count"), learned=("level", lambda s: int((s > 0).sum())),
    level=("level", "mean"), usage=("usage", "mean"), delta=("delta", "mean")).reset_index()
names_by_group = snap_f.groupby("group")["skill"].apply(list)
learned_by_group = snap_f[snap_f["level"] > 0].groupby("group")["skill"].apply(list)

with tab_cnt:
    f = go.Figure()
    f.add_trace(go.Bar(x=grp_df["group"], y=grp_df["total"], name="Kỹ năng theo dõi", marker_color="#9ca3af",
                       customdata=[hl(names_by_group[g]) for g in grp_df["group"]],
                       hovertemplate="<b>%{x}</b><br>Theo dõi: %{y} kỹ năng<br>%{customdata}<extra></extra>"))
    f.add_trace(go.Bar(x=grp_df["group"], y=grp_df["learned"], name="Đã có bằng chứng", marker_color="#2563eb",
                       customdata=[hl(learned_by_group.get(g, ["(chưa có)"])) for g in grp_df["group"]],
                       hovertemplate="<b>%{x}</b><br>Đã học: %{y} kỹ năng<br>%{customdata}<extra></extra>"))
    f.update_layout(title="Số lượng kỹ năng theo từng nhóm", barmode="group", yaxis=dict(dtick=1),
                    legend=dict(orientation="h", y=-0.2), hoverlabel=dict(align="left"), height=380,
                    margin=dict(t=50, b=60))
    st.plotly_chart(f, width="stretch", key="sk_cnt")

with tab_use:
    d = snap_f[snap_f["usage"] > 0].sort_values("usage")   # bỏ kỹ năng chưa có dữ liệu
    n_an = len(snap_f) - len(d)
    if d.empty:
        st.info("Chưa có kỹ năng nào có dữ liệu sử dụng trong khoảng đã chọn.")
    f = go.Figure(go.Bar(
        y=d["skill"], x=d["usage"], orientation="h",
        marker_color=[PAL[list(DEV_GROUPS).index(g) % len(PAL)] for g in d["group"]],
        customdata=d[["group", "level", "months", "projects", "courses", "last"]].values,
        hovertemplate=("<b>%{y}</b> (%{customdata[0]})<br>Mức độ sử dụng: <b>%{x}</b> / 100<br>"
                       "Mức thành thạo: %{customdata[1]}/100<br>Kinh nghiệm: %{customdata[2]} tháng<br>"
                       "%{customdata[3]} dự án · %{customdata[4]} khoá học<br>"
                       "Dùng gần nhất: %{customdata[5]}<extra></extra>")))
    f.update_layout(title="Mức độ thường xuyên sử dụng của từng kỹ năng (0-100)", xaxis=dict(range=[0, 100]),
                    hoverlabel=dict(align="left"), height=max(360, 26 * len(d) + 100), margin=dict(t=50))
    if not d.empty:
        st.plotly_chart(f, width="stretch", key="sk_use")
    if n_an:
        st.caption(f"Đã ẩn {n_an} kỹ năng chưa có dữ liệu sử dụng.")

with tab_rad:
    allg = snapshot(ev, t1, t0)
    rg = allg.groupby("group").agg(usage=("usage", "mean"), level=("level", "mean")).reindex(list(DEV_GROUPS))
    tops = allg.sort_values("usage", ascending=False).groupby("group")["skill"].apply(lambda s: hl(list(s.head(3))))
    th = list(rg.index) + [rg.index[0]]
    f = go.Figure()
    for col_name, nm, colr in (("usage", "Mức độ sử dụng", "#2563eb"), ("level", "Mức thành thạo", "#f59e0b")):
        vals = list(rg[col_name].round(0)) + [round(rg[col_name].iloc[0])]
        f.add_trace(go.Scatterpolar(
            r=vals, theta=th, name=nm, fill="toself", line=dict(color=colr, width=2), opacity=0.55,
            customdata=[tops.get(g, "") for g in th],
            hovertemplate="<b>%{theta}</b><br>" + nm + ": <b>%{r}</b> / 100<br>Kỹ năng nổi bật: %{customdata}<extra></extra>"))
    f.update_layout(title="So sánh mức độ thường xuyên sử dụng giữa các nhóm kỹ năng",
                    polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                    legend=dict(orientation="h", y=-0.1), hoverlabel=dict(align="left"), height=520)
    st.plotly_chart(f, width="stretch", key="sk_rad")
    st.caption("Radar luôn hiển thị đủ 6 nhóm để so sánh; bấm chú thích để bật/tắt từng bộ dữ liệu.")

with tab_time:
    if t0 >= t1:
        st.warning("Hãy chọn khoảng thời gian có ngày bắt đầu trước ngày kết thúc.")
    else:
        periods = pd.period_range(t0, t1, freq="M")
        pts = [min(p.end_time.normalize(), t1) for p in periods]
        rows = []
        for (g, s), e in ev.items():
            if g in chosen_groups:
                for pt in pts:
                    rows.append(dict(group=g, skill=s, date=pt, level=level_at(e, pt)[0], usage=usage_at(e, pt)))
        tl = pd.DataFrame(rows)
        mode_tl = st.radio("Hiển thị theo", ["Từng kỹ năng", "Từng nhóm"], horizontal=True, key="tl_mode")
        f = go.Figure()
        if mode_tl == "Từng kỹ năng":
            for i, (s, g) in enumerate(tl.groupby("skill")):
                if g["level"].max() == 0:
                    continue
                f.add_trace(go.Scatter(
                    x=g["date"], y=g["level"], mode="lines+markers", name=s, line=dict(color=PAL[i % len(PAL)]),
                    customdata=g[["group", "usage"]].values,
                    hovertemplate=("<b>" + s + "</b> (%{customdata[0]})<br>Tháng: %{x|%m/%Y}<br>"
                                   "Mức thành thạo: <b>%{y}</b> / 100<br>Mức sử dụng: %{customdata[1]}<extra></extra>")))
        else:
            gm = tl.groupby(["group", "date"])["level"].mean().reset_index()
            for i, (g, d) in enumerate(gm.groupby("group")):
                f.add_trace(go.Scatter(
                    x=d["date"], y=d["level"].round(1), mode="lines+markers", name=g,
                    line=dict(color=PAL[list(DEV_GROUPS).index(g) % len(PAL)]),
                    hovertemplate="<b>" + g + "</b><br>Tháng: %{x|%m/%Y}<br>Trung bình: <b>%{y}</b> / 100<extra></extra>"))
        f.update_layout(title="Sự phát triển mức độ thành thạo theo tháng", yaxis=dict(range=[0, 100], title="Điểm"),
                        legend=dict(orientation="h", y=-0.2), hoverlabel=dict(align="left"), height=430,
                        margin=dict(t=50, b=70))
        st.plotly_chart(f, width="stretch", key="sk_time")
        st.caption("Chỉ hiển thị kỹ năng đã có bằng chứng.")

with tab_grow:
    gs = grp_df.sort_values("delta", ascending=False)
    f = go.Figure(go.Bar(
        x=gs["group"], y=gs["delta"].round(1), marker_color=["#10b981" if v >= 0 else "#ef4444" for v in gs["delta"]],
        customdata=gs[["level", "usage", "learned", "total"]].values,
        hovertemplate=("<b>%{x}</b><br>Thay đổi TB: <b>%{y:+}</b> điểm<br>Mức thành thạo TB hiện tại: %{customdata[0]:.0f}"
                       "<br>Mức sử dụng TB: %{customdata[1]:.0f}<br>%{customdata[2]}/%{customdata[3]} kỹ năng đã học<extra></extra>")))
    f.update_layout(title=f"Mức tăng điểm trung bình theo nhóm ({t0:%d/%m/%Y} → {t1:%d/%m/%Y})",
                    yaxis_title="Điểm thay đổi", hoverlabel=dict(align="left"), height=380, margin=dict(t=50))
    st.plotly_chart(f, width="stretch", key="sk_grow")
    show = snap_f[["group", "skill", "level0", "level", "delta", "usage"]].sort_values("delta", ascending=False)
    show.columns = ["Nhóm", "Kỹ năng", "Điểm đầu kỳ", "Điểm hiện tại", "Thay đổi", "Mức sử dụng"]
    st.dataframe(show, hide_index=True, width="stretch")

# =========================================================================
# 4. NĂNG LỰC NỔI BẬT
# =========================================================================
st.subheader("4. Các nhóm năng lực nổi bật (Bonus)")

comp_rows = []
level_by_skill = dict(zip(snapshot(ev, t1, t0)["skill"], snapshot(ev, t1, t0)["level"]))
for name, c in COMPETENCIES.items():
    parts = {}
    if c["skills"]:
        parts["skills"] = float(sum(level_by_skill.get(s, 0) for s in c["skills"]) / len(c["skills"]))
    if c["cert"]:
        n = sum(1 for r in cert_f.itertuples() if _hit(f"{r.cert_name} {r.cert_category}", c["cert"]))
        parts["certs"] = min(n, 2) / 2 * 100
    if c["proj"]:
        def _pm(r):
            if c["proj"] == ["*"]:
                return True
            if c["proj"] == ["team"]:
                return int(r.Team_size or 1) >= 2
            return _hit(f"{r.Project_name} {r.Technologies} {r.Project_category}", c["proj"])
        n = sum(1 for r in proj_f.itertuples() if _pm(r))
        parts["projects"] = min(n, 3) / 3 * 100
    if c["subj"]:
        g = graded[graded["subject_name"].str.lower().apply(lambda s: any(k in s for k in c["subj"]))]
        parts["subjects"] = float(g["gpa"].mean() / 4 * 100) if len(g) else 0.0
    w = {"skills": 40, "certs": 20, "projects": 20, "subjects": 20}
    tw = sum(w[k] for k in parts)
    score = sum(parts[k] * w[k] for k in parts) / tw if tw else 0.0
    comp_rows.append(dict(name=name, icon=c["icon"], score=round(score, 1), parts=parts))

comp = pd.DataFrame(comp_rows).sort_values("score", ascending=False).reset_index(drop=True)
medals = ["🥇", "🥈", "🥉"]
top3 = st.columns(3)
for i in range(min(3, len(comp))):
    r = comp.iloc[i]
    kpi_card(top3[i], medals[i], f"Hạng {i + 1}", f"{r['score']:.0f}/100", f"{r['icon']} {r['name']}", PAL[i])

f = go.Figure(go.Bar(
    y=[f"{r.icon} {r.name}" for r in comp.itertuples()], x=comp["score"], orientation="h",
    marker_color=[PAL[i] if i < 3 else "#9ca3af" for i in range(len(comp))],
    text=comp["score"].round(0), textposition="outside",
    customdata=[[round(r.parts[k]) if k in r.parts else "—" for k in COMP_LABEL] for r in comp.itertuples()],
    hovertemplate=("<b>%{y}</b><br>Điểm tổng hợp: <b>%{x}</b> / 100<br>Kỹ năng: %{customdata[0]}<br>"
                   "Chứng chỉ: %{customdata[1]}<br>Dự án: %{customdata[2]}<br>Môn học: %{customdata[3]}<extra></extra>")))
f.update_layout(title="Xếp hạng các nhóm năng lực", xaxis=dict(range=[0, 115]), yaxis=dict(autorange="reversed"),
                hoverlabel=dict(align="left"), height=400, margin=dict(t=50, l=10))
st.plotly_chart(f, width="stretch", key="comp_bar")

cc1, cc2 = st.columns(2)
with cc1:
    st.markdown("**✅ Ưu điểm**")
    for i in range(min(3, len(comp))):
        r = comp.iloc[i]
        if not r["parts"]:
            continue
        k = max(r["parts"], key=r["parts"].get)
        st.success(f"{medals[i]} **{r['name']}** ({r['score']:.0f}/100): mạnh nhất ở "
                   f"{COMP_LABEL[k].lower()} ({r['parts'][k]:.0f}/100).")
with cc2:
    st.markdown("**⚠️ Cần cải thiện**")
    for _, r in comp.tail(min(3, len(comp))).iloc[::-1].iterrows():
        if not r["parts"]:
            continue
        k = min(r["parts"], key=r["parts"].get)
        st.warning(f"**{r['name']}** ({r['score']:.0f}/100): yếu nhất ở {COMP_LABEL[k].lower()} "
                   f"({r['parts'][k]:.0f}/100), nên {COMP_ADVICE[k]}.")

with st.expander("Tiêu chí đánh giá và cách tính điểm"):
    st.markdown(
        "Điểm tổng hợp (0-100) = trung bình có trọng số của các tiêu chí:\n"
        "- **Kỹ năng chuyên môn (40%)**: trung bình mức thành thạo của các kỹ năng thuộc nhóm.\n"
        "- **Chứng chỉ (20%)**: số chứng chỉ liên quan (2 chứng chỉ = 100 điểm).\n"
        "- **Dự án (20%)**: số dự án liên quan (3 dự án = 100 điểm).\n"
        "- **Kết quả môn học (20%)**: GPA các môn liên quan / 4 × 100.\n\n"
        "Nhóm nào không có tiêu chí nào đó (ví dụ làm việc nhóm không có chứng chỉ) thì bỏ tiêu chí đó và chia lại trọng số. "
        "Hai nhóm mềm (nghiên cứu, làm việc nhóm) có ít tiêu chí hơn nên nên đọc điểm một cách thận trọng. "
        "Từ khoá liên quan nằm trong biến `COMPETENCIES` đầu khu vực này của `app.py`.")
    crit = pd.DataFrame([{"Nhóm năng lực": r.name, **{COMP_LABEL[k]: (round(r.parts[k]) if k in r.parts else None)
                                                      for k in COMP_LABEL}, "Tổng hợp": r.score}
                         for r in comp.itertuples()])
    st.dataframe(crit, hide_index=True, width="stretch")

# =========================================================================
# 5. CHỨNG CHỈ và DỰ ÁN
# =========================================================================
st.subheader("5. Thống kê chứng chỉ và dự án cá nhân")
st.markdown("##### 🏅 Chứng chỉ")
n_learning = int((cert_f["state"] == "Đang theo học").sum())
q = st.columns(4)
q[0].metric("Tổng số chứng chỉ đã đạt", n_cert)
q[1].metric("Đang theo học", n_learning)
q[2].metric("Số lĩnh vực", cert_f["cert_category"].nunique())
q[3].metric("Số đơn vị cấp", cert_f["issuing_organization"].nunique())

if cert_f.empty:
    st.info("Không có chứng chỉ trong khoảng thời gian đã chọn.")
else:
    ct1, ct2, ct3, ct4 = st.tabs(["Theo lĩnh vực", "Theo năm", "Theo đơn vị cấp", "Đã đạt / đang học"])
    with ct1:
        by = cert_f.groupby("cert_category")["cert_name"].apply(list)
        f = go.Figure(go.Pie(labels=list(by.index), values=[len(v) for v in by], hole=0.5,
                             customdata=[hl(v) for v in by],
                             hovertemplate="<b>%{label}</b><br>%{value} chứng chỉ (%{percent})<br>%{customdata}<extra></extra>"))
        f.update_layout(title="Cơ cấu chứng chỉ theo lĩnh vực", hoverlabel=dict(align="left"), height=440)
        st.plotly_chart(f, width="stretch", key="ce_pie")
    with ct2:
        yy = cert_f.assign(year=cert_f["issue"].dt.year.astype(str)).groupby("year")["cert_name"].apply(list)
        f = go.Figure(go.Bar(x=list(yy.index), y=[len(v) for v in yy], marker_color="#f59e0b",
                             customdata=[hl(v) for v in yy],
                             hovertemplate="<b>Năm %{x}</b><br>%{y} chứng chỉ<br>%{customdata}<extra></extra>"))
        f.update_layout(title="Chứng chỉ theo năm đạt được", yaxis=dict(dtick=1), hoverlabel=dict(align="left"),
                        height=380, margin=dict(t=50))
        st.plotly_chart(f, width="stretch", key="ce_year")
    with ct3:
        oo = cert_f.groupby("issuing_organization")["cert_name"].apply(list).sort_values(key=lambda s: s.map(len))
        f = go.Figure(go.Bar(y=list(oo.index), x=[len(v) for v in oo], orientation="h", marker_color="#2563eb",
                             customdata=[hl(v) for v in oo],
                             hovertemplate="<b>%{y}</b><br>%{x} chứng chỉ<br>%{customdata}<extra></extra>"))
        f.update_layout(title="Chứng chỉ theo đơn vị cấp", xaxis=dict(dtick=1), hoverlabel=dict(align="left"),
                        height=max(340, 40 * len(oo) + 100), margin=dict(t=50))
        st.plotly_chart(f, width="stretch", key="ce_org")
    with ct4:
        tbl = cert_f.sort_values("issue", ascending=False)[["cert_name", "issuing_organization", "completion_progress",
                                                            "state", "issue_date"]]
        tbl.columns = ["Tên khoá học", "Đơn vị cấp", "Tiến độ", "Trạng thái", "Ngày cấp"]
        st.dataframe(tbl, hide_index=True, width="stretch")

st.markdown("##### 📁 Dự án")
if proj_f.empty:
    st.info("Không có dự án nào khớp bộ lọc hiện tại.")
else:
    pm = proj_f.copy()
    pm["Tên"] = pm["Project_name"].str.replace(r"\s+", " ", regex=True)
    pm["Công nghệ"] = pm["techs"].apply(lambda ts: ", ".join(ts))
    pm["Số tháng"] = pm["months"].round(1)
    z = st.columns(4)
    z[0].metric("Tổng số dự án", len(pm))
    z[1].metric("Hoàn thành", int((pm["status"] == "Hoàn thành").sum()))
    z[2].metric("Số lĩnh vực", pm["Project_category"].nunique())
    z[3].metric("Số công nghệ", len({t for ts in pm["techs"] for t in ts}))
    pt1, pt2, pt3, pt4, pt5 = st.tabs(["Timeline", "Công nghệ", "Lĩnh vực (Treemap)", "Trạng thái", "Thời gian thực hiện"])
    with pt1:
        tdf = pm.assign(Start=pm["start"], Finish=pm["end"] + pd.Timedelta(days=1), Dự_án=pm["Project_id"])
        f = px.timeline(tdf, x_start="Start", x_end="Finish", y="Dự_án", color="status",
                        custom_data=["Tên", "Công nghệ", "Số tháng", "Team_size"],
                        color_discrete_map={"Hoàn thành": "#10b981", "Đang thực hiện": "#f59e0b",
                                            "Chưa bắt đầu": "#9ca3af"})
        f.update_traces(hovertemplate=("<b>%{customdata[0]}</b><br>Công nghệ: %{customdata[1]}<br>"
                                       "Thời gian: %{base|%d/%m/%Y} → %{x|%d/%m/%Y} (≈%{customdata[2]} tháng)<br>"
                                       "Nhóm: %{customdata[3]} người<extra></extra>"))
        f.update_yaxes(autorange="reversed", title="Mã dự án")
        f.update_layout(title="Quá trình tham gia và hoàn thành dự án", legend_title="Trạng thái",
                        hoverlabel=dict(align="left"), height=max(300, 90 * len(tdf) + 140), margin=dict(t=50))
        st.plotly_chart(f, width="stretch", key="pj_tl")
    with pt2:
        ex = pm.explode("techs").rename(columns={"techs": "Tech"})
        cnt = ex.groupby("Tech")["Project_id"].apply(list).sort_values(key=lambda s: s.map(len))
        f = go.Figure(go.Bar(y=list(cnt.index), x=[len(v) for v in cnt], orientation="h", marker_color="#2563eb",
                             customdata=[", ".join(v) for v in cnt],
                             hovertemplate="<b>%{y}</b><br>Dùng trong %{x} dự án<br>%{customdata}<extra></extra>"))
        f.update_layout(title="Số lượng dự án theo công nghệ", xaxis=dict(dtick=1), hoverlabel=dict(align="left"),
                        height=max(340, 30 * len(cnt) + 100), margin=dict(t=50))
        st.plotly_chart(f, width="stretch", key="pj_tech")
    with pt3:
        f = px.treemap(pm, path=[px.Constant("Dự án"), "Project_category", "Project_id"], values="Số tháng",
                       custom_data=["Tên", "Công nghệ"])
        f.update_traces(hovertemplate=("<b>%{label}</b><br>Thời gian: %{value} tháng<br>"
                                       "%{customdata[0]}<br>Công nghệ: %{customdata[1]}<extra></extra>"))
        f.update_layout(title="Phân bố dự án theo lĩnh vực (kích thước = thời gian thực hiện)",
                        hoverlabel=dict(align="left"), height=420, margin=dict(t=50))
        st.plotly_chart(f, width="stretch", key="pj_tree")
    with pt4:
        stt = pm.groupby("status")["Project_id"].apply(list)
        f = go.Figure(go.Pie(labels=list(stt.index), values=[len(v) for v in stt], hole=0.55,
                             customdata=[", ".join(v) for v in stt],
                             hovertemplate="<b>%{label}</b><br>%{value} dự án (%{percent})<br>%{customdata}<extra></extra>"))
        f.update_layout(title="Dự án theo trạng thái hoàn thành", height=400)
        st.plotly_chart(f, width="stretch", key="pj_status")
    with pt5:
        d = pm.sort_values("months")
        f = go.Figure(go.Bar(x=d["Project_id"], y=d["Số tháng"], marker_color="#10b981",
                             customdata=d[["Tên", "Công nghệ", "Team_size"]].values,
                             hovertemplate=("<b>%{customdata[0]}</b><br>Thời gian: <b>%{y}</b> tháng<br>"
                                            "Công nghệ: %{customdata[1]}<br>Nhóm: %{customdata[2]} người<extra></extra>")))
        f.update_layout(title="Dự án theo thời gian thực hiện", yaxis_title="Số tháng",
                        hoverlabel=dict(align="left"), height=380, margin=dict(t=50))
        st.plotly_chart(f, width="stretch", key="pj_dur")

st.divider()
st.header("🧩 Chi tiết năng lực và dự án")

# ===========================================================================
# BÀI 1: CARD NHÓM KỸ NĂNG
# ===========================================================================
@st.dialog("Chi tiết nhóm kỹ năng", width="large")
def group_dialog(g):
    st.subheader(f"{GROUPS[g]['icon']} {g}")
    st.write(GROUPS[g]["desc"])
    detail = table[table.group == g][["skill", "desc", "months", "projects", "courses", "level"]]
    detail.columns = ["Kỹ năng", "Mô tả", "Kinh nghiệm (tháng)", "Số dự án", "Số khoá học", "Mức thành thạo"]
    st.dataframe(detail, hide_index=True, width="stretch",
                 column_config={"Mức thành thạo": st.column_config.ProgressColumn(
                     "Mức thành thạo", min_value=0, max_value=100, format="%d")})
    st.caption("Mức 0 = chưa có bằng chứng trong Skills / dự án / khoá học.")


st.subheader("Nhóm kỹ năng chuyên môn")
cols = st.columns(3)
for i, (g, info) in enumerate(GROUPS.items()):
    sub = table[table.group == g]
    with cols[i % 3]:
        with st.container(border=True):
            selected_card = st.session_state["group"] == g
            st.markdown(f"### {info['icon']} {g}" + ("  ✅" if selected_card else ""))
            st.write(info["desc"])
            st.markdown(f"**{len(sub)} kỹ năng** · điểm TB **{sub['level'].mean():.0f}/100**")
            st.caption(" · ".join(sub["skill"]))
            if st.button("Xem chi tiết", key=f"btn_{g}", width="stretch",
                         type="primary" if selected_card else "secondary"):
                pick(g)
                group_dialog(g)

# ===========================================================================
# BÀI 2 + BÀI 5a: RADAR VÀ TOOLTIP
# ===========================================================================
st.subheader("Biểu đồ Radar năng lực chuyên môn")

with st.sidebar:
    st.subheader("Tuỳ chọn Radar")
    st.selectbox("Nhóm kỹ năng", [ALL, *GROUPS], key="group")
    st.markdown("**Bộ dữ liệu hiển thị**")
    show_cur = st.checkbox("Mức hiện tại", True)
    show_tgt = st.checkbox("Mục tiêu", True)
    show_avg = st.checkbox("Trung bình nhóm", False)
    zoom_axis = st.checkbox("Thu phóng trục theo mức hiện tại", True)
    target = st.slider("Điểm mục tiêu", 0, 100, 80, 5)

view = st.session_state["group"]
data = table if view == ALL else table[table.group == view]
labels = data["skill"].tolist()
if len(labels) < 3:
    st.warning("Radar cần ít nhất 3 kỹ năng.")

closed = lambda v: list(v) + list(v)[:1]
# customdata cho tooltip: nhóm, mô tả (đã ngắt dòng), tháng kinh nghiệm, số dự án, số khoá học
custom = [[r.group, wrap(r.desc), r.months, r.projects, r.courses] for r in data.itertuples()]

HOVER_RADAR = ("<b>%{theta}</b>  (%{customdata[0]})<br>"
               "Điểm: <b>%{r:.0f}</b> / 100<br>"
               "%{customdata[1]}<br>"
               "<i>Kinh nghiệm %{customdata[2]} tháng · %{customdata[3]} dự án · "
               "%{customdata[4]} khoá học</i><extra>%{fullData.name}</extra>")

series = []
if show_cur:
    series.append(("Mức hiện tại", data["level"], "#2563eb"))
if show_tgt:
    series.append(("Mục tiêu", [target] * len(data), "#f59e0b"))
if show_avg:
    series.append(("Trung bình nhóm", [data["level"].mean()] * len(data), "#10b981"))

# Thu phóng trục bán kính để đa giác "Mức hiện tại" không bị nhỏ xíu giữa khoảng trống
top = 100
mt_ngoai = False
if zoom_axis:
    peaks = [max(v) for n, v, c in series if n != "Mục tiêu"]
    if peaks:
        top = int(min(100, max(10, -(-max(peaks) * 1.25 // 5) * 5)))
        if show_tgt and target > top:
            mt_ngoai = True
            series = [x for x in series if x[0] != "Mục tiêu"]

fig = go.Figure()
for name, vals, color in series:
    fig.add_trace(go.Scatterpolar(
        r=closed(vals), theta=closed(labels), name=name, fill="toself",
        customdata=closed(custom), hovertemplate=HOVER_RADAR, line=dict(color=color, width=2)))
fig.update_traces(opacity=0.55, marker=dict(size=7))
fig.update_layout(
    title=f"Mức độ thành thạo - {view}",
    polar=dict(radialaxis=dict(visible=True, range=[0, top], tickvals=[round(top * i / 4, 1) for i in range(5)]),
               angularaxis=dict(direction="clockwise")),
    legend=dict(orientation="h", y=-0.1, x=0.5, xanchor="center"),
    hoverlabel=dict(align="left", font_size=13), height=560, margin=dict(t=70, b=60))
st.plotly_chart(fig, width="stretch")
st.caption("Rê chuột vào từng điểm để xem mô tả kỹ năng. Bấm vào tên bộ dữ liệu ở chú thích để bật/tắt nhanh.")
if zoom_axis and top < 100:
    st.caption(f"Trục đang thu phóng về 0–{top} cho vừa với mức hiện tại"
               + (f"; mục tiêu ({target}) nằm ngoài trục nên tạm ẩn." if mt_ngoai else ".")
               + " Bỏ chọn *Thu phóng trục theo mức hiện tại* ở thanh bên để xem thang 0–100.")

with st.expander("Cách tính mức thành thạo (0-100)"):
    st.markdown(
        "- **Kinh nghiệm** (tối đa 50): `tháng / 12 × 50`, lấy từ `Skills.csv` "
        "(nếu chưa có thì lấy thời gian dự án).\n"
        "- **Dự án** (tối đa 30): 10 điểm / dự án dùng kỹ năng đó.\n"
        "- **Khoá học** (tối đa 20): 10 điểm / khoá học liên quan.")

# ===========================================================================
# BÀI 3: LỌC DỰ ÁN
# ===========================================================================
LANGS = ["Python", "R", "SQL"]
TOOLS = ["Pandas", "NumPy", "Excel", "Power BI", "Tableau"]
METHODS = ["Data Cleaning", "EDA", "Statistical Analysis", "Machine Learning"]
DTYPES = ["Structured Data", "Text Data", "Time Series", "Image Data"]
FILTERS = {
    "Ngôn ngữ": ("languages", LANGS),
    "Công cụ": ("tools", TOOLS),
    "Phương pháp": ("methods", METHODS),
    "Loại dữ liệu": ("data_types", DTYPES),
}


@st.cache_data
def load_projects():
    """Gộp projects.csv + project_details.json + Skills.csv."""
    skills, projects, _ = load_data()
    path = DATA / "project_details.json"
    details = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    lowered = {key: [o.lower() for o in opts] for key, opts in FILTERS.values()}

    result = []
    for _, row in projects.iterrows():
        pid = row["Project_id"]
        d = details.get(pid, {})
        techs = [t.strip() for t in row["Technologies"].split(",") if t.strip()]
        tags = {key: {x.lower() for x in d.get(key, [])} for key, _ in FILTERS.values()}
        names = [t.lower() for t in techs]
        for _, sk in skills.iterrows():
            if pid in [x.strip() for x in sk["Related_projects"].split(",")]:
                names.append(sk["Skill_name"].lower())
        for key in ("languages", "tools"):
            tags[key].update(n for n in names if n in lowered[key])

        result.append(dict(
            id=pid, name=row["Project_name"], desc=row["Description"], techs=techs,
            start=row["Start_date"], end=row["End_date"], team=row["Team_size"],
            months=float(row["months"]), github=row["github_url"], demo=row["demo_url"],
            tags=tags, **{k: d.get(k) for k in (
                "problem", "dataset", "records", "attributes", "dtypes", "sample_csv", "methods",
                "preprocessing", "eda", "visualizations", "results", "images",
                "notebook_url", "colab_url")}))
    return result


def project_matches(p, selected, mode):
    checks = []
    for key, chosen in selected.items():
        if chosen:
            hits = [c.lower() in p["tags"][key] for c in chosen]
            checks.append(all(hits) if mode == "AND" else any(hits))
    if not checks:
        return True
    return all(checks) if mode == "AND" else any(checks)


st.subheader("Dự án xử lý dữ liệu: lọc theo công nghệ và xem chi tiết")
all_projects = load_projects()

show_all = st.checkbox("Hiển thị tất cả dự án", value=False, key="show_all")
mode_label = st.radio("Cách kết hợp điều kiện lọc",
                      ["Khớp TẤT CẢ điều kiện đã chọn (AND)", "Khớp MỘT TRONG các điều kiện (OR)"],
                      horizontal=True, disabled=show_all, key="filter_mode")
mode = "AND" if "AND" in mode_label else "OR"

selected = {}
for col, (label, (key, options)) in zip(st.columns(len(FILTERS)), FILTERS.items()):
    with col:
        selected[key] = st.multiselect(label, options, disabled=show_all, key=f"flt_{key}")

shown = all_projects if show_all else [p for p in all_projects if project_matches(p, selected, mode)]
active = 0 if show_all else sum(len(v) for v in selected.values())
st.markdown(f"**Hiển thị {len(shown)} / {len(all_projects)} dự án**"
            + (f" · {active} điều kiện lọc" if active else ""))
if not shown:
    st.info("Không có dự án nào khớp. Hãy bỏ bớt điều kiện hoặc chọn 'Hiển thị tất cả dự án'.")

# ---- Bài 5c: biểu đồ tổng quan dự án với tooltip --------------------------
if shown:
    fig_p = go.Figure(go.Scatter(
        x=[p["months"] for p in shown],
        y=[len(p["techs"]) for p in shown],
        mode="markers+text",
        text=[p["id"] for p in shown], textposition="top center",
        marker=dict(size=[int(p["team"] or 1) * 22 for p in shown], color="#2563eb", opacity=0.6,
                    line=dict(width=1, color="white")),
        customdata=[[wrap(p["name"], 45), wrap(", ".join(p["techs"]), 45), p["start"], p["end"],
                     p["team"], f"{p['records']:,}" if isinstance(p["records"], int) else "Chưa cập nhật"]
                    for p in shown],
        hovertemplate=("<b>%{customdata[0]}</b><br>"
                       "Công nghệ: %{customdata[1]}<br>"
                       "Thời gian: %{customdata[2]} → %{customdata[3]} (≈%{x:.1f} tháng)<br>"
                       "Số công nghệ: %{y} · Nhóm: %{customdata[4]} người<br>"
                       "Số bản ghi: %{customdata[5]}<extra>%{text}</extra>")))
    fig_p.update_layout(
        title="Tổng quan dự án (kích thước bong bóng = quy mô nhóm)",
        xaxis_title="Thời gian thực hiện (tháng)", yaxis_title="Số công nghệ sử dụng",
        yaxis=dict(dtick=1, rangemode="tozero"), xaxis=dict(rangemode="tozero"),
        hoverlabel=dict(align="left", font_size=13), height=360, margin=dict(t=60, b=40))
    st.plotly_chart(fig_p, width="stretch")


# ===========================================================================
# BÀI 4 + BÀI 5b: CHI TIẾT DỰ ÁN (MODAL) VÀ BIỂU ĐỒ PHÂN TÍCH DỮ LIỆU
# ===========================================================================
def load_sample(p, uploaded):
    """Ưu tiên file người dùng tải lên, sau đó tới sample_csv khai báo trong JSON."""
    try:
        if uploaded is not None:
            return pd.read_csv(uploaded, sep=None, engine="python", encoding="utf-8-sig")
        if p.get("sample_csv") and (DATA / p["sample_csv"]).exists():
            return pd.read_csv(DATA / p["sample_csv"], sep=None, engine="python", encoding="utf-8-sig")
    except Exception as e:  # noqa: BLE001
        st.error(f"Không đọc được dataset mẫu: {e}")
    return None


def bullets(items):
    if items:
        st.markdown("\n".join(f"{i}. {x}" for i, x in enumerate(items, 1)))
    else:
        st.write(MISSING)


def eda_charts(df, pid):
    """Biểu đồ phân tích dữ liệu, tooltip hiển thị giá trị, tên biến và thông tin liên quan."""
    num = df.select_dtypes("number")
    if num.empty:
        st.info("Dataset không có cột số để vẽ biểu đồ.")
        return
    col = st.selectbox("Chọn biến số để xem phân phối", num.columns, key=f"hist_{pid}")
    s = num[col].dropna()
    f1 = go.Figure(go.Histogram(
        x=s, marker_color="#2563eb", opacity=0.8, name=col,
        hovertemplate=(f"<b>Biến:</b> {col}<br>Khoảng giá trị: %{{x}}<br>"
                       "Số dòng: <b>%{y}</b><br>"
                       f"Trung bình: {s.mean():.2f} · Trung vị: {s.median():.2f}<br>"
                       f"Min–Max: {s.min():.2f} – {s.max():.2f}<extra></extra>")))
    f1.update_layout(title=f"Phân phối của {col}", xaxis_title=col, yaxis_title="Số dòng",
                     hoverlabel=dict(align="left"), height=340, margin=dict(t=50, b=40))
    st.plotly_chart(f1, width="stretch", key=f"f1_{pid}")

    if num.shape[1] >= 2:
        corr = num.corr().round(2)
        f2 = go.Figure(go.Heatmap(
            z=corr.values, x=corr.columns, y=corr.index, zmin=-1, zmax=1, colorscale="RdBu_r",
            hovertemplate="Biến X: <b>%{x}</b><br>Biến Y: <b>%{y}</b><br>Hệ số tương quan r = <b>%{z}</b><extra></extra>"))
        f2.update_layout(title="Ma trận tương quan", height=420, margin=dict(t=50, b=40),
                         hoverlabel=dict(align="left"))
        st.plotly_chart(f2, width="stretch", key=f"f2_{pid}")

    miss = df.isna().mean().mul(100).round(1)
    f3 = go.Figure(go.Bar(
        x=miss.index, y=miss.values, marker_color="#f59e0b",
        customdata=[[str(df[c].dtype), int(df[c].isna().sum())] for c in miss.index],
        hovertemplate=("Biến: <b>%{x}</b><br>Kiểu dữ liệu: %{customdata[0]}<br>"
                       "Thiếu: %{y}% (%{customdata[1]} dòng)<extra></extra>")))
    f3.update_layout(title="Tỷ lệ giá trị thiếu theo biến", yaxis_title="% thiếu", height=320,
                     margin=dict(t=50, b=40), hoverlabel=dict(align="left"))
    st.plotly_chart(f3, width="stretch", key=f"f3_{pid}")


@st.dialog("Chi tiết dự án", width="large")
def project_dialog(p):
    st.subheader(p["name"])
    st.caption(f"{p['id']} · {p['start']} → {p['end']} · Nhóm {p['team']} người")

    links = [("GitHub", p["github"]), ("Demo", p["demo"]),
             ("Notebook", p["notebook_url"]), ("Google Colab", p["colab_url"])]
    links = [(n, u) for n, u in links if u]
    if links:
        for c, (n, u) in zip(st.columns(len(links)), links):
            c.link_button(n, u, width="stretch")

    tabs = st.tabs(["Bài toán", "Dataset", "Tiền xử lý", "EDA", "Trực quan hoá", "Kết quả", "Công nghệ"])

    with tabs[0]:
        st.markdown("**Mục tiêu và vấn đề cần giải quyết**")
        st.write(p["problem"] or p["desc"] or MISSING)

    uploaded = None
    with tabs[1]:
        up = st.file_uploader("Xem thử dataset mẫu của bạn (CSV)", type=["csv"], key=f"up_{p['id']}")
        uploaded = up
        df = load_sample(p, uploaded)
        st.markdown(f"**Nguồn dữ liệu:** {p['dataset'] or MISSING}")
        rows = len(df) if df is not None else p["records"]
        cols_n = df.shape[1] if df is not None else p["attributes"]
        c1, c2 = st.columns(2)
        c1.metric("Số dòng", f"{rows:,}" if isinstance(rows, int) else "—")
        c2.metric("Số cột", cols_n if cols_n is not None else "—")
        if df is not None:
            info = pd.DataFrame({"Cột": df.columns, "Kiểu dữ liệu": df.dtypes.astype(str).values,
                                 "Thiếu": df.isna().sum().values, "Giá trị duy nhất": df.nunique().values})
            st.markdown("**Kiểu dữ liệu**")
            st.dataframe(info, hide_index=True, width="stretch")
            st.markdown("**Dữ liệu mẫu (100 dòng đầu)**")
            st.dataframe(df.head(100), width="stretch")
        elif p["dtypes"]:
            st.markdown("**Kiểu dữ liệu**")
            st.dataframe(pd.DataFrame(list(p["dtypes"].items()), columns=["Cột", "Kiểu dữ liệu"]),
                         hide_index=True, width="stretch")
        else:
            st.caption("Chưa có dataset mẫu. Tải file CSV lên ở trên hoặc khai báo `sample_csv` trong "
                       "`project_details.json`.")

    with tabs[2]:
        st.markdown("**Các bước làm sạch và tiền xử lý dữ liệu**")
        bullets(p["preprocessing"])

    with tabs[3]:
        st.markdown("**Phát hiện từ quá trình khám phá dữ liệu**")
        bullets(p["eda"])
        if df is not None:
            st.divider()
            eda_charts(df, p["id"])

    with tabs[4]:
        vis = p["visualizations"] or []
        shown_any = False
        for v in vis:
            st.markdown(f"**{v.get('title', 'Biểu đồ')}**")
            img = DATA / "images" / v.get("image", "")
            if v.get("image") and img.exists():
                st.image(str(img), width="stretch")
                shown_any = True
            if v.get("note"):
                st.caption(v["note"])
        for name in (p["images"] or []):
            img = DATA / "images" / name
            if img.exists():
                st.image(str(img), width="stretch")
                shown_any = True
        if not vis and not shown_any:
            st.write(MISSING)
            st.caption("Bỏ ảnh vào `data/images/` và khai báo trong `visualizations` / `images`.")

    with tabs[5]:
        st.markdown("**Kết quả và nhận xét**")
        st.write(p["results"] or MISSING)

    with tabs[6]:
        st.markdown("**Công cụ và công nghệ**")
        st.write(" ".join(f"`{t}`" for t in p["techs"]) or MISSING)
        st.markdown("**Phương pháp xử lý và phân tích**")
        st.write(" ".join(f"`{m}`" for m in (p["methods"] or [])) or MISSING)


for p in shown:
    with st.container(border=True):
        st.subheader(p["name"])
        st.caption(f"{p['id']} · {p['start']} → {p['end']} · Nhóm {p['team']} người")
        left, right = st.columns([3, 2])
        with left:
            st.markdown("**Mô tả bài toán dữ liệu**")
            st.write(p["desc"] or MISSING)
            st.markdown("**Nguồn dữ liệu (Dataset)**")
            st.write(p["dataset"] or MISSING)
            rec = f"{p['records']:,}" if isinstance(p["records"], int) else MISSING
            att = p["attributes"] if p["attributes"] is not None else MISSING
            st.markdown(f"**Số bản ghi:** {rec}  ·  **Số thuộc tính:** {att}")
            st.markdown("**Kết quả đạt được**")
            st.write(p["results"] or MISSING)
        with right:
            st.markdown("**Công nghệ sử dụng**")
            st.write(" ".join(f"`{t}`" for t in p["techs"]) or MISSING)
            st.markdown("**Phương pháp xử lý và phân tích**")
            st.write(" ".join(f"`{m}`" for m in (p["methods"] or [])) or MISSING)
        imgs = [DATA / "images" / n for n in (p["images"] or [])]
        imgs = [i for i in imgs if i.exists()]
        if imgs:
            for c, img in zip(st.columns(len(imgs)), imgs):
                c.image(str(img), width="stretch")
        if st.button("Xem chi tiết dự án", key=f"detail_{p['id']}", type="primary"):
            project_dialog(p)
