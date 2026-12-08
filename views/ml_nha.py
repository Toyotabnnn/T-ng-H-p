"""Ứng dụng Streamlit - Trực quan hóa mô hình học máy (Bài 8)
Phân loại nhà đắt/rẻ bằng Cây quyết định (Decision Tree) trên dữ liệu house_prices.csv
Chạy:  streamlit run app.py"""
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
from sklearn.tree import DecisionTreeClassifier, plot_tree
from sklearn.model_selection import train_test_split
from sklearn.metrics import confusion_matrix

DEFAULT_CSV = Path(__file__).resolve().parent.parent / "data" / "house_prices.csv"


# ---------------------------------------------------------------- Dữ liệu
def to_rupees(s):
    """'42 Lac' -> rupee, '1.5 Cr' -> rupee"""
    try:
        v, u = str(s).strip().split()[:2]
        return float(v) * (1e5 if u.lower().startswith("lac") else 1e7 if u.lower().startswith("cr") else np.nan)
    except Exception:
        return np.nan


@st.cache_data(show_spinner="Đang đọc và làm sạch dữ liệu...")
def load_data(source):
    """source: đường dẫn (str) hoặc bytes của file .csv / .zip"""
    cols = ["Amount(in rupees)", "Carpet Area", "Bathroom"]
    if isinstance(source, bytes):
        from io import BytesIO
        try:
            raw = pd.read_csv(BytesIO(source), usecols=cols)
        except Exception:
            raw = pd.read_csv(BytesIO(source), usecols=cols, compression="zip")
    else:
        raw = pd.read_csv(source, usecols=cols)
    num = lambda c: pd.to_numeric(raw[c].astype(str).str.extract(r"([\d.]+)")[0], errors="coerce")
    df = pd.DataFrame({"price": raw["Amount(in rupees)"].map(to_rupees) / 1e7,   # đơn vị: Crore
                       "area": num("Carpet Area"), "bath": num("Bathroom")}).dropna()
    df = df[df.area.between(100, 3000) & df.bath.between(1, 6) & df.price.between(0.05, 20)]
    return df.reset_index(drop=True)


@st.cache_resource(show_spinner="Đang huấn luyện mô hình...")
def train(df, depth):
    median = df.price.median()
    X, y = df[["area", "bath"]].values, (df.price > median).astype(int).values
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    model = DecisionTreeClassifier(max_depth=depth, random_state=42).fit(Xtr, ytr)
    cm = confusion_matrix(yte, model.predict(Xte))
    TN, FP, FN, TP = cm.ravel()
    metrics = {"Độ chính xác": (TP + TN) / cm.sum(), "Precision": TP / (TP + FP), "Recall": TP / (TP + FN)}
    return model, median, Xte, yte, cm, metrics


# ---------------------------------------------------------------- Biểu đồ
def fig_confusion(cm):
    fig, ax = plt.subplots(figsize=(5.5, 4.8))
    im = ax.imshow(cm, cmap="Blues", interpolation="nearest"); fig.colorbar(im, ax=ax)
    ax.set_xticks([0, 1], ["Dự đoán: Rẻ", "Dự đoán: Đắt"]); ax.set_yticks([0, 1], ["Thực tế: Rẻ", "Thực tế: Đắt"])
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{cm[i, j]:,}", ha="center", va="center", fontsize=14,
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_title("Ma trận nhầm lẫn"); ax.set_xlabel("Nhãn dự đoán"); ax.set_ylabel("Nhãn thực tế")
    fig.tight_layout(); return fig


def fig_metrics(metrics):
    fig, ax = plt.subplots(figsize=(5.5, 4.8))
    bars = ax.bar(list(metrics), list(metrics.values()), color=["blue", "orange", "green"])
    for b, v in zip(bars, metrics.values()):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.2f}", ha="center", fontsize=12)
    ax.set_ylim(0, 1); ax.set_title("Các chỉ số đánh giá mô hình"); ax.set_xlabel("Chỉ số"); ax.set_ylabel("Giá trị")
    fig.tight_layout(); return fig


def fig_boundary(model, Xte, yte, point=None):
    xx, yy = np.meshgrid(np.arange(100, 3001, 10), np.arange(0.5, 6.51, 0.05))
    Z = model.predict(np.c_[xx.ravel(), yy.ravel()]).reshape(xx.shape)
    s = np.random.RandomState(1).choice(len(Xte), min(2000, len(Xte)), replace=False)
    jitter = np.random.RandomState(2).uniform(-0.12, 0.12, len(s))
    fig, ax = plt.subplots(figsize=(10, 5.8))
    cs = ax.contourf(xx, yy, Z, alpha=0.4, cmap="coolwarm")
    ax.scatter(Xte[s, 0], Xte[s, 1] + jitter, c=yte[s], cmap="coolwarm", s=14, edgecolors="none")
    if point is not None:
        ax.scatter(*point, marker="*", s=450, color="gold", edgecolors="black", linewidths=1.5, label="Căn nhà bạn nhập", zorder=5)
        ax.legend(loc="upper right")
    ax.set_xlim(100, 3000); ax.set_ylim(0.5, 6.5)
    ax.set_xlabel("Diện tích sử dụng (sqft)"); ax.set_ylabel("Số phòng tắm")
    ax.set_title("Biểu đồ phân tán và ranh giới quyết định")
    fig.colorbar(cs, ax=ax, label="Nhà đắt (1: Đắt, 0: Rẻ)"); fig.tight_layout(); return fig


