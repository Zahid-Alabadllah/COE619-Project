"""Add source notes to the deck's existing embedded chart workbooks."""
import io,sys,zipfile
from openpyxl import load_workbook
from openpyxl.styles import Font,Alignment
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);assert not out.exists()
notes={
'ppt/slides/charts/embeddings/package.xlsx':'COE619 rnd_lad_stable_recheck/results.json and rnd_lad_stable_fixed_days/results.json. Fixed groups of four VMs, CPU mean absolute error in percentage points, 1-3 September2013. Numerical-repair rechecks.',
'ppt/slides/charts/embeddings/package2.xlsx':'COE619 step_selection_validation/summary.json. Energy kWh over86400s, LR rows for current/decline selection, days20110420 and20110409. Reused development cases.'}
with zipfile.ZipFile(p) as src,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as dst:
 for item in src.infolist():
  content=src.read(item.filename)
  if item.filename in notes:
   wb=load_workbook(io.BytesIO(content));ws=wb.active;row=ws.max_row+3
   ws.cell(row,1,'Source');ws.cell(row+1,1,notes[item.filename]);ws.cell(row+1,1).alignment=Alignment(wrap_text=True)
   for cells in ws:
    for c in cells:c.font=Font(name='Arial',size=11)
   for col in ['A','B','C','D']:ws.column_dimensions[col].width=29
   ws.row_dimensions[row+1].height=100
   buf=io.BytesIO();wb.save(buf);content=buf.getvalue()
  dst.writestr(item,content)
print('Added source notes to two existing native chart workbooks')
