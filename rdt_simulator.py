import streamlit as st
import numpy as np
import plotly.graph_objects as go

# 页面基本配置
st.set_page_config(page_title="轮缘推进器负载模拟", layout="wide")
st.title("水下轮缘推进器 (RDT) 负载扭矩与进速比模拟")
st.markdown("通过调节左侧参数，实时观察**进速比**如何影响电机所需的**负载扭矩**。")

# 滑动条与数字输入框的无缝交叉同步
if 'rpm_slider' not in st.session_state:
    st.session_state.rpm_slider = 500
if 'rpm_num' not in st.session_state:
    st.session_state.rpm_num = 500
if 'v_slider' not in st.session_state:
    st.session_state.v_slider = 0.0
if 'v_num' not in st.session_state:
    st.session_state.v_num = 0.0

def sync_rpm_from_slider(): st.session_state.rpm_num = st.session_state.rpm_slider
def sync_rpm_from_num(): st.session_state.rpm_slider = st.session_state.rpm_num
def sync_v_from_slider(): st.session_state.v_num = st.session_state.v_slider
def sync_v_from_num(): st.session_state.v_slider = st.session_state.v_num

# 侧边栏：输入参数控制
st.sidebar.header("🕹️ 参数控制面板")

st.sidebar.markdown("**1. 推进器转速 n (r/min)**")
col1, col2 = st.sidebar.columns([2, 1])
with col1:
    st.slider("转速滑动", 0, 1000, key="rpm_slider", step=10, on_change=sync_rpm_from_slider, label_visibility="collapsed")
with col2:
    st.number_input("转速输入", 0, 1000, key="rpm_num", step=10, on_change=sync_rpm_from_num, label_visibility="collapsed")

st.sidebar.markdown("**2. 潜航器航速 V (m/s)**")
col3, col4 = st.sidebar.columns([2, 1])
with col3:
    st.slider("航速滑动", 0.0, 10.0, key="v_slider", step=0.1, on_change=sync_v_from_slider, label_visibility="collapsed")
with col4:
    st.number_input("航速输入", 0.0, 10.0, key="v_num", step=0.1, on_change=sync_v_from_num, label_visibility="collapsed")

st.sidebar.markdown("---")
st.sidebar.subheader("⚙️ 推进系统固定参数")
D = st.sidebar.number_input("螺旋桨直径 D (m)", value=0.4, step=0.1)
rho = st.sidebar.number_input("水密度 ρ (kg/m³)", value=1000.0, step=10.0)
T_rated = st.sidebar.number_input("电机额定扭矩 (N·m)", value=280.0, step=10.0, help="用于在图表中生成参考红线")

# 核心物理计算与状态判定
n_rpm = st.session_state.rpm_slider
V = st.session_state.v_slider

def calculate_torque(rpm, v, d, rho_water):
    n_rps = rpm / 60.0
    if n_rps > 0:
        J = v / (n_rps * d)
    else:
        J = 0.0
        
    K_Q = max(0.0, 0.06 - (0.04 * J))
    Q = K_Q * rho_water * (n_rps**2) * (d**5)
    return J, K_Q, Q

current_J, current_KQ, current_Q = calculate_torque(n_rpm, V, D, rho)

col_a, col_b, col_c = st.columns(3)
col_a.metric("当前进速比 (J)", f"{current_J:.2f}")
col_b.metric("当前扭矩系数 (K_Q)", f"{current_KQ:.4f}")

delta_color = "normal" if current_Q <= T_rated else "inverse"
col_c.metric("电机所需扭矩 (N·m)", f"{current_Q:.1f}", delta=f"额定极限: {T_rated}", delta_color=delta_color)

if current_J < 0.1:
    st.error("⚠️ **当前工况：系泊 / 起步加速阶段。** (进速比极低) 航速极低而转速偏高，扭矩系数最大。电机正承受极大的低速峰值负载！")
elif current_J >= 0.1 and current_KQ > 0.01:
    st.success("✅ **当前工况：正常巡航阶段。** (进速比适中) 航速与转速匹配良好，桨叶水阻减小，电机负载显著回落并处于经济区间。")
elif current_KQ <= 0.01:
    st.warning("💨 **当前工况：高进速滑翔 / 风车状态。** (进速比过大) 航速过快导致迎面水流反而推着螺旋桨转，电机几乎无需输出扭矩，甚至进入回馈状态。")

# ==========================================
# 使用 Plotly 绘制高级交互式曲线
# ==========================================
st.subheader("负载扭矩 - 转速特性曲线 (当前航速下)")

rpms = np.linspace(0, 1000, 100)
torques = [calculate_torque(r, V, D, rho)[2] for r in rpms]

# 初始化图表
fig = go.Figure()

# 1. 绘制负载曲线
fig.add_trace(go.Scatter(
    x=rpms, y=torques, 
    mode='lines', 
    name=f'当前负载曲线 (V={V} m/s)',
    line=dict(color='#1f77b4', width=3)
))

# 2. 绘制电机额定扭矩参考线
fig.add_trace(go.Scatter(
    x=[0, 1000], y=[T_rated, T_rated], 
    mode='lines', 
    name=f'电机额定扭矩 ({T_rated} N·m)',
    line=dict(color='gray', width=2, dash='dash')
))

# 3. 标记当前动态工作点
fig.add_trace(go.Scatter(
    x=[n_rpm], y=[current_Q], 
    mode='markers+text', 
    name='当前工作点',
    marker=dict(color='#d62728', size=14),
    text=[f'<b>({n_rpm} rpm, {current_Q:.1f} Nm)</b>'],
    textposition="top left",
    textfont=dict(color='#d62728', size=14)
))

# 4. 图表布局与美化
max_y = max(max(torques), T_rated, current_Q) * 1.1
fig.update_layout(
    xaxis_title='<b>转速 n (r/min)</b>',
    yaxis_title='<b>所需扭矩 Q (N·m)</b>',
    yaxis=dict(range=[-5, max_y]),
    hovermode="x unified", # 开启高级悬停提示框
    margin=dict(l=20, r=20, t=30, b=20),
    legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01)
)

# 将图表渲染到网页
st.plotly_chart(fig, use_container_width=True)
