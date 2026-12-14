
import streamlit as st
import pandas as pd
import ezdxf
import re, math, io
from collections import Counter

st.set_page_config(page_title="Free BBS Generator", page_icon="🏗️", layout="wide")

st.markdown("""
<style>
.main {background:#f5f7fb}
.block-container {padding-top:1.5rem; max-width:1400px}
.hero {background:linear-gradient(120deg,#123b5d,#176b87);padding:24px;border-radius:18px;color:white;margin-bottom:18px}
.hero h1 {color:white;margin:0;font-size:2.1rem}
.hero p {color:#dcecf5;margin:8px 0 0}
.small-note {color:#65758b;font-size:.9rem}
</style>
<div class="hero">
<h1>🏗️ BBS ENGINE</h1>
<p>Free CAD-to-Bar Bending Schedule workspace · RCC structural elements</p>
</div>
""", unsafe_allow_html=True)

st.warning("MVP notice: this version reads DXF geometry and reinforcement annotations, then lets you verify/edit bar data before calculating. It does not yet reliably infer every bar shape or reinforcement arrangement from an arbitrary drawing. Never use an unverified schedule for fabrication.")

ELEMENTS = ["Footing", "Raft", "Retaining wall", "Beam", "Column", "Slab", "Staircase", "Pile cap", "Pedestal", "Shear wall", "Other"]
SHAPES = ["Straight", "L-bar", "U-bar", "Stirrup/Tie", "User-defined"]

def clean_text(s):
    s = s.replace("\\P", " ").replace("\\~", " ")
    s = re.sub(r"\{\\[^;]*;", "", s).replace("}", "")
    return re.sub(r"\s+", " ", s).strip()

def parse_dxf(data):
    doc = ezdxf.read(io.BytesIO(data))
    msp = doc.modelspace()
    texts, layer_counts, geometry = [], Counter(), []
    for ent in msp:
        typ = ent.dxftype()
        layer = ent.dxf.layer if ent.dxf.hasattr("layer") else "0"
        layer_counts[layer] += 1
        if typ == "TEXT":
            texts.append({"Layer": layer, "Type": typ, "Text": clean_text(ent.dxf.text)})
        elif typ == "MTEXT":
            texts.append({"Layer": layer, "Type": typ, "Text": clean_text(ent.text)})
        elif typ in ("LINE", "LWPOLYLINE", "POLYLINE", "ARC", "CIRCLE"):
            try:
                if typ == "LINE":
                    a,b=ent.dxf.start,ent.dxf.end
                    length=math.dist((a.x,a.y),(b.x,b.y))
                elif typ == "LWPOLYLINE":
                    length=ent.length()
                elif typ == "POLYLINE":
                    length=ent.length
                elif typ == "ARC":
                    length=abs(ent.dxf.radius*math.radians(ent.dxf.end_angle-ent.dxf.start_angle))
                else:
                    length=2*math.pi*ent.dxf.radius
                geometry.append({"Layer":layer,"Type":typ,"Length (drawing units)":float(length)})
            except Exception:
                pass
    return texts, layer_counts, geometry

def suggest_dia(text):
    m=re.search(r'(?i)(?:Ø|%%c|dia\.?\s*)(\d{1,2})\s*(?:mm)?',text)
    if not m:
        m=re.search(r'(?i)(\d{1,2})\s*mm',text)
    return int(m.group(1)) if m else None

def suggest_spacing(text):
    m=re.search(r'(?i)@\s*(\d{2,4})\s*(?:mm)?|(?:c/c|cc)\s*(\d{2,4})',text)
    return int(next(g for g in m.groups() if g)) if m else None

def weight_per_m(d):
    return (d*d)/162.0

def calc_row(r):
    dia=float(r["Dia (mm)"] or 0)
    qty=float(r["No. of bars"] or 0)
    cl=float(r["Cutting length (mm)"] or 0)
    total_m=qty*cl/1000
    return total_m, total_m*weight_per_m(dia) if dia>0 else 0

