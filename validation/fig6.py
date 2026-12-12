import json, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
# Plaso psort (dynamic) rows typed "TYPED" for run A08, copied from ~/hva/val/A08.dynamic.csv on hva-lab
plaso=["17:49:00.356780","17:49:06.499408","17:49:21.912674","17:49:31.404447","17:49:38.130460",
       "17:49:45.146464","17:49:55.108700","17:50:06.976007","17:50:18.100855","17:50:23.665783"]
ev=[json.loads(l) for l in open("../analysis/parser_out/A08/timeline.jsonl")]
api=[e for e in ev if e.get("label")=="agent:api-navigation"]
assert len(api)==10
rows=[]
for p,e in zip(plaso,api):
    u=e["url"].replace("http://127.0.0.1:8080","").replace("https://www.google.com","google.com") or "/"
    if len(u)>12: u=u[:11]+"…"
    rows.append([p[3:],e["datetime"][14:26],u,"TYPED (user)","API (agent)"])
fig,ax=plt.subplots(figsize=(3.4,2.05)); ax.axis("off")
cols=["Plaso time","Stored time","URL","Plaso","Parser"]
t=ax.table(cellText=rows,colLabels=cols,loc="center",cellLoc="left",colLoc="left")
t.auto_set_font_size(False); t.auto_set_column_width(list(range(5))); t.set_fontsize(6); t.scale(1,1.25)
for (r,c),cell in t.get_celld().items():
    cell.set_edgecolor("#bbbbbb"); cell.set_linewidth(0.5)
    if r==0: cell.set_text_props(weight="bold"); cell.set_facecolor("#eeeeee")
    elif c==3: cell.get_text().set_color("#b03a2e")
    elif c==4: cell.get_text().set_color("#00785a")
    if r>0 and rows[r-1][0]!=rows[r-1][1] and c in (0,1): cell.set_facecolor("#fdecea")
plt.savefig("fig/fig6_plaso.png",dpi=300,bbox_inches="tight"); print("ok")
