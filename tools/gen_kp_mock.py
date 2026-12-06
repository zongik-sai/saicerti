"""컴활 2급 실기 모의고사 1회(src/content/kp/mock/m1.json + public/data/kp/kp-m1.xlsx) — 실제 시험처럼 한 파일에
기본작업-1·기본작업-2·계산작업·분석작업·기타작업 시트(100점: 10·10·40·20·20). 연습 문제와 다른 지시사항으로 새로 썼다.
tools/gen_kp.py와 같은 방법으로 모범 풀이(openpyxl) → LibreOffice 재계산 → Pyodide로 만점/연습 파일 만점 아님을 확인한다.
실행: python3 tools/gen_kp_mock.py
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_kp as G  # noqa: E402
from openpyxl import Workbook, load_workbook  # noqa: E402
from openpyxl.chart import BarChart, Reference  # noqa: E402
from openpyxl.formatting.rule import FormulaRule  # noqa: E402
from openpyxl.styles import Alignment, Font, PatternFill  # noqa: E402

C = G.C
FILE = 'kp-m1.xlsx'
S1, S2, S3, S4, S5 = '기본작업-1', '기본작업-2', '계산작업', '분석작업', '기타작업'


def build():
    wb = Workbook()
    ws = wb.active
    ws.title = S1
    G.stock_sheet(ws)
    ws = wb.create_sheet(S2)
    G.score_sheet(ws)
    ws = wb.create_sheet(S3)
    G.title(ws, '자격 시험 결과', 'A1')
    G.table(ws, 3, G.EXAM_HEAD + ['결과', '지역 코드', '순위'], [r + [None, None, None] for r in G.EXAM])
    ws['A18'], ws['A19'] = '부산 실기 최고 점수', '필기 평균'
    ws['K3'], ws['K4'] = '지역', '부산'
    G.widths(ws, {'A': 18})
    ws = wb.create_sheet(S4)
    G.region_sheet(ws)
    ws = wb.create_sheet(S5)
    G.chart_sheet(ws)
    return wb


def solve(wb):
    ws = wb[S1]
    ws.merge_cells('A1:G1')
    ws['A1'].font = Font(bold=True, size=15)
    ws['A1'].alignment = Alignment(horizontal='center')
    for c in ws['A3:G3'][0]:
        c.fill = PatternFill('solid', fgColor=G.YELLOW)
    for row in ws['E4:E11']:
        for c in row:
            c.number_format = '#,##0"개"'
    for row in ws['A3:G11']:
        for c in row:
            c.border = G.BOX
    wb[S2].conditional_formatting.add('A4:G15', FormulaRule(formula=['$F4<15'], font=Font(italic=True), fill=PatternFill(bgColor='FF' + G.YELLOW, fill_type='solid')))
    ws = wb[S3]
    for r in range(4, 16):
        ws[f'G{r}'] = f'=IF(F{r}>=160,"합격","")'
        ws[f'H{r}'] = f'=LEFT(C{r},1)&"-"&RIGHT(A{r},3)'
        ws[f'I{r}'] = f'=_xlfn.RANK.EQ(F{r},$F$4:$F$15)'
    ws['D18'] = '=DMAX(A3:F15,5,K3:K4)'
    ws['D19'] = '=ROUND(AVERAGE(D4:D15),1)'
    # 분석작업: 제품 오름차순·같은 제품 안 수량 내림차순, 제품별 금액 평균
    ws = wb[S4]
    order = ['샴푸', '세제', '치약']
    rows = sorted(G.REGION, key=lambda r: (order.index(r[2]), -r[3]))
    for r in range(4, 40):
        for c in range(1, 6):
            ws.cell(row=r, column=c).value = None
    cur = 4
    for g in order:
        start = cur
        for row in [x for x in rows if x[2] == g]:
            for j, v in enumerate(row):
                ws.cell(row=cur, column=1 + j, value=v)
            ws.row_dimensions[cur].outlineLevel = 2
            cur += 1
        ws.cell(row=cur, column=3, value=f'{g} 평균')
        ws.cell(row=cur, column=5, value=f'=SUBTOTAL(1,E{start}:E{cur - 1})')
        ws.row_dimensions[cur].outlineLevel = 1
        cur += 1
    ws.cell(row=cur, column=3, value='전체 평균')
    ws.cell(row=cur, column=5, value=f'=SUBTOTAL(1,E4:E{cur - 1})')
    ws = wb[S5]
    ch = BarChart()
    ch.type, ch.grouping = 'bar', 'clustered'
    ch.title = '2분기 지역별 판매량'
    from openpyxl.chart import Series
    for col in (2, 3, 4):
        s = Series(Reference(ws, min_col=col, min_row=7, max_row=9), title_from_data=False, title=ws.cell(row=3, column=col).value)
        ch.series.append(s)
    ch.set_categories(Reference(ws, min_col=1, min_row=7, max_row=9))
    ch.legend.position = 't'
    ws.add_chart(ch, 'F3')


N = len(G.REGION)
TASKS = [
    '[기본작업-1] (10점) A1:G1은 ‘병합하고 가운데 맞춤’, 글꼴 크기 15, 굵게 / A3:G3은 채우기 ‘표준 색 - 노랑’ / E4:E11은 숫자 뒤에 "개"를 붙이는 사용자 지정 형식(예: 35개) / A3:G11은 ‘모든 테두리’',
    '[기본작업-2] (10점) A4:G15에서 과제가 15 미만인 행 전체에 글꼴 스타일 ‘기울임꼴’, 채우기 ‘표준 색 - 노랑’을 수식 규칙 한 개로 적용',
    '[계산작업] (40점) ① 결과[G4:G15]: 총점이 160 이상이면 "합격", 아니면 빈칸(IF) ② 지역 코드[H4:H15]: 지역의 첫 글자와 수험번호의 마지막 세 글자를 "-"로 이어 "서-001"처럼(LEFT, RIGHT, &) ③ 순위[I4:I15]: 총점이 큰 사람이 1위(RANK.EQ) ④ 부산 응시자의 실기 최고 점수[D18], 조건은 K3:K4(DMAX) ⑤ 필기 평균을 소수 첫째 자리까지 반올림[D19](ROUND, AVERAGE)',
    '[분석작업] (20점) ‘제품’ 오름차순, 같은 제품 안에서는 ‘수량’ 내림차순으로 정렬한 뒤, 제품별 ‘금액’의 평균을 부분합으로 계산',
    '[기타작업] (20점) 4월~6월(A7:D9)의 서울·부산·대구 판매량으로 ‘묶은 가로 막대형’ 차트를 F3 셀 근처에 만들고, 차트 제목 ‘2분기 지역별 판매량’, 범례는 위쪽에 표시',
]
CHECKS = [
    C('merge', '[기본1] A1:G1 병합', 2, sheet=S1, range='A1:G1'), C('font', '[기본1] A1 크기 15·굵게', 2, sheet=S1, range='A1', size=15, bold=True),
    C('fill', '[기본1] A3:G3 노랑', 2, sheet=S1, range='A3:G3', color=G.YELLOW),
    C('numfmt', '[기본1] E4:E11 0"개"', 2, sheet=S1, range='E4:E11', fmt=['0"개"', '0개', '#"개"', 'General"개"', '#,##0"개"']),
    C('border', '[기본1] A3:G11 모든 테두리', 2, sheet=S1, range='A3:G11'),
    C('cf', '[기본2] 수식 =$F4<15', 5, sheet=S2, range='A4:G15', formula=['$F4<15', '15>$F4', '$F4<=14']),
    C('cf', '[기본2] 기울임꼴·노랑', 5, sheet=S2, range='A4:G15', formula=['$F4<15', '15>$F4', '$F4<=14'], font={'italic': True}, fill=G.YELLOW),
    C('value', '[계산①] 결과', 6, sheet=S3, range='G4:G15', expected='auto'), C('formula', '[계산①] IF', 2, sheet=S3, range='G4:G15', funcs=['IF']),
    C('value', '[계산②] 지역 코드', 6, sheet=S3, range='H4:H15', expected='auto'), C('formula', '[계산②] LEFT·RIGHT', 2, sheet=S3, range='H4:H15', funcs=['LEFT', 'RIGHT']),
    C('value', '[계산③] 순위', 6, sheet=S3, range='I4:I15', expected='auto'), C('formula', '[계산③] RANK.EQ', 2, sheet=S3, range='I4:I15', funcs=['RANK.EQ']),
    C('value', '[계산④] 부산 실기 최고', 6, sheet=S3, range='D18', expected='auto'), C('formula', '[계산④] DMAX', 2, sheet=S3, range='D18', funcs=['DMAX']),
    C('value', '[계산⑤] 필기 평균', 6, sheet=S3, range='D19', expected='auto'), C('formula', '[계산⑤] ROUND·AVERAGE', 2, sheet=S3, range='D19', funcs=['ROUND', 'AVERAGE']),
    C('value', '[분석] 정렬·평균 행의 금액', 8, sheet=S4, range=f'E4:E{4 + N + 3}', expected='auto'),
    C('formulaAny', '[분석] 부분합 평균(SUBTOTAL 1)', 8, sheet=S4, range=f'A4:E{6 + N + 3}', contains='SUBTOTAL(1,', min=4),
    C('outline', '[분석] 부분합 윤곽', 4, sheet=S4, level=1),
    C('chart', '[기타] 묶은 가로 막대형', 6, sheet=S5, kind='barChart', barDir='bar', grouping='clustered'),
    C('chart', '[기타] 4~6월 세 계열', 4, sheet=S5, kind='barChart', series=3, refs=['B7:B9', 'C7:C9', 'D7:D9']),
    C('chart', '[기타] 차트 제목', 5, sheet=S5, title='2분기 지역별 판매량'),
    C('chart', '[기타] 범례 위쪽', 5, sheet=S5, legend='t'),
]
SOLUTION = '\n'.join([
    '[기본작업-1] A1:G1 → 병합하고 가운데 맞춤·크기 15·굵게, A3:G3 → 채우기 노랑, E4:E11 → Ctrl+1 → 사용자 지정 `0"개"`, A3:G11 → 모든 테두리',
    '[기본작업-2] A4:G15 → 조건부 서식 → 새 규칙 → 수식 `=$F4<15` → 서식: 기울임꼴, 채우기 노랑',
    '[계산작업] G4 `=IF(F4>=160,"합격","")`, H4 `=LEFT(C4,1)&"-"&RIGHT(A4,3)`, I4 `=RANK.EQ(F4,$F$4:$F$15)` → 15행까지, D18 `=DMAX(A3:F15,5,K3:K4)`, D19 `=ROUND(AVERAGE(D4:D15),1)`',
    '[분석작업] 데이터 → 정렬: 제품(오름차순), 수량(내림차순) → 데이터 → 부분합: 그룹 ‘제품’, 함수 ‘평균’, 계산 항목 ‘금액’',
    '[기타작업] A7:D9 선택(제목 행이 필요하면 A3:D3과 함께 Ctrl로 선택) → 삽입 → 묶은 가로 막대형 → 제목 입력 → 차트 요소 → 범례 → 위쪽',
])


def main():
    path = os.path.join(G.DATA, FILE)
    wb = build()
    wb.save(path)
    G.stabilize(path)
    ref = os.path.join(G.REF, 'kp-m1.xlsx')
    os.makedirs(os.path.join(G.REF, 'calc'), exist_ok=True)
    wb2 = load_workbook(path)
    solve(wb2)
    wb2.save(ref)
    subprocess.run(['soffice', '--headless', '--calc', '--convert-to', 'xlsx', '--outdir', os.path.join(G.REF, 'calc'), ref], check=True, capture_output=True, timeout=300)
    checks = G.fill_auto(CHECKS, os.path.join(G.REF, 'calc', 'kp-m1.xlsx'))
    assert sum(c['points'] for c in checks) == 100, sum(c['points'] for c in checks)
    jobs = [dict(checks=checks, file=ref, values=os.path.join(G.REF, 'calc', 'kp-m1.xlsx')), dict(checks=checks, file=path)]
    jp = os.path.join(G.REF, 'mock-jobs.json')
    with open(jp, 'w', encoding='utf-8') as fh:
        json.dump(jobs, fh, ensure_ascii=False, default=str)
    res = json.loads(subprocess.run(['node', os.path.join(G.ROOT, 'tools', 'xlsx_runner.mjs'), '--batch', jp], check=True, capture_output=True, text=True, timeout=300).stdout)
    full, blank = res
    if full['score'] != 100:
        raise SystemExit('모범 풀이가 만점이 아님: ' + '; '.join(f"{x['label']}: {x['msg']}" for x in full['results'] if not x['ok']))
    if blank['score'] == 100:
        raise SystemExit('손대지 않은 연습 파일이 만점')
    p = {'id': 'kp-m1-q01', 'version': 1, 'title': '실기 모의고사(한 파일, 100점)', 'statement': '모의고사 파일을 내려받아 시트마다 아래 지시사항대로 작업하고 저장한 뒤 올리십시오. 실제 2급 실기처럼 기본작업 20점·계산작업 40점·분석작업 20점·기타작업 20점이고 70점 이상이면 합격 수준입니다.',
         'params': [], 'returns': [], 'funcName': '', 'argNames': [], 'examples': [], 'code': '', 'tests': [], 'steps': [], 'kind': 'xlsx',
         'xlsx': {'file': FILE, 'tasks': TASKS, 'checks': checks}, 'solution': SOLUTION,
         'explain': '시험에서는 시트마다 배점이 정해져 있고, 계산작업은 지시한 함수를 써야 점수를 받아요. 결과 화면의 점수(%)가 100점 만점 점수예요.'}
    out = os.path.join(G.ROOT, 'src', 'content', 'kp', 'mock', 'm1.json')
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump({'course': 'kp2', 'mock': 1, 'items': [{'type': 0, 'typeTitle': '실기 종합(한 파일)', 'kind': 'xlsx', 'problem': p}]}, fh, ensure_ascii=False, indent=2, default=str)
        fh.write('\n')
    print(f'✓ 컴활 2급 실기 모의고사 1회 → {os.path.relpath(out, G.ROOT)}, public/data/kp/{FILE} (모범 풀이 100점 · 빈 파일 {blank["score"]}점)')


if __name__ == '__main__':
    main()
