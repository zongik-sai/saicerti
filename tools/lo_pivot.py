# 컴활 실기 검수용: LibreOffice(UNO)로 연습 파일에 피벗 테이블(DataPilot)을 만들어 xlsx로 저장한다(tools/gen_kp.py가 부름).
# openpyxl은 피벗 테이블을 만들 수 없어, 피벗 문제의 모범 풀이는 이것으로 만든다(엑셀과 같은 OOXML pivotTable 부품).
# 사용: python3 tools/lo_pivot.py <연습.xlsx> <출력.xlsx> <행 필드,…> <열 필드,…> <값 필드:sum|average;…> <위치 H3> [필터 필드,…]
import subprocess, time, sys, os, uno
from com.sun.star.beans import PropertyValue
from com.sun.star.table import CellAddress, CellRangeAddress
src, out, rows, cols, data, at, pages = sys.argv[1], sys.argv[2], sys.argv[3].split(',') if sys.argv[3] else [], sys.argv[4].split(',') if sys.argv[4] else [], sys.argv[5], sys.argv[6], sys.argv[7].split(',') if len(sys.argv) > 7 and sys.argv[7] else []
import tempfile
prof = tempfile.mkdtemp(prefix='lo_pivot_')
port = 2100 + os.getpid() % 500
p = subprocess.Popen(['soffice', '-env:UserInstallation=file://' + prof, '--headless', '--invisible', '--norestore', f'--accept=socket,host=localhost,port={port};urp;'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ctx = None
for _ in range(40):
    try:
        local = uno.getComponentContext()
        resolver = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)
        ctx = resolver.resolve(f'uno:socket,host=localhost,port={port};urp;StarOffice.ComponentContext')
        break
    except Exception:
        time.sleep(0.5)
smgr = ctx.ServiceManager
desktop = smgr.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
def pv(n, v):
    x = PropertyValue(); x.Name = n; x.Value = v; return x
doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(os.path.abspath(src)), '_blank', 0, (pv('Hidden', True),))
sh = doc.Sheets.getByIndex(0)
dp = sh.getDataPilotTables()
desc = dp.createDataPilotDescriptor()
r = CellRangeAddress(); r.Sheet = 0; r.StartColumn = 0; r.StartRow = 2; r.EndColumn = 5; r.EndRow = 14  # A3:F15
desc.setSourceRange(r)
from com.sun.star.sheet.DataPilotFieldOrientation import ROW, COLUMN, DATA, PAGE
from com.sun.star.sheet.GeneralFunction import SUM, AVERAGE
fields = desc.getDataPilotFields()
names = [fields.getByIndex(i).Name for i in range(fields.Count)]
def f(n): return fields.getByIndex(names.index(n))
for n in rows: f(n).Orientation = ROW
for n in cols: f(n).Orientation = COLUMN
for n in pages: f(n).Orientation = PAGE
for item in data.split(';'):
    n, fn = item.split(':')
    fld = f(n)
    fld.Orientation = DATA
    fld.Function = SUM if fn == 'sum' else AVERAGE
a = CellAddress(); a.Sheet = 0
col = ord(at[0]) - 65; row = int(at[1:]) - 1
a.Column = col; a.Row = row
dp.insertNewByName('P1', a, desc)
doc.storeToURL(uno.systemPathToFileUrl(os.path.abspath(out)), (pv('FilterName', 'Calc MS Excel 2007 XML'),))
doc.close(True)
try:
    desktop.terminate()
except Exception:
    pass
try:
    p.wait(timeout=20)
except Exception:
    p.kill()
import shutil
shutil.rmtree(prof, ignore_errors=True)
