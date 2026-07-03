"""Maps: STRI choropleth, typology (4-class), bivariate readiness x need 3x3,
LISA clusters, plus a folium interactive map."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

BIV = {  # readiness (rows: low->high) x need (cols: low->high), Teuling-style
    ("low","low"):"#e8e8e8", ("low","mid"):"#dfb0d6", ("low","high"):"#be64ac",
    ("mid","low"):"#ace4e4", ("mid","mid"):"#a5add3", ("mid","high"):"#8c62aa",
    ("high","low"):"#5ac8c8", ("high","mid"):"#5698b9", ("high","high"):"#3b4994",
}

def _base(gdf, title):
    f, ax = plt.subplots(figsize=(8.5, 10))
    ax.set_axis_off(); ax.set_title(title, fontsize=13)
    return f, ax

def choropleth(gdf, col, title, path, cmap="RdYlGn", vmin=None, vmax=None):
    f, ax = _base(gdf, title)
    gdf.plot(column=col, cmap=cmap, vmin=vmin, vmax=vmax, linewidth=0.1,
             edgecolor="white", legend=True, ax=ax,
             legend_kwds={"shrink": 0.5}, missing_kwds={"color": "#cccccc"})
    f.savefig(path, dpi=160, bbox_inches="tight"); plt.close(f)

def typology_map(gdf, cfg, path):
    colors = {c["name"]: c["color"] for c in cfg["typology"]["classes"]}
    f, ax = _base(gdf, "Virtual care typology — ready / support-dependent / equity-priority")
    gdf.plot(color=gdf["typology"].map(colors), linewidth=0.1, edgecolor="white", ax=ax)
    if "priority" in gdf and gdf["priority"].any():
        gdf[gdf["priority"]].plot(facecolor="none", edgecolor="black", linewidth=0.7,
                                  ax=ax, label="priority (also deprived)")
    ax.legend(handles=[mpatches.Patch(color=v, label=k) for k, v in colors.items()] +
              [mpatches.Patch(facecolor="none", edgecolor="black",
                              label="Deprivation-flagged equity-priority & HP < -10")],
              loc="lower right", fontsize=8)
    f.savefig(path, dpi=160, bbox_inches="tight"); plt.close(f)

def bivariate_map(gdf, path):
    f, ax = _base(gdf, "Readiness x Need (tertiles)")
    cols = [BIV[(r, n)] for r, n in zip(gdf["readiness_band"], gdf["need_band"])]
    gdf.plot(color=cols, linewidth=0.1, edgecolor="white", ax=ax)
    # inset legend
    ins = f.add_axes([0.70, 0.14, 0.16, 0.16])
    for i, r in enumerate(["low", "mid", "high"]):
        for j, n in enumerate(["low", "mid", "high"]):
            ins.add_patch(plt.Rectangle((j, i), 1, 1, color=BIV[(r, n)]))
    ins.set_xlim(0, 3); ins.set_ylim(0, 3); ins.set_xticks([]); ins.set_yticks([])
    ins.set_xlabel("need →", fontsize=7); ins.set_ylabel("readiness →", fontsize=7)
    f.savefig(path, dpi=160, bbox_inches="tight"); plt.close(f)

def lisa_map(gdf, path):
    pal = {"High-High": "#d7191c", "Low-Low": "#2c7bb6", "Low-High": "#abd9e9",
           "High-Low": "#fdae61", "ns": "#e6e6e6"}
    f, ax = _base(gdf, "LISA clusters of STRI (Local Moran, p<0.05)")
    gdf.plot(color=gdf["lisa_stri"].map(pal), linewidth=0.1, edgecolor="white", ax=ax)
    ax.legend(handles=[mpatches.Patch(color=v, label=k) for k, v in pal.items()],
              loc="lower right", fontsize=8)
    f.savefig(path, dpi=160, bbox_inches="tight"); plt.close(f)

def interactive(gdf, cfg, path):
    import folium
    g = gdf.to_crs("EPSG:4326")
    colors = {c["name"]: c["color"] for c in cfg["typology"]["classes"]}
    m = folium.Map(location=[g.to_crs("EPSG:2157").centroid.to_crs("EPSG:4326").y.mean(),
                             g.to_crs("EPSG:2157").centroid.to_crs("EPSG:4326").x.mean()], zoom_start=7, tiles="cartodbpositron")
    fields = [c for c in ["ed_name", "stri", "need", "typology", "min_domain",
                          "hp_index_2022"] if c in g.columns]
    folium.GeoJson(
        g[fields + ["geometry"]],
        style_function=lambda ft: {"fillColor": colors.get(ft["properties"]["typology"], "#999"),
                                   "color": "white", "weight": 0.3, "fillOpacity": 0.8},
        tooltip=folium.GeoJsonTooltip(fields=fields),
    ).add_to(m)
    m.save(path)
