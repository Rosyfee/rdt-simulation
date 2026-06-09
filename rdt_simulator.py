import streamlit as st
import numpy as np
import matplotlib.pyplot as plt

# ==========================================
# 1. 解决 Matplotlib 中文“豆腐块”乱码
# ==========================================
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'PingFang SC', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

# ==========================================
# 2. 页面基本配置
# ==========================================
st.set_page_config(page_title="轮缘推进器负载模拟", layout="wide")
st.title("水下轮缘推进器 (RDT) 负载扭矩与进速比模拟")
st.markdown("通过调节左侧参数，实时观察**进速比**如何影响电机所需的**负载扭矩**。")

# ==========================================
# 3. 滑动条与数字输入框的【无缝交叉同步】
# ==========================================
# 初始化控件的专属记忆体 (key)
if 'rpm_slider' not in st.session_state:
    st.session_state.rpm_slider = 500
if 'rpm_num' not in st.session_state:
    st.session_state.rpm_num = 500

if 'v_slider' not in st.session_state:
    st.session_state.v_slider = 0.0
if 'v_num' not in st.session_state:
    st.session_state.v_num = 0.0

# 交叉同步回调函数（动 A 就强行改 B）
def sync_rpm_from_slider(): st.session_state.rpm_num = st.session_state.rpm_slider
def sync_rpm_from_num(): st.session_state.rpm_slider = st.session_state.rpm_num
def sync_v_from_slider(): st.session_state.v_num = st.session_state.v_slider
def sync_v_from_num(): st.session_state.v_slider = st.session_state.v_num


# ==========================================
# 4. 侧边栏：输入参数控制
# ==========================================
st.sidebar.header("🕹️ 参数控制面板")

# --- 转速控制区 ---
st.sidebar.markdown("**1. 推进器转速 n (r/min)**")
col1, col2 = st.sidebar.columns([2, 1])
with col1:
    st.slider("转速滑动", 0, 1000, key="rpm_slider", step=10, on_change=sync_rpm_from_slider, label_visibility="collapsed")
with col2:
    st.number_input("转速输入", 0, 1000, key="rpm_num", step=10, on_change=sync_rpm_from_num, label_visibility="collapsed")

# --- 航速控制区 ---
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

# ==========================================
# 5. 核心物理计算与状态判定
# ==========================================
# 提取同步后的最终值进行计算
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

# 主界面：核心数据展示区
col_a, col_b, col_c = st.columns(3)
col_a.metric("当前进速比 (J)", f"{current_J:.2f}")
col_b.metric("当前扭矩系数 (K_Q)", f"{current_KQ:.4f}")

# 如果所需扭矩超过额定值，数字变红警告
delta_color = "normal" if current_Q <= T_rated else "inverse"
col_c.metric("电机所需扭矩 (N·m)", f"{current_Q:.1f}", delta=f"额定极限: {T_rated}", delta_color=delta_color)

# 严谨的物理状态评价智能提示
if current_J < 0.1:
    st.error("⚠️ **当前工况：系泊 / 起步加速阶段。** (进速比极低) 航速极低而转速偏高，扭矩系数最大。电机正承受极大的低速峰值负载！")
elif current_J >= 0.1 and current_KQ > 0.01:
    st.success("✅ **当前工况：正常巡航阶段。** (进速比适中) 航速与转速匹配良好，桨叶水阻减小，电机负载显著回落并处于经济区间。")
elif current_KQ <= 0.01:
    st.warning("💨 **当前工况：高进速滑翔 / 风车状态。** (进速比过大) 航速过快导致迎面水流反而推着螺旋桨转，电机几乎无需输出扭矩，甚至进入回馈状态。")

# ==========================================
# 6. 绘制动态负载曲线图
# ==========================================
st.subheader("负载扭矩 - 转速特性曲线 (当前航速下)")

rpms = np.linspace(0, 1000, 100)
torques = [calculate_torque(r, V, D, rho)[2] for r in rpms]

fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(rpms, torques, label=f'当前负载曲线 (V={V} m/s)', color='#1f77b4', linewidth=2.5)

# 绘制电机额定扭矩参考线
ax.axhline(y=T_rated, color='gray', linestyle='--', alpha=0.7, label=f'电机额定扭矩 ({T_rated} N·m)')

# 标记当前工况点
ax.scatter([n_rpm], [current_Q], color='#d62728', s=120, zorder=5, label='当前工作点')
ax.annotate(f' ({n_rpm} rpm, {current_Q:.1f} Nm)',
            (n_rpm, current_Q),
            xytext=(5, 5), textcoords='offset points',
            fontsize=12, color='#d62728', fontweight='bold')

# 动态调整 Y 轴上限，防止超载时点跑出画面
max_y = max(max(torques), T_rated, current_Q) * 1.1
ax.set_ylim(-5, max_y)

ax.set_xlabel('转速 n (r/min)', fontsize=12)
ax.set_ylabel('所需扭矩 Q (N·m)', fontsize=12)
ax.grid(True, linestyle='--', alpha=0.6)
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.legend()

st.pyplot(fig)