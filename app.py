"""CV online của Hạ Đình Hải - Streamlit (gộp Lab 5, Lab 7, Lab 8).
Chạy:  py -m pip install -r requirements.txt
       py -m streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="CV online · Hạ Đình Hải", page_icon="📈", layout="wide")

pages = [
    st.Page("views/home.py", title="Giới thiệu", icon="🏠", default=True),
    st.Page("views/cv_dashboard.py", title="Hồ sơ và năng lực", icon="📈"),
    st.Page("views/thoi_tiet.py", title="Thời tiết Hà Nội", icon="🌦️"),
    st.Page("views/ml_nha.py", title="Dự đoán giá nhà", icon="🏠"),
]
st.navigation(pages).run()
