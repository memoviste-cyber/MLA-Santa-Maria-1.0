import streamlit as st
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

st.set_page_config(page_title="MLA | Evaluación bilateral", layout="wide")

@st.cache_data
def cargar_curvas():
    curvas = {}
    archivo = Path(__file__).with_name("curvas.txt")
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        etiqueta, puntos = linea.split("|", 1)
        datos = np.array([[float(v) for v in par.split(",")] for par in puntos.split(";")], dtype=float)
        curvas[int(etiqueta)] = datos[np.argsort(datos[:, 0])]
    return curvas

curvas = cargar_curvas()
percentiles = sorted(curvas)
edad_min = max(c[0, 0] for c in curvas.values())
edad_max = min(c[-1, 0] for c in curvas.values())

def calcular_percentil(edad, al):
    valores = np.array([np.interp(edad, curvas[p][:, 0], curvas[p][:, 1]) for p in percentiles])
    if al < valores[0]:
        return "<P2", "Debajo de P2"
    if al > valores[-1]:
        return ">P98", "Sobre P98"
    indice = int(np.searchsorted(valores, al, side="right"))
    if indice == 0:
        return "P2.0", "Sobre P2"
    if indice == len(valores):
        return "P98.0", "Sobre P98"
    if np.isclose(al, valores[indice-1], atol=1e-8):
        posicion = f"Sobre P{percentiles[indice-1]}"
    else:
        posicion = f"Entre P{percentiles[indice-1]} y P{percentiles[indice]}"
    return f"P{np.interp(al, valores, percentiles):.1f}", posicion

st.title("MLA | Evaluación bilateral")
st.caption("Reconstrucción exploratoria de curvas percentilares digitalizadas. No es una herramienta clínica validada.")
with st.form("evaluacion"):
    edad = st.number_input("Edad (años)", min_value=float(np.ceil(edad_min*100)/100), max_value=float(np.floor(edad_max*100)/100), value=10.0, step=0.1, format="%.2f")
    c1, c2 = st.columns(2)
    with c1:
        od = st.number_input("Longitud axial OD (mm)", 20.0, 28.0, 24.0, 0.01, format="%.2f")
        se_od = st.number_input("Equivalente esférico OD (D)", -25.0, 15.0, -2.0, 0.25, format="%.2f")
    with c2:
        oi = st.number_input("Longitud axial OI (mm)", 20.0, 28.0, 24.0, 0.01, format="%.2f")
        se_oi = st.number_input("Equivalente esférico OI (D)", -25.0, 15.0, -2.0, 0.25, format="%.2f")
    tratamiento = st.selectbox("Tratamiento", ["Sin tratamiento", "Atropina 0.01%", "Atropina 0.025%", "Atropina 0.05%", "MiyoSmart / DIMS", "Stellest / HAL", "Ortoqueratología", "Lente monofocal", "Otro"])
    actualizar = st.form_submit_button("Actualizar gráfico", type="primary")

p_od, pos_od = calcular_percentil(edad, od)
p_oi, pos_oi = calcular_percentil(edad, oi)
fig, ax = plt.subplots(figsize=(12, 7))
edades = np.linspace(edad_min, edad_max, 350)
y75 = np.interp(edades, curvas[75][:, 0], curvas[75][:, 1])
y90 = np.interp(edades, curvas[90][:, 0], curvas[90][:, 1])
y95 = np.interp(edades, curvas[95][:, 0], curvas[95][:, 1])
ax.fill_between(edades, 20, y75, color="green", alpha=.10)
ax.fill_between(edades, y75, y90, color="yellow", alpha=.15)
ax.fill_between(edades, y90, y95, color="orange", alpha=.15)
ax.fill_between(edades, y95, 28, color="red", alpha=.10)
colores = {2:"gray", 5:"gray", 10:"gray", 25:"gray", 50:"blue", 75:"green", 90:"orange", 95:"red", 98:"purple"}
for p, curva in curvas.items():
    ax.plot(curva[:, 0], curva[:, 1], color=colores[p], linewidth=1.8)
    ax.text(25.15, curva[-1, 1], f"P{p}", color=colores[p], fontsize=9, va="center", clip_on=False)
ax.scatter(edad, od, color="blue", s=150, edgecolors="white", linewidth=1, zorder=10, label="OD")
ax.scatter(edad, oi, color="red", s=150, edgecolors="white", linewidth=1, zorder=10, label="OI")
ax.set(xlim=(6, 26), ylim=(20, 28), xlabel="Edad (años)", ylabel="Longitud axial (mm)", title="MLA | Crecimiento Axial Bilateral")
ax.set_xticks(np.arange(6, 27, 2))
ax.set_yticks(np.arange(20, 29, 1))
ax.grid(True, alpha=.35)
ax.legend(loc="upper left")
fig.subplots_adjust(right=.85)
st.pyplot(fig)
plt.close(fig)

st.subheader("Resultados del paciente")
st.write(f"**Edad:** {edad:.2f} años | **Tratamiento:** {tratamiento}")
r1, r2 = st.columns(2)
with r1:
    st.markdown("### 🔵 Ojo derecho (OD)")
    st.write(f"AL: **{od:.2f} mm** | SE: **{se_od:.2f} D**")
    st.write(f"Percentil estimado: **{p_od}** | {pos_od}")
with r2:
    st.markdown("### 🔴 Ojo izquierdo (OI)")
    st.write(f"AL: **{oi:.2f} mm** | SE: **{se_oi:.2f} D**")
    st.write(f"Percentil estimado: **{p_oi}** | {pos_oi}")
st.write(f"**Diferencia interocular:** {abs(od-oi):.2f} mm")
st.info("Los percentiles se estiman por interpolación de curvas digitalizadas. No equivalen a un diagnóstico refractivo ni deben ser la única base para decisiones clínicas.")