st.sidebar.header("1 · Drawing")
uploaded = st.sidebar.file_uploader("Upload CAD drawing (DXF)", type=["dxf"])
st.sidebar.caption("For DWG: open in AutoCAD → SAVEAS → DXF, then upload. Direct DWG parsing is not enabled in this free MVP.")
st.sidebar.header("2 · Units")
units = st.sidebar.selectbox("Drawing units", ["Millimetres (mm)", "Metres (m)", "Feet (ft)", "Unknown / verify"], index=0)
unit_factor = {"Millimetres (mm)":1, "Metres (m)":1000, "Feet (ft)":304.8, "Unknown / verify":1}[units]
if units == "Unknown / verify":
    st.sidebar.error("Confirm drawing units before using extracted geometry lengths.")

texts=[]; layers=Counter(); geom=[]
if uploaded:
    try:
        texts,layers,geom=parse_dxf(uploaded.getvalue())
        st.success(f"DXF loaded: {uploaded.name} · {len(texts)} text annotations · {len(geom)} geometry entities")
    except Exception as e:
        st.error(f"Could not read this DXF: {e}. Please export as a standard AutoCAD DXF.")
        st.stop()

tab1,tab2,tab3,tab4 = st.tabs(["BBS workspace", "Drawing inspection", "Calculation guide", "About"])
with tab1:
    st.subheader("Bar schedule")
    st.write("Add the bar details from your reinforcement drawing. Extracted notes can be used as a reference; verify every value.")
    if texts:
        candidates=[]
        for t in texts:
            tx=t["Text"]
            dia=suggest_dia(tx); sp=suggest_spacing(tx)
            if dia or sp or re.search(r'\b(?:T|B|BM|BAR)\s*[-#]?\s*\d+',tx,re.I):
                candidates.append({"Layer":t["Layer"],"Annotation":tx,"Suggested dia (mm)":dia,"Suggested spacing (mm)":sp})
        with st.expander(f"Detected reinforcement-like notes ({len(candidates)})", expanded=True):
            if candidates: st.dataframe(pd.DataFrame(candidates), use_container_width=True, hide_index=True)
            else: st.info("No common reinforcement callouts detected. You can enter rows manually below.")
    template = pd.DataFrame([
        {"Element":"Footing","Bar mark":"F1-B1","Shape":"Straight","Dia (mm)":12,"No. of bars":10,"Cutting length (mm)":1800,"Spacing (mm)":150,"Remarks":"Verify against drawing"},
        {"Element":"Beam","Bar mark":"B1-S1","Shape":"Stirrup/Tie","Dia (mm)":8,"No. of bars":20,"Cutting length (mm)":1100,"Spacing (mm)":150,"Remarks":"Example only"}
    ])
    if "bbs_df" not in st.session_state:
        st.session_state.bbs_df=template
    edited=st.data_editor(st.session_state.bbs_df, num_rows="dynamic", use_container_width=True, key="bbs_editor",
        column_config={
            "Element":st.column_config.SelectboxColumn(options=ELEMENTS, required=True),
            "Shape":st.column_config.SelectboxColumn(options=SHAPES, required=True),
            "Dia (mm)":st.column_config.NumberColumn(min_value=0, step=1, format="%d"),
            "No. of bars":st.column_config.NumberColumn(min_value=0, step=1),
            "Cutting length (mm)":st.column_config.NumberColumn(min_value=0, step=1),
            "Spacing (mm)":st.column_config.NumberColumn(min_value=0, step=5)
        })
    st.session_state.bbs_df=edited
    rows=[]
    for _,r in edited.fillna(0).iterrows():
        total_m,kg=calc_row(r)
        rows.append({**r.to_dict(),"Total length (m)":round(total_m,3),"Unit wt (kg/m)":round(weight_per_m(float(r["Dia (mm)"] or 0)),3) if float(r["Dia (mm)"] or 0)>0 else 0,"Total wt (kg)":round(kg,3)})
    result=pd.DataFrame(rows)
    valid=result[(result["Dia (mm)"]>0)&(result["No. of bars"]>0)&(result["Cutting length (mm)"]>0)] if len(result) else result
    c1,c2,c3=st.columns(3)
    c1.metric("Total bars", f"{valid['No. of bars'].sum():,.0f}" if len(valid) else "0")
    c2.metric("Total steel length", f"{valid['Total length (m)'].sum():,.2f} m" if len(valid) else "0.00 m")
    c3.metric("Total steel weight", f"{valid['Total wt (kg)'].sum():,.2f} kg" if len(valid) else "0.00 kg")
    st.subheader("Calculated BBS")
    st.dataframe(result, use_container_width=True, hide_index=True)
    if len(result):
        out=io.BytesIO()
        with pd.ExcelWriter(out,engine="openpyxl") as writer:
            result.to_excel(writer,index=False,sheet_name="BBS")
            pd.DataFrame([{"Total bars":valid["No. of bars"].sum() if len(valid) else 0,"Total length (m)":valid["Total length (m)"].sum() if len(valid) else 0,"Total weight (kg)":valid["Total wt (kg)"].sum() if len(valid) else 0}]).to_excel(writer,index=False,sheet_name="Summary")
        st.download_button("⬇ Download BBS Excel",out.getvalue(),"BBS_Schedule.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",type="primary")
        st.download_button("⬇ Download BBS CSV",result.to_csv(index=False).encode(),"BBS_Schedule.csv","text/csv")
    st.caption("Steel unit weight uses d²/162 kg per metre. Cutting lengths must include the applicable bends, hooks, anchorage, laps and deductions from the project standard/details.")