def fig_tree(model):
    fig, ax = plt.subplots(figsize=(17, 7))
    nodes = plot_tree(model, feature_names=["Diện tích", "Số phòng tắm"], class_names=["Rẻ", "Đắt"], filled=True,
                      rounded=True, impurity=False, proportion=True, fontsize=9, ax=ax)
    for t in nodes:
        t.set_text(t.get_text().replace("samples", "mẫu").replace("value = ", "rẻ/đắt = ").replace("class", "dự đoán"))
    for t in ax.texts:
        if t.get_text().strip() == "True": t.set_text("Đúng")
        elif t.get_text().strip() == "False": t.set_text("Sai")
    ax.set_title(f"Cây quyết định (độ sâu tối đa = {model.get_params()['max_depth']})")
    fig.tight_layout(); return fig


# ---------------------------------------------------------------- Giao diện
st.title("🏠 Trực quan hóa mô hình học máy: phân loại nhà đắt / rẻ")
st.caption("Mô hình duy nhất: Cây quyết định (Decision Tree). Nhà **đắt** là nhà có giá cao hơn giá trung vị của toàn bộ dữ liệu.")

with st.sidebar:
    st.header("⚙️ Thiết lập")
    up = st.file_uploader("Tải file dữ liệu (house_prices.csv hoặc .zip)", type=["csv", "zip"])
    depth = st.slider("Độ sâu tối đa của cây", 2, 6, 3, help="Mặc định 3: ranh giới gọn, dễ đọc và không bị học thuộc dữ liệu.")

if up is not None:
    source = up.getvalue()
elif DEFAULT_CSV.exists():
    source = str(DEFAULT_CSV)
else:
    st.info("Hãy đặt file **house_prices.csv** cạnh file `app.py`, hoặc tải file lên ở thanh bên trái.")
    st.stop()

try:
    df = load_data(source)
except Exception as e:
    st.error(f"Không đọc được dữ liệu: {e}")
    st.stop()
model, median, Xte, yte, cm, metrics = train(df, depth)

tab_data, tab_cm, tab_metrics, tab_boundary, tab_tree, tab_predict = st.tabs(
    ["📊 Dữ liệu", "🔲 Ma trận nhầm lẫn", "📏 Chỉ số", "🗺️ Ranh giới quyết định", "🌳 Cây quyết định", "🔮 Dự đoán"])

with tab_data:
    c1, c2, c3 = st.columns(3)
    c1.metric("Số căn nhà", f"{len(df):,}")
    c2.metric("Giá trung vị", f"{median:.2f} Crore")
    c3.metric("Số mẫu kiểm tra", f"{len(yte):,}")
    st.write("Mẫu dữ liệu sau khi làm sạch (giá tính theo Crore, diện tích theo sqft):")
    st.dataframe(df.head(100).rename(columns={"price": "Giá (Crore)", "area": "Diện tích (sqft)", "bath": "Số phòng tắm"}),
                 width="stretch")

with tab_cm:
    col, txt = st.columns([1, 1])
    col.pyplot(fig_confusion(cm))
    TN, FP, FN, TP = cm.ravel()
    txt.markdown(f"""**Cách đọc**
- **{TN:,}** căn rẻ được dự đoán đúng là rẻ.
- **{TP:,}** căn đắt được dự đoán đúng là đắt.
- **{FP:,}** căn rẻ bị dự đoán nhầm là đắt.
- **{FN:,}** căn đắt bị bỏ sót (dự đoán là rẻ).""")

with tab_metrics:
    col, txt = st.columns([1, 1])
    col.pyplot(fig_metrics(metrics))
    for k, v in metrics.items():
        txt.metric(k, f"{v:.1%}")
    txt.caption("Precision: khi mô hình báo 'đắt' thì đúng bao nhiêu %. Recall: mô hình tìm ra được bao nhiêu % số nhà đắt thật.")

with tab_boundary:
    st.pyplot(fig_boundary(model, Xte, yte))
    st.caption("Màu đỏ = nhà đắt, màu xanh = nhà rẻ. Các điểm được lệch nhẹ theo trục dọc để không chồng lên nhau.")

with tab_tree:
    st.pyplot(fig_tree(model))

with tab_predict:
    st.subheader("Nhập thông tin căn nhà")
    c1, c2 = st.columns(2)
    area = c1.number_input("Diện tích sử dụng (sqft)", 100, 3000, 900, step=50)
    bath = c2.selectbox("Số phòng tắm", [1, 2, 3, 4, 5, 6], index=1)
    proba = model.predict_proba([[area, bath]])[0]
    pred = int(np.argmax(proba))
    (st.error if pred else st.success)(
        f"Dự đoán: **{'ĐẮT' if pred else 'RẺ'}** (xác suất đắt = {proba[1]:.1%}; giá trung vị = {median:.2f} Crore)")
    st.pyplot(fig_boundary(model, Xte, yte, point=(area, bath)))
