"""Trang chủ: câu chuyện riêng + lối vào ba phần của CV."""
import json
from pathlib import Path

import streamlit as st

DATA = Path(__file__).resolve().parent.parent / "data"
p = json.loads((DATA / "profile.json").read_text(encoding="utf-8-sig"), strict=False)

c_img, c_txt = st.columns([1, 3])
with c_img:
    av = DATA / "images" / "avatar.jpg"
    if av.exists():
        st.image(str(av), width="stretch")
with c_txt:
    st.title(p["full_name"])
    st.markdown(f"**{p['job_title']}** · FPT Polytechnic · {p['address']}")
    st.write(p["about_me"])
    st.caption("🎯 " + p["career_objective"])
    if p.get("github_url"):
        st.link_button("GitHub", p["github_url"])

st.divider()
st.markdown(
    "Mình học Xử lý dữ liệu và luôn băn khoăn: *làm sao để nhà tuyển dụng tin mình giỏi, "
    "thay vì chỉ đọc vài dòng tự giới thiệu?* Câu trả lời của mình là biến chính CV thành một "
    "ứng dụng dữ liệu. Ba phần dưới đây là một hành trình: **mô tả bản thân → nhìn quanh nơi "
    "mình sống → dự đoán**."
)

a, b, c = st.columns(3)
with a, st.container(border=True):
    st.subheader("1 · Thông tin")
    st.write("Điểm học tập, chứng chỉ, kỹ năng và dự án được tính từ bằng chứng thật, "
             "không tự chấm điểm. Có radar năng lực, bộ lọc và chi tiết từng dự án.")
    st.page_link("views/cv_dashboard.py", label="Xem hồ sơ và năng lực", icon="📈")
with b, st.container(border=True):
    st.subheader("2 · Nơi ở")
    st.write("Mình sống ở Tằng My, Phúc Thịnh. Mình lấy thời tiết 2026 của chính nơi đó, "
             "rồi mở rộng ra 126 xã/phường để xem quê mình đứng đâu so với cả Hà Nội.")
    st.page_link("views/thoi_tiet.py", label="Xem thời tiết nơi ở", icon="🌦️")
with c, st.container(border=True):
    st.subheader("3 · Dự đoán giá nhà")
    st.write("Từ mô tả và trực quan hoá, mình thử để máy học: một căn nhà có diện tích và số "
             "phòng tắm như vậy thì đắt hay rẻ? Cây quyết định giúp giải thích được lý do.")
    st.page_link("views/ml_nha.py", label="Thử dự đoán giá nhà", icon="🏠")

st.divider()
st.caption("Công nghệ: Python · Streamlit · Pandas · Plotly · Folium · Scikit-learn · Open-Meteo API")