with tab2:
    st.subheader("DXF drawing inspection")
    if uploaded:
        st.markdown("**Entity count by CAD layer**")
        st.dataframe(pd.DataFrame([{"Layer":k,"Entities":v} for k,v in layers.most_common()]),use_container_width=True,hide_index=True)
        st.markdown("**Extracted drawing annotations**")
        if texts: st.dataframe(pd.DataFrame(texts),use_container_width=True,hide_index=True)
        else: st.info("No TEXT/MTEXT entities found in modelspace.")
        st.markdown("**Geometry length summary by layer**")
        if geom:
            gd=pd.DataFrame(geom)
            summary=gd.groupby("Layer",as_index=False).agg(**{"Entities":("Length (drawing units)","count"),"Total geometry length":("Length (drawing units)","sum")})
            summary["Total geometry length (m)"]=summary["Total geometry length"]*unit_factor/1000
            st.dataframe(summary,use_container_width=True,hide_index=True)
            st.caption("Geometry length is a diagnostic only. It is not automatically treated as reinforcement length or BBS quantity.")
    else:
        st.info("Upload a DXF drawing in the sidebar to inspect its layers, notes and geometry.")

with tab3:
    st.subheader("How this MVP calculates")
    st.markdown("""
- **Number of bars:** enter the bar count shown in the drawing. For regularly spaced bars, a later version can calculate it from clear distribution length and spacing.
- **Cutting length:** enter the verified cutting length in millimetres for each bar mark and shape.
- **Total length:** number of bars × cutting length ÷ 1,000.
- **Unit weight:** diameter² ÷ 162 kg/m.
- **Total weight:** total length × unit weight.

**Required checks before issue:** clear cover, bend and hook allowances, crank lengths, lap lengths, anchorage/development length, shape code, bar direction, layer, and drawing revision.
""")
with tab4:
    st.subheader("Free community tool")
    st.write("Designed as a first working prototype for civil engineering learning and quantity preparation.")
    st.write("No account or payment is required to run this app locally or deploy it on a supported free hosting tier.")
    st.info("Uploaded drawings are processed by the app. Do not upload confidential project drawings to a public deployment unless you have permission and understand the hosting provider's data policy.")
