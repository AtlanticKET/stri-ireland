import re, pandas as pd, geopandas as gpd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patches as mpatches

CTY = {"01":"Carlow","02":"Dublin City","03":"DLR","04":"Fingal","05":"South Dublin","06":"Kildare",
"07":"Kilkenny","08":"Laois","09":"Longford","10":"Louth","11":"Meath","12":"Offaly","13":"Westmeath",
"14":"Wexford","15":"Wicklow","16":"Clare","17":"Cork City","18":"Cork County","19":"Kerry",
"20":"Limerick City","21":"Limerick County","22":"Tipperary NR","23":"Tipperary SR","24":"Waterford City",
"25":"Waterford County","26":"Galway City","27":"Galway County","28":"Leitrim","29":"Mayo",
"30":"Roscommon","31":"Sligo","32":"Cavan","33":"Donegal","34":"Monaghan"}

df = pd.read_csv("outputs/stri_ed.csv")
core = ["dom_connectivity","dom_demographic_capability","dom_affordability_deprivation"]
df["binding"] = df[core].idxmin(axis=1).str.replace("dom_","")
df["priority"] = df["priority"].astype(str)=="True"

geo = gpd.read_file("data/cso_ed_2022.geojson")
gcol = next(c for c in geo.columns if geo[c].astype(str).str.match(r"^[0-9a-f]{8}-",case=False).mean()>0.9)
ccol = next(c for c in geo.columns if re.search("county",c,re.I))
geo["gid"]=geo[gcol].astype(str).str.lower(); df["gid"]=df["ed_id"].astype(str).str.lower()
df = df.merge(geo[["gid",ccol]].drop_duplicates("gid"),on="gid",how="left")
df["county"] = df[ccol].astype(str).str.zfill(2).map(CTY)

with open("outputs/INTERPRET.md","w") as f:
    f.write("# STRI interpretation\n\n## Binding constraint (excl. remoteness proxy), % of EDs by class\n")
    f.write((100*pd.crosstab(df["typology"],df["binding"],normalize="index")).round(0).to_markdown()+"\n\n")
    cs = df.groupby("county").agg(n=("stri","size"),mean_stri=("stri","mean"),
        pct_ineq_risk=("typology",lambda s:100*(s=="Inequality-deepening risk").mean()),
        n_priority=("priority","sum")).round(1).sort_values("pct_ineq_risk",ascending=False)
    f.write("## County league table\n"+cs.to_markdown()+"\n\n")
    cols=["ed_name","county","stri","need","hp_index_2022","binding"]
    f.write("## Top 25 priority EDs\n"+df[df["priority"]].sort_values("stri").head(25)[cols].to_markdown(index=False)+"\n")

g = geo.merge(df,on="gid",how="left")
pal={"connectivity":"#1f78b4","demographic_capability":"#e31a1c","affordability_deprivation":"#6a3d9a"}
fig,ax=plt.subplots(figsize=(8.5,10)); ax.set_axis_off()
ax.set_title("Binding constraint per ED (Feasible EDs greyed; remoteness excluded)")
col=g["binding"].map(pal); col[g["typology"]=="Feasible"]="#d9d9d9"
g.plot(color=col,linewidth=0.05,edgecolor="white",ax=ax)
ax.legend(handles=[mpatches.Patch(color=v,label=k) for k,v in pal.items()],loc="lower right",fontsize=8)
fig.savefig("outputs/map_drivers.png",dpi=160,bbox_inches="tight")
print("Done")
