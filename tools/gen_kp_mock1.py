"""컴활 1급 실기(스프레드시트 실무) 모의고사 1회(src/content/kp/mock1/m1.json + public/data/kp/kp-m2.xlsx) — 한 파일 100점:
기본작업 15(고급 필터·조건부 서식·시트 보호) · 계산작업 30(5문항) · 분석작업 20(중첩 부분합·데이터 표) · 기타작업 35(혼합 차트·매크로).
매크로가 있어 .xlsm으로 저장해 올린다. 매크로·데이터 표 확인은 모범 풀이(openpyxl)로 만들 수 없어 만점 확인에서 뺀다(미검증).
데이터베이스 실무(액세스)는 파일로 채점할 수 없어 모의고사에 넣지 않았다.
실행: python3 tools/gen_kp_mock1.py
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gen_kp as G  # noqa: E402
from openpyxl import Workbook, load_workbook  # noqa: E402
from openpyxl.chart import BarChart, LineChart, Reference  # noqa: E402
from openpyxl.formatting.rule import FormulaRule  # noqa: E402
from openpyxl.styles import Font, PatternFill, Protection  # noqa: E402
from openpyxl.worksheet.formula import ArrayFormula  # noqa: E402

C = G.C
FILE = 'kp-m2.xlsx'
B1, B2, B3, CA, A1, A2, E1, E2 = '기본작업-1', '기본작업-2', '기본작업-3', '계산작업', '분석작업-1', '분석작업-2', '기타작업-1', '기타작업-2'
ADV = [r for r in G.BOOK if r[2] == '과학' or r[4] >= 40]


def build():
    wb = Workbook()
    ws = wb.active
    ws.title = B1
    G.book_sheet(ws)
    G.score_sheet(wb.create_sheet(B2))
    G.stock_page(wb.create_sheet(B3))
    ws = wb.create_sheet(CA)
    G.title(ws, '직원 급여 현황', 'A1')
    G.table(ws, 3, G.STAFF_HEAD + ['총급여', '직급코드'], [r + [None, None] for r in G.STAFF])
    G.table(ws, 3, ['부서', '평균 수당'], [['개발', None], ['영업', None], ['인사', None]], left=10)
    ws['J9'], ws['J10'] = '여자 대리 수', '최고 기본급 직원'
    G.widths(ws, {'E': 12, 'G': 12, 'J': 16, 'K': 12})
    G.region_sheet(wb.create_sheet(A1))
    G.table_sheet(wb.create_sheet(A2))
    G.chart_sheet(wb.create_sheet(E1))
    G.macro_sheet(wb.create_sheet(E2))
    return wb


def solve(wb):
    ws = wb[B1]
    ws['A22'], ws['B22'], ws['A23'], ws['B24'] = '분류', '대여횟수', '과학', '>=40'
    for j, h in enumerate(G.BOOK_HEAD):
        ws.cell(row=26, column=1 + j, value=h)
    for i, r in enumerate(ADV):
        for j, v in enumerate(r):
            ws.cell(row=27 + i, column=1 + j, value=v)
    wb[B2].conditional_formatting.add('A4:G15', FormulaRule(formula=['AND($D4>=80,$E4>=80)'], font=Font(bold=True), fill=PatternFill(bgColor='FF' + G.YELLOW, fill_type='solid')))
    ws = wb[B3]
    for row in ws['E4:E11']:
        for c in row:
            c.protection = Protection(locked=False)
    for row in ws['G4:G11']:
        for c in row:
            c.protection = Protection(locked=True, hidden=True)
    ws.protection.sheet = True
    ws = wb[CA]
    for r in range(4, 16):
        ws[f'G{r}'] = f'=ROUNDDOWN(E{r}*1.1+F{r},-4)'
        ws[f'H{r}'] = f'=_xlfn.SWITCH(D{r},"사원","A","대리","B","과장","C")'
    for r in range(4, 7):
        ws[f'K{r}'] = ArrayFormula(f'K{r}', f'=AVERAGE(IF($C$4:$C$15=J{r},$F$4:$F$15))')
    ws['K9'] = '=SUMPRODUCT(($B$4:$B$15="여")*($D$4:$D$15="대리"))'
    ws['K10'] = '=INDEX(A4:A15,MATCH(MAX(E4:E15),E4:E15,0))'
    G.subtotal_layout(wb[A1], avg=True)
    ws = wb[A2]
    for r in range(12, 17):
        ws[f'B{r}'] = f'=$B$3*A{r}-$B$5-$B$6*A{r}'
    ws = wb[E1]
    bar = BarChart()
    bar.type, bar.grouping = 'col', 'clustered'
    bar.title = '상반기 판매량'
    bar.add_data(Reference(ws, min_col=2, max_col=3, min_row=3, max_row=9), titles_from_data=True)
    bar.set_categories(Reference(ws, min_col=1, min_row=4, max_row=9))
    line = LineChart()
    line.add_data(Reference(ws, min_col=4, min_row=3, max_row=9), titles_from_data=True)
    line.y_axis.axId = 200
    line.y_axis.crosses = 'max'
    bar += line
    ws.add_chart(bar, 'F3')


N = len(G.REGION)
TASKS = [
    '[기본작업-1] (5점) 분류가 ‘과학’이거나 대여횟수가 40 이상인 행을 고급 필터로 추출하시오. 조건은 A22 셀부터, 결과는 A26 셀부터 표시하시오.',
    '[기본작업-2] (5점) A4:G15에서 중간과 기말이 모두 80 이상인 행 전체에 글꼴 ‘굵게’, 채우기 ‘표준 색 - 노랑’을 AND 함수를 쓴 수식 규칙 한 개로 적용하시오.',
    '[기본작업-3] (5점) 수량[E4:E11]만 고칠 수 있게 잠금을 해제하고, 금액[G4:G11]은 수식을 숨긴 뒤 시트를 보호하시오(암호 없음).',
    '[계산작업] (30점) ① 총급여[G4:G15]: 기본급×1.1+수당을 만 원 단위 미만은 버려서(ROUNDDOWN) ② 직급코드[H4:H15]: 사원 "A", 대리 "B", 과장 "C"(SWITCH) ③ 평균 수당[K4:K6]: 부서별 수당 평균(AVERAGE, IF를 쓴 배열 수식) ④ 여자 대리 수[K9](SUMPRODUCT) ⑤ 기본급이 가장 많은 직원의 이름[K10](INDEX, MATCH, MAX)',
    '[분석작업-1] (10점) ‘지역’ 오름차순·같은 지역 안 ‘금액’ 내림차순으로 정렬하고, 지역별 ‘금액’ 합계를 구한 뒤 지역별 ‘수량’ 평균을 겹쳐 넣으시오(새로운 값으로 대치 해제).',
    '[분석작업-2] (10점) 판매 수량[B4]이 A12:A16의 값일 때의 이익[B7]을 B12:B16에 데이터 표로 구하시오.',
    '[기타작업-1] (15점) A3:D9로 ‘묶은 세로 막대형’ 차트를 만들고 제목을 ‘상반기 판매량’으로, ‘대구’ 계열은 ‘꺾은선형’으로 바꿔 보조 세로 축에 표시하시오.',
    '[기타작업-2] (20점) E4:E9에 월별 합계(SUM)를 구하는 매크로 ‘합계’와, E4:E9에 사용자 지정 형식 `#,##0"개"`를 적용하는 매크로 ‘서식’을 만들고, 텍스트가 같은 단추(양식 컨트롤) 두 개에 각각 연결한 뒤 실행하시오. 파일은 .xlsm으로 저장하시오.',
]
CF = ['AND($D4>=80,$E4>=80)', 'AND($E4>=80,$D4>=80)', 'AND($D4>79,$E4>79)']
CHECKS = [
    C('value', '[기본1] 조건 범위', 2, sheet=B1, range='A22:B24', expected=[['분류', '대여횟수'], ['과학', ''], ['', '>=40']],
      alts=[[['분류', '대여횟수'], ['', '>=40'], ['과학', '']], [['대여횟수', '분류'], ['', '과학'], ['>=40', '']], [['대여횟수', '분류'], ['>=40', ''], ['', '과학']]]),
    C('value', '[기본1] 추출 결과', 3, sheet=B1, range=f'A26:F{26 + len(ADV)}', expected='auto'),
    C('cf', '[기본2] 수식 =AND($D4>=80,$E4>=80)', 3, sheet=B2, range='A4:G15', formula=CF),
    C('cf', '[기본2] 굵게·노랑', 2, sheet=B2, range='A4:G15', formula=CF, font={'bold': True}, fill=G.YELLOW),
    C('cellprot', '[기본3] E4:E11 잠금 해제', 2, sheet=B3, range='E4:E11', locked=False),
    C('cellprot', '[기본3] G4:G11 숨김', 1, sheet=B3, range='G4:G11', hidden=True),
    C('protect', '[기본3] 시트 보호', 2, sheet=B3),
    C('value', '[계산①] 총급여', 4, sheet=CA, range='G4:G15', expected='auto'), C('formula', '[계산①] ROUNDDOWN', 2, sheet=CA, range='G4:G15', funcs=['ROUNDDOWN']),
    C('value', '[계산②] 직급코드', 4, sheet=CA, range='H4:H15', expected='auto'), C('formula', '[계산②] SWITCH', 2, sheet=CA, range='H4:H15', funcs=['SWITCH']),
    C('value', '[계산③] 평균 수당', 3, sheet=CA, range='K4:K6', expected='auto', tol=0.5), C('array', '[계산③] 배열 수식', 2, sheet=CA, range='K4:K6'), C('formula', '[계산③] AVERAGE·IF', 1, sheet=CA, range='K4:K6', funcs=['AVERAGE', 'IF']),
    C('value', '[계산④] 여자 대리 수', 4, sheet=CA, range='K9', expected='auto'), C('formula', '[계산④] SUMPRODUCT', 2, sheet=CA, range='K9', funcs=['SUMPRODUCT']),
    C('value', '[계산⑤] 최고 기본급 직원', 4, sheet=CA, range='K10', expected='auto'), C('formula', '[계산⑤] INDEX·MATCH·MAX', 2, sheet=CA, range='K10', funcs=['INDEX', 'MATCH', 'MAX']),
    C('formulaAny', '[분석1] 금액 합계(SUBTOTAL 9)', 3, sheet=A1, range=f'A4:E{4 + N + 8}', contains='SUBTOTAL(9,', min=4),
    C('formulaAny', '[분석1] 수량 평균(SUBTOTAL 1)', 3, sheet=A1, range=f'A4:E{4 + N + 8}', contains='SUBTOTAL(1,', min=4),
    C('outline', '[분석1] 두 단계 윤곽', 4, sheet=A1, level=2),
    C('value', '[분석2] 수량별 이익', 6, sheet=A2, range='B12:B16', expected='auto'),
    C('datatable', '[분석2] 데이터 표(열 입력 셀 B4)', 4, sheet=A2, range='B12:B16', r1='B4'),
    C('chart', '[기타1] 막대+꺾은선 혼합', 5, sheet=E1, combo=['barChart', 'lineChart']),
    C('chart', '[기타1] 보조 세로 축', 5, sheet=E1, secondary=True),
    C('chart', '[기타1] 차트 제목', 5, sheet=E1, title='상반기 판매량'),
    C('macro', '[기타2] 매크로 파일(.xlsm)', 2),
    C('macro', '[기타2] ‘합계’ 단추·매크로', 4, button='합계', name='합계'),
    C('macro', '[기타2] ‘서식’ 단추·매크로', 4, button='서식', name='서식'),
    C('value', '[기타2] 합계 결과', 4, sheet=E2, range='E4:E9', expected=G.MAC_SUM), C('formula', '[기타2] SUM 수식', 2, sheet=E2, range='E4:E9', funcs=['SUM']),
    C('numfmt', '[기타2] E4:E9 #,##0"개"', 4, sheet=E2, range='E4:E9', fmt=['#,##0"개"', '#,##0개']),
]
SKIP = ('macro', 'datatable')  # 모범 풀이로 만들 수 없는 확인(미검증)
SKIP_LABELS = ('[기타2] 합계 결과', '[기타2] SUM 수식', '[기타2] E4:E9 #,##0"개"')
SOLUTION = '\n'.join([
    '[기본작업-1] A22 분류, B22 대여횟수, A23 과학, B24 >=40(다른 행 = 또는) → 데이터 → 고급 → 다른 장소에 복사, 목록 A3:F19, 조건 A22:B24, 복사 위치 A26',
    '[기본작업-2] A4:G15 → 조건부 서식 → 수식 `=AND($D4>=80,$E4>=80)` → 굵게, 채우기 노랑',
    '[기본작업-3] E4:E11 → Ctrl+1 → 보호 → 잠금 해제, G4:G11 → 숨김 체크 → 검토 → 시트 보호',
    '[계산작업] G4 `=ROUNDDOWN(E4*1.1+F4,-4)`, H4 `=SWITCH(D4,"사원","A","대리","B","과장","C")`, K4 `=AVERAGE(IF($C$4:$C$15=J4,$F$4:$F$15))` Ctrl+Shift+Enter, K9 `=SUMPRODUCT(($B$4:$B$15="여")*($D$4:$D$15="대리"))`, K10 `=INDEX(A4:A15,MATCH(MAX(E4:E15),E4:E15,0))`',
    '[분석작업-1] 정렬(지역↑, 금액↓) → 부분합(지역, 합계, 금액) → 부분합(지역, 평균, 수량, 새로운 값으로 대치 해제)',
    '[분석작업-2] A11:B16 선택 → 가상 분석 → 데이터 표 → 열 입력 셀 B4',
    '[기타작업-1] A3:D9 → 묶은 세로 막대형 → 제목 → 차트 종류 변경 → 혼합 → 대구: 꺾은선형, 보조 축',
    '[기타작업-2] 매크로 기록 ‘합계’(E4:E9에 `=SUM(B4:D4)` 입력 후 Ctrl+Enter), ‘서식’(E4:E9 → 사용자 지정 `#,##0"개"`) → 단추 두 개 연결 → 실행 → .xlsm으로 저장',
])


def main():
    path = os.path.join(G.DATA, FILE)
    wb = build()
    wb.save(path)
    G.stabilize(path)
    ref = os.path.join(G.REF, 'kp-m2.xlsx')
    os.makedirs(os.path.join(G.REF, 'calc'), exist_ok=True)
    wb2 = load_workbook(path)
    solve(wb2)
    wb2.save(ref)
    subprocess.run(['soffice', '--headless', '--calc', '--convert-to', 'xlsx', '--outdir', os.path.join(G.REF, 'calc'), ref], check=True, capture_output=True, timeout=300)
    checks = G.fill_auto(CHECKS, os.path.join(G.REF, 'calc', 'kp-m2.xlsx'))
    assert sum(c['points'] for c in checks) == 100, sum(c['points'] for c in checks)
    jobs = [dict(checks=checks, file=ref, values=os.path.join(G.REF, 'calc', 'kp-m2.xlsx')), dict(checks=checks, file=path)]
    jp = os.path.join(G.REF, 'mock1-jobs.json')
    with open(jp, 'w', encoding='utf-8') as fh:
        json.dump(jobs, fh, ensure_ascii=False, default=str)
    full, blank = json.loads(subprocess.run(['node', os.path.join(G.ROOT, 'tools', 'xlsx_runner.mjs'), '--batch', jp], check=True, capture_output=True, text=True, timeout=300).stdout)
    miss = [x for x, c in zip(full['results'], checks) if not x['ok'] and c['t'] not in SKIP and c['label'] not in SKIP_LABELS]
    if miss:
        raise SystemExit('모범 풀이가 만점이 아님: ' + '; '.join(f"{x['label']}: {x['msg']}" for x in miss))
    if blank['score'] >= 70:
        raise SystemExit(f'손대지 않은 연습 파일이 {blank["score"]}점')
    skipped = sum(c['points'] for c in checks if c['t'] in SKIP or c['label'] in SKIP_LABELS)
    p = {'id': 'kp-m2-q01', 'version': 1, 'title': '1급 실기 모의고사(스프레드시트, 100점)', 'statement': '모의고사 파일을 내려받아 시트마다 아래 지시사항대로 작업하고 ‘Excel 매크로 사용 통합 문서(*.xlsm)’로 저장한 뒤 올리십시오. 실제 1급 실기의 스프레드시트 실무처럼 기본작업 15점·계산작업 30점·분석작업 20점·기타작업 35점입니다(데이터베이스 실무는 액세스 객관식 단원에서 연습).',
         'params': [], 'returns': [], 'funcName': '', 'argNames': [], 'examples': [], 'code': '', 'tests': [], 'steps': [], 'kind': 'xlsx',
         'xlsx': {'file': FILE, 'tasks': TASKS, 'checks': checks, 'macro': True}, 'solution': SOLUTION,
         'explain': '1급 계산작업은 배열 수식·중첩 함수가 많고, 기타작업은 매크로를 만든 뒤 실행까지 해야 결과 점수를 받아요.'}
    out = os.path.join(G.ROOT, 'src', 'content', 'kp', 'mock1', 'm1.json')
    with open(out, 'w', encoding='utf-8') as fh:
        json.dump({'course': 'kp1', 'mock': 1, 'items': [{'type': 0, 'typeTitle': '실기 종합(한 파일)', 'kind': 'xlsx', 'problem': p}]}, fh, ensure_ascii=False, indent=2, default=str)
        fh.write('\n')
    print(f'✓ 컴활 1급 실기 모의고사 1회 → {os.path.relpath(out, G.ROOT)}, public/data/kp/{FILE} (모범 풀이: 확인 가능한 {100 - skipped}점 모두 맞음, 매크로·데이터 표 {skipped}점은 미검증 · 빈 파일 {blank["score"]}점)')


if __name__ == '__main__':
    main()
