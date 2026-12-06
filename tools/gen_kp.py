"""컴활 실기 공통 문제은행(src/content/kp/tNN.json)과 연습 파일(public/data/kp/*.xlsx) 만들기 — 선생님 요청 2026-12-06.

엑셀 작업 문제마다
  1) 연습 파일을 만들고(build) → public/data/kp/<id>.xlsx
  2) 같은 파일에 모범 풀이를 openpyxl로 적용해(solve) → .kp-ref/<id>.xlsx (저장소에 넣지 않음)
  3) LibreOffice로 다시 계산해 값 확인(value)의 expected('auto')를 채우고
  4) 브라우저와 같은 Pyodide + xlsxcheck.py(tools/xlsx_runner.mjs)로 '모범 풀이는 만점, 손대지 않은 연습 파일은 만점 아님'을 확인한다.
피벗 테이블·매크로·시나리오·사용자 정의 함수처럼 openpyxl/LibreOffice로 모범 풀이를 만들 수 없는 확인은 noref로 표시하고
(연습 파일이 만점이 아닌지만 확인) 보고서에 '미검증'으로 남긴다.
액세스(데이터베이스 실무)는 브라우저에서 .accdb를 읽을 수 없어 객관식(설정값·SQL)으로 연습한다.

실행: python3 tools/gen_kp.py   (soffice·node 필요)
"""
import copy
import datetime as dt
import json
import os
import shutil
import subprocess
import sys

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.formula import ArrayFormula

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OUT = os.path.join(ROOT, 'src', 'content', 'kp')
DATA = os.path.join(ROOT, 'public', 'data', 'kp')
REF = os.path.join(ROOT, '.kp-ref')
VER = 1
YELLOW, BLUE, RED = 'FFFF00', '0070C0', 'FF0000'
THIN = Side(style='thin')
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

TASKS = []
UNITS = {}


def unit(n, area, title, intro, skills, concept, table, level=None, kind='xlsx'):
    UNITS[n] = dict(n=n, area=area, title=title, intro=intro, skills=skills, concept=concept, table=table, level=level, kind=kind, probs=[])


def task(n, letter, title, statement, tasks, checks, solution, explain, build=None, solve=None, lv=None, macro=False, noref=False, sheet=None, choice=None, refskip=(), lo_pivot=None):
    """refskip: 모범 풀이(openpyxl)로는 만들 수 없는 확인 종류(예: 데이터 표) — 만점 확인에서 뺀다(미검증)"""
    TASKS.append(dict(n=n, letter=letter, title=title, statement=statement, tasks=tasks, checks=checks, solution=solution, explain=explain,
                      build=build, solve=solve, lv=lv, macro=macro, noref=noref, sheet=sheet, choice=choice, refskip=list(refskip), lo_pivot=lo_pivot))


def C(t, label, points, **kw):
    return dict(t=t, label=label, points=points, **kw)


def table(ws, top, head, rows, left=1, box=True, bold_head=True):
    for j, h in enumerate(head):
        c = ws.cell(row=top, column=left + j, value=h)
        if bold_head:
            c.font = Font(bold=True)
        c.alignment = Alignment(horizontal='center')
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            ws.cell(row=top + 1 + i, column=left + j, value=v)
    if box:
        for r in ws.iter_rows(min_row=top, max_row=top + len(rows), min_col=left, max_col=left + len(head) - 1):
            for c in r:
                c.border = BOX


def title(ws, text, ref):
    ws[ref.split(':')[0]] = text
    ws[ref.split(':')[0]].font = Font(bold=True, size=14)


def widths(ws, ws_w):
    for col, w in ws_w.items():
        ws.column_dimensions[col].width = w


D = dt.date

# ───────────────────────────────────────── 데이터(지어낸 연습용) ─────────────────────────────────────────
STOCK_HEAD = ['상품코드', '상품명', '분류', '입고일', '수량', '단가', '금액']
STOCK = [
    ['A-101', '무선 마우스', '주변기기', D(2027, 3, 2), 35, 18000],
    ['A-102', '기계식 키보드', '주변기기', D(2027, 3, 5), 12, 89000],
    ['B-201', '27인치 모니터', '디스플레이', D(2027, 3, 8), 8, 259000],
    ['B-202', '휴대용 모니터', '디스플레이', D(2027, 3, 15), 6, 189000],
    ['C-301', 'USB 허브', '액세서리', D(2027, 3, 16), 50, 15000],
    ['C-302', '노트북 거치대', '액세서리', D(2027, 3, 22), 27, 32000],
    ['A-103', '웹캠', '주변기기', D(2027, 3, 26), 19, 54000],
    ['C-303', '멀티 충전기', '액세서리', D(2027, 3, 29), 41, 27000],
]
STOCK = [r + [r[4] * r[5]] for r in STOCK]

SCORE_HEAD = ['학번', '이름', '학과', '중간', '기말', '과제', '출석']
SCORE = [
    ['2701', '김하늘', '컴퓨터', 78, 85, 18, 20], ['2702', '이도윤', '경영', 92, 74, 15, 17], ['2703', '박서준', '컴퓨터', 66, 81, 20, 19],
    ['2704', '최지우', '디자인', 88, 90, 17, 20], ['2705', '정민재', '경영', 55, 62, 12, 15], ['2706', '강예린', '컴퓨터', 81, 77, 19, 16],
    ['2707', '조은호', '디자인', 73, 88, 14, 18], ['2708', '윤채원', '컴퓨터', 95, 93, 20, 20], ['2709', '장도현', '경영', 69, 80, 16, 19],
    ['2710', '임수아', '디자인', 84, 71, 18, 17], ['2711', '한지호', '컴퓨터', 58, 79, 13, 18], ['2712', '오유나', '경영', 90, 86, 19, 20],
]

BOOK_HEAD = ['도서코드', '도서명', '분류', '출판연도', '대여횟수', '가격']
BOOK = [
    ['N-01', '바람의 기록', '소설', 2019, 42, 14000], ['S-01', '처음 만나는 통계', '과학', 2021, 18, 22000], ['N-02', '밤의 정원', '소설', 2022, 27, 15500],
    ['H-01', '조선의 하루', '역사', 2018, 33, 18000], ['N-03', '여름 기차', '소설', 2020, 51, 13000], ['S-02', '우주를 여는 열쇠', '과학', 2023, 39, 24000],
    ['H-02', '고대 도시 산책', '역사', 2021, 12, 21000], ['N-04', '파란 우산', '소설', 2017, 30, 12500], ['S-03', '생활 속 화학', '과학', 2019, 25, 19500],
    ['N-05', '겨울 편지', '소설', 2023, 29, 16000], ['H-03', '바다의 길', '역사', 2022, 36, 17500], ['N-06', '작은 섬', '소설', 2021, 47, 14500],
    ['S-04', '코딩하는 생물', '과학', 2020, 31, 23000], ['H-04', '근대 신문 읽기', '역사', 2019, 9, 20000], ['N-07', '오후의 산책', '소설', 2016, 22, 11000],
    ['S-05', '빛과 색의 과학', '과학', 2022, 44, 21500],
]

EMP_HEAD = ['사원번호', '이름', '부서', '상반기', '하반기']
EMP = [
    ['E01', '김민수', '영업', 85, 91], ['E02', '이서연', '기획', 78, 82], ['E03', '박지훈', '영업', 92, 88], ['E04', '최유진', '총무', 66, 74],
    ['E05', '정현우', '기획', 88, 79], ['E06', '강수빈', '영업', 74, 69], ['E07', '조민준', '총무', 81, 86], ['E08', '윤지아', '영업', 95, 97],
    ['E09', '장서윤', '기획', 59, 71], ['E10', '임도현', '총무', 90, 84], ['E11', '한예준', '영업', 80, 83], ['E12', '오하린', '기획', 73, 90],
]

EXAM_HEAD = ['수험번호', '이름', '지역', '필기', '실기', '총점']
EXAM = [
    ['K001', '서지민', '서울', 82, 75], ['K002', '문태오', '부산', 67, 88], ['K003', '배은서', '서울', 91, 93], ['K004', '신우진', '대구', 74, 61],
    ['K005', '권나연', '부산', 88, 79], ['K006', '황준서', '서울', 59, 84], ['K007', '안소율', '대구', 95, 70], ['K008', '송하준', '부산', 71, 92],
    ['K009', '전예나', '서울', 77, 66], ['K010', '홍시우', '대구', 63, 89], ['K011', '유지안', '부산', 86, 95], ['K012', '고은우', '서울', 92, 81],
]
EXAM = [r + [r[3] + r[4]] for r in EXAM]

MEM_HEAD = ['회원번호', '이름', '가입일', '생년월일', '전화번호']
MEM = [
    ['G-2301-M', '나도훈', D(2027, 1, 4), D(1998, 5, 12), '010-2345-6789'], ['S-2302-F', '라지수', D(2027, 1, 9), D(2001, 11, 3), '010-3456-7890'],
    ['G-2303-F', '마은채', D(2027, 2, 14), D(1995, 2, 28), '010-4567-8901'], ['V-2304-M', '바성민', D(2027, 2, 20), D(1989, 7, 19), '010-5678-9012'],
    ['S-2305-M', '사재윤', D(2027, 3, 3), D(2003, 9, 30), '010-6789-0123'], ['G-2306-F', '아수정', D(2027, 3, 18), D(1999, 12, 25), '010-7890-1234'],
    ['V-2307-F', '자하윤', D(2027, 4, 1), D(1992, 4, 6), '010-8901-2345'], ['S-2308-M', '차민혁', D(2027, 4, 11), D(2000, 1, 15), '010-9012-3456'],
]

PROD_HEAD = ['상품코드', '상품명', '단가']
PROD = [['P-10', '텀블러', 12000], ['P-20', '에코백', 8500], ['P-30', '머그컵', 9800], ['P-40', '키링', 4500], ['P-50', '노트', 3200]]
ORDER_HEAD = ['주문번호', '상품코드', '상품명', '수량', '단가', '금액']
ORDER = [['O-01', 'P-30', 6], ['O-02', 'P-10', 12], ['O-03', 'P-50', 40], ['O-04', 'P-20', 3], ['O-05', 'P-40', 25],
         ['O-06', 'P-10', 7], ['O-07', 'P-30', 18], ['O-08', 'P-20', 30], ['O-09', 'P-50', 9], ['O-10', 'P-40', 15]]

SALE_HEAD = ['지점', '담당자', '제품', '수량', '매출']
SALE = [
    ['강남', '김도영', '노트북', 12, 15600000], ['홍대', '이주원', '태블릿', 20, 9800000], ['강남', '박서아', '태블릿', 15, 7350000],
    ['잠실', '최건우', '노트북', 9, 11700000], ['홍대', '정다인', '노트북', 14, 18200000], ['잠실', '강태민', '모니터', 25, 6250000],
    ['강남', '조하율', '모니터', 30, 7500000], ['홍대', '윤서진', '모니터', 18, 4500000], ['잠실', '장예준', '태블릿', 11, 5390000],
    ['강남', '임채아', '노트북', 7, 9100000], ['홍대', '한도윤', '태블릿', 16, 7840000], ['잠실', '오지성', '노트북', 13, 16900000],
]

REGION_HEAD = ['지역', '담당', '제품', '수량', '금액']
REGION = [
    ['중부', '김아인', '세제', 120, 360000], ['남부', '이로운', '샴푸', 80, 400000], ['중부', '박해솔', '샴푸', 95, 475000],
    ['북부', '최다온', '세제', 150, 450000], ['남부', '정이안', '세제', 60, 180000], ['북부', '강보미', '치약', 200, 300000],
    ['중부', '조새봄', '치약', 140, 210000], ['남부', '윤가람', '치약', 170, 255000], ['북부', '장하람', '샴푸', 70, 350000],
    ['중부', '임여름', '세제', 85, 255000], ['남부', '한바다', '샴푸', 110, 550000], ['북부', '오누리', '세제', 90, 270000],
]

PIV_HEAD = ['지점', '분기', '제품', '판매량', '매출', '담당']
PIV = [
    ['강남', '1분기', '노트북', 12, 15600000, '김도영'], ['강남', '2분기', '태블릿', 15, 7350000, '박서아'], ['홍대', '1분기', '태블릿', 20, 9800000, '이주원'],
    ['홍대', '2분기', '노트북', 14, 18200000, '정다인'], ['잠실', '1분기', '모니터', 25, 6250000, '강태민'], ['잠실', '2분기', '노트북', 9, 11700000, '최건우'],
    ['강남', '1분기', '모니터', 30, 7500000, '조하율'], ['홍대', '2분기', '모니터', 18, 4500000, '윤서진'], ['잠실', '1분기', '태블릿', 11, 5390000, '장예준'],
    ['강남', '2분기', '노트북', 7, 9100000, '임채아'], ['홍대', '1분기', '태블릿', 16, 7840000, '한도윤'], ['잠실', '2분기', '노트북', 13, 16900000, '오지성'],
]

CHART_HEAD = ['월', '서울', '부산', '대구']
CHART = [['1월', 120, 95, 70], ['2월', 135, 88, 76], ['3월', 150, 102, 81], ['4월', 142, 110, 90], ['5월', 160, 118, 85], ['6월', 175, 125, 97]]

STAFF_HEAD = ['이름', '성별', '부서', '직급', '기본급', '수당']
STAFF = [
    ['고민서', '여', '개발', '사원', 3200000, 250000], ['남지훈', '남', '영업', '대리', 3800000, 420000], ['도하은', '여', '개발', '대리', 4100000, 300000],
    ['류성호', '남', '인사', '사원', 3000000, 180000], ['문가은', '여', '영업', '사원', 3300000, 390000], ['백준영', '남', '개발', '과장', 5200000, 350000],
    ['서다현', '여', '인사', '대리', 3700000, 220000], ['연우석', '남', '영업', '과장', 5000000, 510000], ['진소희', '여', '개발', '사원', 3150000, 260000],
    ['탁현준', '남', '인사', '과장', 4800000, 280000], ['편지유', '여', '영업', '대리', 3900000, 450000], ['허태윤', '남', '개발', '대리', 4000000, 310000],
]


def stock_sheet(ws):
    title(ws, '상반기 상품 재고 현황', 'A1')
    table(ws, 3, STOCK_HEAD, STOCK, box=False, bold_head=False)
    for r in range(4, 12):
        ws.cell(row=r, column=4).number_format = 'yyyy-mm-dd'
    widths(ws, {'A': 10, 'B': 16, 'C': 12, 'D': 13, 'E': 8, 'F': 12, 'G': 14})


# ───────────────────────────── B1 기본작업 ─────────────────────────────
unit(1, 'B1', '셀 서식과 입력 제한', '병합·글꼴·채우기·테두리·표시 형식(사용자 지정 서식)으로 표를 꾸미고, 데이터 유효성 검사로 입력을 제한하는 기본작업이에요.',
     ['병합하고 가운데 맞춤', '글꼴·채우기 색', '사용자 지정 표시 형식', '테두리·행 높이', '데이터 유효성 검사', '이름 정의·메모(1급)'],
     '셀 서식은 [홈] 탭이나 셀 서식 창(Ctrl+1)에서 바꿔요. 표시 형식은 값은 그대로 두고 보이는 모양만 바꾸고, 사용자 지정 형식에서 #,##0"원"처럼 기호와 글자를 섞어 쓸 수 있어요. 시험에서는 색을 ‘표준 색’에서 고르라고 해요.',
     (['지시', '어디서'], [['병합하고 가운데 맞춤', '홈 → 맞춤 → 병합하고 가운데 맞춤'], ['채우기 색', '홈 → 글꼴 → 채우기 색(표준 색)'], ['사용자 지정 형식', 'Ctrl+1 → 표시 형식 → 사용자 지정'], ['모든 테두리', '홈 → 글꼴 → 테두리']]))


def s_t01a(wb):
    ws = wb.active
    ws.merge_cells('A1:G1')
    ws['A1'].font = Font(bold=True, size=16)
    ws['A1'].alignment = Alignment(horizontal='center')
    for c in ws['A3:G3'][0]:
        c.fill = PatternFill('solid', fgColor=YELLOW)
        c.alignment = Alignment(horizontal='center')
    for row in ws['F4:G11']:
        for c in row:
            c.number_format = '#,##0"원"'
    for row in ws['A3:G11']:
        for c in row:
            c.border = BOX


task(1, 'a', '재고 현황 표 꾸미기', '‘기본작업’ 시트의 재고 현황 표를 다음 지시사항에 따라 꾸미십시오.',
     ['A1:G1 영역은 ‘병합하고 가운데 맞춤’, 글꼴 크기 16, 굵게로 지정하시오.',
      'A3:G3 영역은 채우기 색 ‘표준 색 - 노랑’, 가로 가운데 맞춤으로 지정하시오.',
      'F4:G11 영역에 사용자 지정 표시 형식으로 천 단위 구분 기호와 숫자 뒤에 "원"을 표시하시오. [표시 예: 12000 → 12,000원]',
      'A3:G11 영역에 ‘모든 테두리(田)’를 적용하시오.'],
     [C('merge', 'A1:G1 병합', 3, range='A1:G1'), C('align', 'A1 가운데 맞춤', 2, range='A1', horizontal=['center', 'centerContinuous']),
      C('font', 'A1 글꼴 크기 16·굵게', 3, range='A1', size=16, bold=True),
      C('fill', 'A3:G3 채우기 노랑', 3, range='A3:G3', color=YELLOW), C('align', 'A3:G3 가운데 맞춤', 2, range='A3:G3', horizontal='center'),
      C('numfmt', 'F4:G11 #,##0"원" 형식', 4, range='F4:G11', fmt=['#,##0"원"', '#,##0원']),
      C('border', 'A3:G11 모든 테두리', 3, range='A3:G11')],
     'A1:G1 선택 → 홈 → 병합하고 가운데 맞춤, 글꼴 크기 16, 굵게(Ctrl+B)\nA3:G3 선택 → 채우기 색 ‘표준 색 - 노랑’, 가운데 맞춤\nF4:G11 선택 → Ctrl+1 → 사용자 지정 → 형식에 `#,##0"원"` 입력\nA3:G11 선택 → 테두리 → 모든 테두리',
     '사용자 지정 형식의 `#,##0`은 천 단위 구분 기호, 큰따옴표 안의 글자는 그대로 보여요. 테두리는 ‘모든 테두리’를 고르면 안쪽 선까지 한 번에 그어져요.',
     build=stock_sheet, solve=s_t01a, sheet='기본작업')


def s_t01b(wb):
    ws = wb.active
    for c in ws['A1:G1'][0]:
        c.alignment = Alignment(horizontal='centerContinuous')
    for row in ws['D4:D11']:
        for c in row:
            c.number_format = 'mm"월" dd"일"(aaa)'
    for row in ws['G4:G11']:
        for c in row:
            c.number_format = '#,##0,"천원"'
    wb.defined_names['재고금액'] = DefinedName('재고금액', attr_text="기본작업!$G$4:$G$11")
    ws['B3'].comment = Comment('판매 중인 상품만', '컴활')


task(1, 'b', '날짜·천 단위 형식과 이름 정의', '‘기본작업’ 시트의 재고 현황 표를 다음 지시사항에 따라 꾸미십시오.',
     ['A1:G1 영역은 셀을 병합하지 말고 ‘선택 영역의 가운데로’ 맞추시오.',
      'D4:D11 영역은 사용자 지정 표시 형식으로 월·일과 요일을 표시하시오. [표시 예: 2027-03-02 → 03월 02일(화)]',
      'G4:G11 영역은 사용자 지정 표시 형식으로 천 단위를 생략하고 "천원"을 붙이시오. [표시 예: 630000 → 630천원]',
      'G4:G11 영역의 이름을 ‘재고금액’으로 정의하시오.',
      'B3 셀에 ‘판매 중인 상품만’이라는 메모를 삽입하시오.'],
     [C('align', 'A1:G1 선택 영역의 가운데로', 4, range='A1:G1', horizontal='centerContinuous'),
      C('numfmt', 'D4:D11 mm"월" dd"일"(aaa)', 4, range='D4:D11', fmt=['mm"월" dd"일"(aaa)', 'mm"월"dd"일"(aaa)', 'mm월 dd일(aaa)']),
      C('numfmt', 'G4:G11 #,##0,"천원"', 4, range='G4:G11', fmt=['#,##0,"천원"', '#,##0,천원']),
      C('name', '이름 ‘재고금액’', 4, name='재고금액', ref='G4:G11'),
      C('comment', 'B3 메모', 4, cell='B3', text='판매 중인 상품만')],
     'A1:G1 선택 → Ctrl+1 → 맞춤 → 가로 ‘선택 영역의 가운데로’\nD4:D11 → Ctrl+1 → 사용자 지정 `mm"월" dd"일"(aaa)`\nG4:G11 → 사용자 지정 `#,##0,"천원"`(끝의 쉼표가 천 단위 생략)\nG4:G11 선택 → 이름 상자에 재고금액 입력 후 Enter\nB3 → 검토 → 새 메모(또는 Shift+F2) → 내용 입력',
     'aaa는 요일 한 글자(화), 형식 끝의 쉼표 하나는 천 단위를 생략해요. 이름 상자에 이름을 입력하고 Enter를 눌러야 정의돼요.',
     build=stock_sheet, solve=s_t01b, sheet='기본작업', lv=1)

unit(2, 'B1', '조건부 서식', '수식을 써서 조건에 맞는 행 전체에 글꼴·채우기 서식을 주는 기본작업이에요.',
     ['수식으로 서식 지정', '혼합 참조($E4)', 'AND·OR 조건', '표준 색'],
     '조건부 서식은 홈 → 조건부 서식 → 새 규칙 → ‘수식을 사용하여 서식을 지정할 셀 결정’에서 만들어요. 행 전체에 서식을 주려면 기준 열만 고정한 혼합 참조(예: =$E4>=80)를 써요.',
     (['조건', '수식 예'], [['기말이 80 이상', '=$E4>=80'], ['학과가 컴퓨터이면서 출석 18 이상', '=AND($C4="컴퓨터",$G4>=18)'], ['중간 또는 기말이 60 미만', '=OR($D4<60,$E4<60)']]))


def score_sheet(ws):
    title(ws, '1학기 성적 현황', 'A1')
    table(ws, 3, SCORE_HEAD, SCORE)
    widths(ws, {'A': 8, 'B': 10, 'C': 10})


def s_t02a(wb):
    ws = wb.active
    ws.conditional_formatting.add('A4:G15', FormulaRule(formula=['$E4>=80'], font=Font(bold=True, color='FF' + BLUE)))


task(2, 'a', '기말 80점 이상 행 강조', '‘기본작업’ 시트의 성적 표에 다음 지시사항에 따라 조건부 서식을 지정하십시오.',
     ['A4:G15 영역에서 기말 점수가 80 이상인 행 전체에 글꼴 스타일 ‘굵게’, 글꼴 색 ‘표준 색 - 파랑’을 적용하시오.',
      '규칙 유형은 ‘수식을 사용하여 서식을 지정할 셀 결정’을 사용하시오.',
      '단, 규칙은 한 개만 만드시오.'],
     [C('cf', '적용 범위 A4:G15', 5, range='A4:G15'),
      C('cf', '수식 =$E4>=80', 8, range='A4:G15', formula=['$E4>=80', '80<=$E4', '$E4>79']),
      C('cf', '굵게·표준 색 파랑', 7, range='A4:G15', formula=['$E4>=80', '80<=$E4', '$E4>79'], font={'bold': True, 'color': BLUE})],
     'A4:G15 선택 → 홈 → 조건부 서식 → 새 규칙\n‘수식을 사용하여 서식을 지정할 셀 결정’ → `=$E4>=80` 입력\n서식 → 글꼴 → 굵게, 색 ‘표준 색 - 파랑’ → 확인',
     'E열은 고정하고(열 앞 $) 행은 고정하지 않아야(4 앞에 $ 없음) 각 행이 자기 행의 기말 점수를 보고 행 전체가 칠해져요.',
     build=score_sheet, solve=s_t02a, sheet='기본작업')


def s_t02b(wb):
    ws = wb.active
    ws.conditional_formatting.add('A4:G15', FormulaRule(formula=['AND($C4="컴퓨터",$G4>=18)'], font=Font(bold=True, italic=True), fill=PatternFill(bgColor='FF' + YELLOW, fill_type='solid')))


CF_B = ['AND($C4="컴퓨터",$G4>=18)', 'AND($G4>=18,$C4="컴퓨터")', 'AND($C4="컴퓨터",$G4>17)', '($C4="컴퓨터")*($G4>=18)']
task(2, 'b', '두 조건을 함께 만족하는 행', '‘기본작업’ 시트의 성적 표에 다음 지시사항에 따라 조건부 서식을 지정하십시오.',
     ['A4:G15 영역에서 학과가 ‘컴퓨터’이면서 출석이 18 이상인 행 전체에 글꼴 스타일 ‘굵은 기울임꼴’, 채우기 색 ‘표준 색 - 노랑’을 적용하시오.',
      'AND 함수를 사용한 수식 규칙 한 개로 만드시오.'],
     [C('cf', '적용 범위 A4:G15', 4, range='A4:G15'),
      C('cf', '수식 =AND($C4="컴퓨터",$G4>=18)', 8, range='A4:G15', formula=CF_B),
      C('cf', '굵은 기울임꼴', 4, range='A4:G15', formula=CF_B, font={'bold': True, 'italic': True}),
      C('cf', '채우기 표준 색 노랑', 4, range='A4:G15', formula=CF_B, fill=YELLOW)],
     'A4:G15 선택 → 조건부 서식 → 새 규칙 → 수식 사용\n`=AND($C4="컴퓨터",$G4>=18)` 입력\n서식 → 글꼴 ‘굵은 기울임꼴’, 채우기 ‘노랑’',
     'AND(조건1, 조건2)는 두 조건이 모두 참일 때만 참이에요. 글자 조건은 큰따옴표로 묶어요.',
     build=score_sheet, solve=s_t02b, sheet='기본작업', lv=1)

unit(3, 'B1', '고급 필터', '조건 범위를 직접 만들어 조건에 맞는 행만 다른 위치에 뽑아내는 기본작업이에요.',
     ['조건 범위 만들기', 'AND(같은 행)·OR(다른 행)', '다른 장소에 복사', '수식 조건(1급)', '일부 필드만 추출(1급)'],
     '고급 필터는 데이터 → 정렬 및 필터 → 고급에서 실행해요. 조건 범위의 첫 행에는 필드 이름을, 아래 행에는 조건을 써요. 같은 행에 쓴 조건은 AND, 다른 행에 쓴 조건은 OR로 묶여요.',
     (['조건 범위', '뜻'], [['분류 | 대여횟수 / 소설 | >=30', '소설이면서 30회 이상'], ['분류 / 소설 / 역사', '소설이거나 역사'], ['조건(필드 이름 아님) / =E4>=AVERAGE($E$4:$E$19)', '평균 이상(수식 조건)']]))


def book_sheet(ws):
    title(ws, '도서 대여 현황', 'A1')
    table(ws, 3, BOOK_HEAD, BOOK)
    widths(ws, {'B': 18})


ADV_A = [r for r in BOOK if r[2] == '소설' and r[4] >= 30]


def s_t03a(wb):
    ws = wb.active
    ws['A22'], ws['B22'], ws['A23'], ws['B23'] = '분류', '대여횟수', '소설', '>=30'
    for j, h in enumerate(BOOK_HEAD):
        ws.cell(row=26, column=1 + j, value=h)
    for i, r in enumerate(ADV_A):
        for j, v in enumerate(r):
            ws.cell(row=27 + i, column=1 + j, value=v)


task(3, 'a', '소설이면서 30회 이상', '‘기본작업’ 시트의 도서 대여 현황 표에서 다음 지시사항에 따라 고급 필터를 실행하십시오.',
     ['분류가 ‘소설’이면서 대여횟수가 30 이상인 행만 추출하시오.',
      '조건은 A22 셀부터 입력하시오.',
      '결과는 A26 셀부터 표시하시오.'],
     [C('value', '조건 범위 A22:B23', 5, range='A22:B23', expected=[['분류', '대여횟수'], ['소설', '>=30']], alts=[[['대여횟수', '분류'], ['>=30', '소설']]]),
      C('value', '추출 결과', 12, range=f'A26:F{26 + len(ADV_A)}', expected='auto'),
      C('empty', '조건에 맞지 않는 행은 없음', 3, range=f'A{27 + len(ADV_A)}:F{30 + len(ADV_A)}')],
     'A22에 분류, B22에 대여횟수, A23에 소설, B23에 >=30 입력(같은 행 = 그리고)\n표 안 아무 셀 선택 → 데이터 → 고급\n‘다른 장소에 복사’, 목록 범위 A3:F19, 조건 범위 A22:B23, 복사 위치 A26 → 확인',
     '조건 범위의 필드 이름은 원본 표의 필드 이름과 똑같아야 해요. 두 조건을 같은 행에 쓰면 둘 다 만족하는 행만 뽑혀요.',
     build=book_sheet, solve=s_t03a, sheet='기본작업')

AVG_RENT = sum(r[4] for r in BOOK) / len(BOOK)
ADV_B = [[r[1], r[2], r[4]] for r in BOOK if r[4] >= AVG_RENT or r[3] >= 2022]


def s_t03b(wb):
    ws = wb.active
    ws['A22'], ws['B22'] = '조건', '출판연도'
    ws['A23'] = '=E4>=AVERAGE($E$4:$E$19)'
    ws['B24'] = '>=2022'
    for j, h in enumerate(['도서명', '분류', '대여횟수']):
        ws.cell(row=27, column=1 + j, value=h)
    for i, r in enumerate(ADV_B):
        for j, v in enumerate(r):
            ws.cell(row=28 + i, column=1 + j, value=v)


task(3, 'b', '평균 이상이거나 2022년 이후', '‘기본작업’ 시트의 도서 대여 현황 표에서 다음 지시사항에 따라 고급 필터를 실행하십시오.',
     ['대여횟수가 전체 대여횟수의 평균 이상이거나, 출판연도가 2022 이상인 행의 ‘도서명’, ‘분류’, ‘대여횟수’ 열만 추출하시오.',
      '조건은 A22 셀부터 입력하되, 평균 조건은 AVERAGE 함수를 사용한 수식으로 A23 셀에 입력하시오(A22 셀에는 ‘조건’이라고 입력).',
      '결과는 A27 셀부터 표시하시오.'],
     [C('formula', 'A23 수식 조건(AVERAGE)', 5, range='A23', funcs=['AVERAGE']),
      C('value', '출판연도 조건(다른 행)', 3, range='B22', expected=['출판연도']),
      C('value', '추출할 필드 이름 A27:C27', 3, range='A27:C27', expected=[['도서명', '분류', '대여횟수']]),
      C('value', '추출 결과', 9, range=f'A28:C{27 + len(ADV_B)}', expected='auto'),
      C('empty', '그 밖의 행은 없음', 2, range=f'A{28 + len(ADV_B)}:C{30 + len(ADV_B)}')],
     'A22에 조건, A23에 `=E4>=AVERAGE($E$4:$E$19)`(첫 데이터 행 기준, 평균 범위는 고정)\nB22에 출판연도, B24에 >=2022(다른 행 = 또는)\nA27:C27에 도서명·분류·대여횟수 입력\n데이터 → 고급 → 다른 장소에 복사, 목록 A3:F19, 조건 A22:B24, 복사 위치 A27:C27',
     '수식 조건을 쓸 때는 조건 범위의 첫 행에 원본 필드 이름이 아닌 다른 이름을 써요. 복사 위치에 필드 이름을 미리 적어 두면 그 열만 뽑혀요.',
     build=book_sheet, solve=s_t03b, sheet='기본작업', lv=1)

# ───────────────────────────── B2 계산작업 ─────────────────────────────
unit(4, 'B2', '논리·수학 함수', 'IF·AND·OR로 조건에 따라 값을 고르고, ROUND·SUMIF 등으로 계산하는 계산작업이에요.',
     ['IF·AND·OR', 'ROUND·ROUNDDOWN', 'SUMIF·COUNTIFS', '중첩 IF·IFS(1급)'],
     '계산작업은 지시한 함수를 써서 수식으로 답을 구해야 점수를 받아요(값을 직접 입력하면 0점). 수식을 첫 셀에 만들고 채우기 핸들로 복사하므로, 고정할 범위에는 $를 붙여요.',
     (['수식', '뜻'], [['=IF(AND(D4>=80,E4>=80),"우수","")', '둘 다 80 이상이면 우수'], ['=ROUND(AVERAGE(D4:E4),0)', '평균을 정수로 반올림'], ['=SUMIF(C4:C15,"영업",D4:D15)', '영업 부서의 합계']]))


def emp_sheet(ws):
    title(ws, '사원 실적 현황', 'A1')
    table(ws, 3, EMP_HEAD + ['평균', '평가'], [r + [None, None] for r in EMP])
    ws['A17'], ws['A18'] = '영업 상반기 합계', '영업 하반기 80 이상'
    widths(ws, {'A': 18})


def s_t04a(wb):
    ws = wb.active
    for r in range(4, 16):
        ws[f'F{r}'] = f'=ROUND(AVERAGE(D{r}:E{r}),0)'
        ws[f'G{r}'] = f'=IF(AND(D{r}>=80,E{r}>=80),"우수","")'
    ws['D17'] = '=SUMIF(C4:C15,"영업",D4:D15)'


task(4, 'a', '평균·평가·부서 합계', '‘계산작업’ 시트의 사원 실적 표에서 다음 값을 함수로 구하십시오.',
     ['평균[F4:F15]: 상반기와 하반기의 평균을 반올림해 정수로 표시하시오. (ROUND, AVERAGE 함수)',
      '평가[G4:G15]: 상반기와 하반기가 모두 80 이상이면 "우수", 아니면 빈칸으로 표시하시오. (IF, AND 함수)',
      '영업 부서의 상반기 합계를 [D17] 셀에 구하시오. (SUMIF 함수)'],
     [C('value', '평균 값', 4, range='F4:F15', expected='auto'), C('formula', '평균 수식(ROUND·AVERAGE)', 3, range='F4:F15', funcs=['ROUND', 'AVERAGE']),
      C('value', '평가 값', 4, range='G4:G15', expected='auto'), C('formula', '평가 수식(IF·AND)', 3, range='G4:G15', funcs=['IF', 'AND']),
      C('value', '영업 상반기 합계', 3, range='D17', expected='auto'), C('formula', 'SUMIF 사용', 3, range='D17', funcs=['SUMIF'])],
     'F4: `=ROUND(AVERAGE(D4:E4),0)` → F15까지 채우기\nG4: `=IF(AND(D4>=80,E4>=80),"우수","")` → G15까지 채우기\nD17: `=SUMIF(C4:C15,"영업",D4:D15)`',
     'ROUND의 두 번째 인수 0은 정수로 반올림이에요. 빈칸은 큰따옴표 두 개("")로 나타내요. SUMIF(조건 범위, 조건, 합계 범위) 순서를 기억해요.',
     build=emp_sheet, solve=s_t04a, sheet='계산작업')


def emp_sheet_b(ws):
    emp_sheet(ws)
    ws['F3'], ws['G3'] = '성과급', '등급'
    ws['F2'] = '기준 금액'
    ws['G2'] = 1000000


def s_t04b(wb):
    ws = wb.active
    for r in range(4, 16):
        ws[f'F{r}'] = f'=ROUNDDOWN(IF(AVERAGE(D{r}:E{r})>=90,$G$2*0.1,IF(AVERAGE(D{r}:E{r})>=80,$G$2*0.05,0))*(E{r}/D{r}),-3)'
        ws[f'G{r}'] = f'=IF(OR(D{r}<70,E{r}<70),"C",IF(D{r}+E{r}>=170,"A","B"))'
    ws['D18'] = '=COUNTIFS(C4:C15,"영업",E4:E15,">=80")'


task(4, 'b', '성과급·등급·조건 개수', '‘계산작업’ 시트의 사원 실적 표에서 다음 값을 함수로 구하십시오.',
     ['성과급[F4:F15]: 상·하반기 평균이 90 이상이면 기준 금액[G2]의 10%, 80 이상이면 5%, 그 밖에는 0을 구한 뒤, 그 값에 (하반기÷상반기)를 곱하고 천 단위 미만은 버리시오. (IF, AVERAGE, ROUNDDOWN 함수)',
      '등급[G4:G15]: 상반기나 하반기 중 하나라도 70 미만이면 "C", 아니면서 두 반기 합이 170 이상이면 "A", 나머지는 "B"로 표시하시오. (IF, OR 함수)',
      '영업 부서이면서 하반기가 80 이상인 사원 수를 [D18] 셀에 구하시오. (COUNTIFS 함수)'],
     [C('value', '성과급 값', 5, range='F4:F15', expected='auto'), C('formula', '성과급 수식(ROUNDDOWN)', 3, range='F4:F15', funcs=['ROUNDDOWN', 'AVERAGE'], anyFuncs=['IF', 'IFS']),
      C('value', '등급 값', 4, range='G4:G15', expected='auto'), C('formula', '등급 수식(IF·OR)', 3, range='G4:G15', funcs=['IF', 'OR']),
      C('value', '사원 수', 3, range='D18', expected='auto'), C('formula', 'COUNTIFS 사용', 2, range='D18', funcs=['COUNTIFS'])],
     'F4: `=ROUNDDOWN(IF(AVERAGE(D4:E4)>=90,$G$2*0.1,IF(AVERAGE(D4:E4)>=80,$G$2*0.05,0))*(E4/D4),-3)`\nG4: `=IF(OR(D4<70,E4<70),"C",IF(D4+E4>=170,"A","B"))`\nD18: `=COUNTIFS(C4:C15,"영업",E4:E15,">=80")`',
     'IF를 겹쳐 쓰면 앞의 조건부터 차례로 따져요. ROUNDDOWN의 자릿수 -3은 천 단위 미만을 버려요. 기준 금액 G2는 복사해도 바뀌지 않게 $G$2로 고정해요.',
     build=emp_sheet_b, solve=s_t04b, sheet='계산작업', lv=1)

unit(5, 'B2', '통계 함수', 'RANK.EQ·COUNTIF·AVERAGEIF·LARGE·MEDIAN 같은 통계 함수로 순위·개수·평균을 구하는 계산작업이에요.',
     ['RANK.EQ', 'COUNTIF·AVERAGEIF', 'LARGE·SMALL·MEDIAN', 'MAX·MIN과 조건 결합'],
     'RANK.EQ(수, 범위, 0)은 큰 값이 1위인 순위를 구해요. COUNTIF·AVERAGEIF는 조건에 맞는 셀만 세거나 평균을 내요. 순위 범위처럼 복사할 때 바뀌면 안 되는 범위는 $로 고정해요.',
     (['수식', '뜻'], [['=RANK.EQ(F4,$F$4:$F$15)', '총점 순위(큰 값이 1위)'], ['=COUNTIF(C4:C15,"서울")', '서울 인원'], ['=LARGE(F4:F15,2)', '두 번째로 큰 총점']]))


def exam_sheet(ws):
    title(ws, '자격 시험 결과', 'A1')
    table(ws, 3, EXAM_HEAD + ['순위', '비고'], [r + [None, None] for r in EXAM])
    for i, t in enumerate(['서울 응시자 수', '부산 실기 평균', '총점 2위 점수', '필기 중앙값']):
        ws[f'A{18 + i}'] = t
    widths(ws, {'A': 16})


def s_t05a(wb):
    ws = wb.active
    for r in range(4, 16):
        ws[f'G{r}'] = f'=_xlfn.RANK.EQ(F{r},$F$4:$F$15)&"위"'  # 엑셀 파일 안에서는 2010 이후 함수에 _xlfn. 이 붙는다
    ws['D18'] = '=COUNTIF(C4:C15,"서울")&"명"'
    ws['D19'] = '=ROUND(AVERAGEIF(C4:C15,"부산",E4:E15),1)'


task(5, 'a', '순위·인원·조건 평균', '‘계산작업’ 시트의 자격 시험 결과 표에서 다음 값을 함수로 구하십시오.',
     ['순위[G4:G15]: 총점이 큰 사람이 1위가 되도록 순위를 구해 "1위"처럼 표시하시오. (RANK.EQ 함수, & 연산자)',
      '서울 응시자 수를 [D18] 셀에 "5명"처럼 표시하시오. (COUNTIF 함수, & 연산자)',
      '부산 응시자의 실기 평균을 [D19] 셀에 소수 첫째 자리까지 반올림해 구하시오. (ROUND, AVERAGEIF 함수)'],
     [C('value', '순위 값', 5, range='G4:G15', expected='auto'), C('formula', 'RANK.EQ 사용', 3, range='G4:G15', funcs=['RANK.EQ']),
      C('value', '서울 응시자 수', 3, range='D18', expected='auto'), C('formula', 'COUNTIF 사용', 2, range='D18', funcs=['COUNTIF']),
      C('value', '부산 실기 평균', 4, range='D19', expected='auto'), C('formula', 'ROUND·AVERAGEIF 사용', 3, range='D19', funcs=['ROUND', 'AVERAGEIF'])],
     'G4: `=RANK.EQ(F4,$F$4:$F$15)&"위"` → G15까지\nD18: `=COUNTIF(C4:C15,"서울")&"명"`\nD19: `=ROUND(AVERAGEIF(C4:C15,"부산",E4:E15),1)`',
     'RANK.EQ의 세 번째 인수를 생략하거나 0이면 내림차순(큰 값이 1위)이에요. & 연산자로 계산 결과 뒤에 글자를 붙일 수 있어요.',
     build=exam_sheet, solve=s_t05a, sheet='계산작업')


def s_t05b(wb):
    ws = wb.active
    for r in range(4, 16):
        ws[f'H{r}'] = f'=IF(AND(F{r}>=AVERAGE($F$4:$F$15),E{r}>=MAX($E$4:$E$15)*0.9),"추천","")'
    ws['D20'] = '=LARGE(F4:F15,2)'
    ws['D21'] = '=MEDIAN(D4:D15)'


task(5, 'b', '추천 대상·2위 점수·중앙값', '‘계산작업’ 시트의 자격 시험 결과 표에서 다음 값을 함수로 구하십시오.',
     ['비고[H4:H15]: 총점이 총점 평균 이상이면서 실기가 실기 최고 점수의 90% 이상이면 "추천", 아니면 빈칸으로 표시하시오. (IF, AND, AVERAGE, MAX 함수)',
      '총점이 두 번째로 큰 점수를 [D20] 셀에 구하시오. (LARGE 함수)',
      '필기 점수의 중앙값을 [D21] 셀에 구하시오. (MEDIAN 함수)'],
     [C('value', '비고 값', 6, range='H4:H15', expected='auto'), C('formula', '비고 수식', 4, range='H4:H15', funcs=['IF', 'AND', 'AVERAGE', 'MAX']),
      C('value', '2위 점수', 3, range='D20', expected='auto'), C('formula', 'LARGE 사용', 2, range='D20', funcs=['LARGE']),
      C('value', '필기 중앙값', 3, range='D21', expected='auto'), C('formula', 'MEDIAN 사용', 2, range='D21', funcs=['MEDIAN'])],
     'H4: `=IF(AND(F4>=AVERAGE($F$4:$F$15),E4>=MAX($E$4:$E$15)*0.9),"추천","")` → H15까지\nD20: `=LARGE(F4:F15,2)`\nD21: `=MEDIAN(D4:D15)`',
     '평균·최댓값을 구하는 범위는 모든 행에서 같아야 하니 $로 고정해요. MEDIAN은 크기순으로 늘어놓았을 때 가운데 값(개수가 짝수면 가운데 두 값의 평균)이에요.',
     build=exam_sheet, solve=s_t05b, sheet='계산작업', lv=1)

unit(6, 'B2', '텍스트·날짜 함수', 'LEFT·RIGHT·MID·REPLACE와 YEAR·WEEKDAY·CHOOSE·DATEDIF로 글자와 날짜를 다루는 계산작업이에요.',
     ['LEFT·RIGHT·MID', 'YEAR·MONTH·WEEKDAY', 'CHOOSE', 'REPLACE·DATEDIF(1급)'],
     '텍스트 함수는 글자의 일부를 꺼내고(LEFT·MID·RIGHT), 날짜 함수는 날짜에서 연·월·요일을 꺼내요. WEEKDAY(날짜, 2)는 월요일을 1로 세므로 CHOOSE와 함께 요일 이름을 만들 수 있어요.',
     (['수식', '결과'], [['=RIGHT("G-2301-M",1)', 'M'], ['=MID("G-2301-M",3,2)', '23'], ['=CHOOSE(WEEKDAY(날짜,2),"월",…,"일")', '요일 이름'], ['=YEAR(날짜)', '연도']]))


def mem_sheet(ws, extra):
    title(ws, '회원 명단', 'A1')
    table(ws, 3, MEM_HEAD + extra, [r + [None] * len(extra) for r in MEM])
    for r in range(4, 12):
        ws[f'C{r}'].number_format = 'yyyy-mm-dd'
        ws[f'D{r}'].number_format = 'yyyy-mm-dd'
    widths(ws, {'A': 12, 'C': 12, 'D': 12, 'E': 15})


def s_t06a(wb):
    ws = wb.active
    for r in range(4, 12):
        ws[f'F{r}'] = f'=YEAR(C{r})&"년"'
        ws[f'G{r}'] = f'=IF(RIGHT(A{r},1)="M","남","여")'
        ws[f'H{r}'] = f'=CHOOSE(WEEKDAY(C{r},2),"월","화","수","목","금","토","일")'


task(6, 'a', '가입 연도·성별·요일', '‘계산작업’ 시트의 회원 명단에서 다음 값을 함수로 구하십시오.',
     ['가입연도[F4:F11]: 가입일의 연도 뒤에 "년"을 붙여 "2027년"처럼 표시하시오. (YEAR 함수, & 연산자)',
      '성별[G4:G11]: 회원번호의 마지막 글자가 "M"이면 "남", 아니면 "여"로 표시하시오. (IF, RIGHT 함수)',
      '가입요일[H4:H11]: 가입일의 요일을 "월"~"일"로 표시하시오. 요일은 월요일이 1이 되는 방식을 쓰시오. (CHOOSE, WEEKDAY 함수)'],
     [C('value', '가입연도', 4, range='F4:F11', expected='auto'), C('formula', 'YEAR 사용', 2, range='F4:F11', funcs=['YEAR']),
      C('value', '성별', 4, range='G4:G11', expected='auto'), C('formula', 'IF·RIGHT 사용', 3, range='G4:G11', funcs=['IF', 'RIGHT']),
      C('value', '가입요일', 4, range='H4:H11', expected='auto'), C('formula', 'CHOOSE·WEEKDAY 사용', 3, range='H4:H11', funcs=['CHOOSE', 'WEEKDAY'])],
     'F4: `=YEAR(C4)&"년"`\nG4: `=IF(RIGHT(A4,1)="M","남","여")`\nH4: `=CHOOSE(WEEKDAY(C4,2),"월","화","수","목","금","토","일")` → 모두 11행까지 채우기',
     'WEEKDAY(날짜,2)는 월요일=1 … 일요일=7이라 CHOOSE의 1~7번째 값과 바로 짝지을 수 있어요.',
     build=lambda ws: mem_sheet(ws, ['가입연도', '성별', '가입요일']), solve=s_t06a, sheet='계산작업')


def mem_sheet_b(ws):
    mem_sheet(ws, ['등급', '나이', '연락처'])
    ws['A13'], ws['C13'] = '기준일', D(2027, 6, 30)
    ws['C13'].number_format = 'yyyy-mm-dd'


def s_t06b(wb):
    ws = wb.active
    for r in range(4, 12):
        ws[f'F{r}'] = f'=IF(LEFT(A{r},1)="V","VIP",IF(LEFT(A{r},1)="G","골드","실버"))&"("&MID(A{r},3,2)&"기)"'
        ws[f'G{r}'] = f'=DATEDIF(D{r},$C$13,"Y")&"세"'
        ws[f'H{r}'] = f'=REPLACE(E{r},5,4,"****")'


task(6, 'b', '등급 코드·만 나이·번호 가리기', '‘계산작업’ 시트의 회원 명단에서 다음 값을 함수로 구하십시오.',
     ['등급[F4:F11]: 회원번호의 첫 글자가 "V"면 "VIP", "G"면 "골드", 그 밖은 "실버"를 표시하고, 회원번호의 3~4번째 글자를 붙여 "VIP(23기)"처럼 표시하시오. (IF, LEFT, MID 함수, & 연산자)',
      '나이[G4:G11]: 생년월일부터 기준일[C13]까지의 만 나이를 구해 "28세"처럼 표시하시오. (DATEDIF 함수)',
      '연락처[H4:H11]: 전화번호의 5번째 글자부터 4글자를 "****"로 바꿔 표시하시오. (REPLACE 함수)'],
     [C('value', '등급', 5, range='F4:F11', expected='auto'), C('formula', 'IF·LEFT·MID 사용', 3, range='F4:F11', funcs=['IF', 'LEFT', 'MID']),
      C('value', '만 나이', 4, range='G4:G11', expected='auto'), C('formula', 'DATEDIF 사용', 2, range='G4:G11', funcs=['DATEDIF']),
      C('value', '연락처', 4, range='H4:H11', expected='auto'), C('formula', 'REPLACE 사용', 2, range='H4:H11', funcs=['REPLACE'])],
     'F4: `=IF(LEFT(A4,1)="V","VIP",IF(LEFT(A4,1)="G","골드","실버"))&"("&MID(A4,3,2)&"기)"`\nG4: `=DATEDIF(D4,$C$13,"Y")&"세"`\nH4: `=REPLACE(E4,5,4,"****")`',
     'DATEDIF(시작일, 끝일, "Y")는 꽉 찬 햇수(만 나이)를 구해요. REPLACE(글자, 시작 위치, 글자 수, 새 글자)는 일부를 바꿔 넣어요.',
     build=mem_sheet_b, solve=s_t06b, sheet='계산작업', lv=1)

unit(7, 'B2', '찾기·참조 함수', 'VLOOKUP·HLOOKUP·INDEX·MATCH로 다른 표에서 값을 찾아오는 계산작업이에요.',
     ['VLOOKUP(정확히 일치)', '근삿값 찾기', 'INDEX·MATCH', '두 기준으로 찾기(1급)'],
     'VLOOKUP(찾을 값, 표, 열 번호, FALSE)는 표의 첫 열에서 값을 찾아 같은 행의 다른 열 값을 가져와요. 구간(예: 10개 이상)으로 찾을 때는 마지막 인수를 TRUE로 하고 표의 첫 열을 오름차순으로 둬요.',
     (['수식', '뜻'], [['=VLOOKUP(B4,$H$4:$J$8,2,FALSE)', '상품코드로 상품명 찾기'], ['=INDEX(범위,행,열)', '범위에서 행·열 번째 값'], ['=MATCH(값,범위,0)', '값이 몇 번째인지']]))


def order_sheet(ws, extra_head=None):
    title(ws, '주문 내역', 'A1')
    table(ws, 3, ORDER_HEAD, [r[:2] + [None] + [r[2]] + [None, None] for r in ORDER])
    ws['H3'] = '[상품표]'
    table(ws, 4, PROD_HEAD, PROD, left=8)
    widths(ws, {'C': 10, 'I': 10})


def s_t07a(wb):
    ws = wb.active
    for r in range(4, 14):
        ws[f'C{r}'] = f'=VLOOKUP(B{r},$H$5:$J$9,2,FALSE)'
        ws[f'E{r}'] = f'=VLOOKUP(B{r},$H$5:$J$9,3,FALSE)'
        ws[f'F{r}'] = f'=D{r}*E{r}'


task(7, 'a', '상품표에서 이름·단가 찾기', '‘계산작업’ 시트의 주문 내역에서 다음 값을 구하십시오.',
     ['상품명[C4:C13]: 상품코드로 [상품표](H5:J9)에서 상품명을 찾아 표시하시오. (VLOOKUP 함수)',
      '단가[E4:E13]: 상품코드로 [상품표]에서 단가를 찾아 표시하시오. (VLOOKUP 함수)',
      '금액[F4:F13]: 수량 × 단가를 구하시오.'],
     [C('value', '상품명', 5, range='C4:C13', expected='auto'), C('formula', '상품명 VLOOKUP', 3, range='C4:C13', funcs=['VLOOKUP']),
      C('value', '단가', 5, range='E4:E13', expected='auto'), C('formula', '단가 VLOOKUP', 3, range='E4:E13', funcs=['VLOOKUP']),
      C('value', '금액', 4, range='F4:F13', expected='auto')],
     'C4: `=VLOOKUP(B4,$H$5:$J$9,2,FALSE)`\nE4: `=VLOOKUP(B4,$H$5:$J$9,3,FALSE)`\nF4: `=D4*E4` → 모두 13행까지 채우기',
     '상품표 범위는 복사해도 바뀌지 않게 $H$5:$J$9로 고정해요. FALSE(또는 0)는 코드가 정확히 같은 행만 찾아요.',
     build=order_sheet, solve=s_t07a, sheet='계산작업')

RATE_HEAD = ['수량', 0, 10, 20, 30]
RATE = ['할인율', 0, 0.05, 0.1, 0.15]


def order_sheet_b(ws):
    order_sheet(ws)
    ws['F3'] = '할인 금액'
    ws['G3'] = None
    ws['H11'] = '[할인율표]'
    for j, v in enumerate(RATE_HEAD):
        ws.cell(row=12, column=8 + j, value=v)
    for j, v in enumerate(RATE):
        ws.cell(row=13, column=8 + j, value=v)
    ws['H15'] = '[지점별 월 목표]'
    table(ws, 16, ['지점', '1월', '2월', '3월'], [['강남', 120, 130, 150], ['홍대', 90, 110, 105], ['잠실', 100, 95, 125]], left=8)
    ws['A16'], ws['A17'], ws['C16'], ws['C17'] = '지점', '월', '잠실', '3월'
    ws['A18'] = '목표'


def s_t07b(wb):
    ws = wb.active
    for r in range(4, 14):
        ws[f'C{r}'] = f'=INDEX($I$5:$I$9,MATCH(B{r},$H$5:$H$9,0))'
        ws[f'E{r}'] = f'=INDEX($J$5:$J$9,MATCH(B{r},$H$5:$H$9,0))'
        ws[f'F{r}'] = f'=D{r}*E{r}*HLOOKUP(D{r},$I$12:$L$13,2,TRUE)'
    ws['C18'] = '=INDEX($I$17:$K$19,MATCH(C16,$H$17:$H$19,0),MATCH(C17,$I$16:$K$16,0))'


task(7, 'b', 'INDEX·MATCH와 구간 찾기', '‘계산작업’ 시트의 주문 내역에서 다음 값을 구하십시오.',
     ['상품명[C4:C13]과 단가[E4:E13]: 상품코드로 [상품표]에서 찾아 표시하시오. (INDEX, MATCH 함수)',
      '할인 금액[F4:F13]: 수량 × 단가 × 할인율을 구하시오. 할인율은 수량으로 [할인율표](I12:L13)에서 찾으시오(수량 10 이상 20 미만이면 5%). (HLOOKUP 함수)',
      '[C16]의 지점과 [C17]의 월에 해당하는 목표를 [지점별 월 목표](H16:K19)에서 찾아 [C18] 셀에 표시하시오. (INDEX, MATCH 함수)'],
     [C('value', '상품명', 3, range='C4:C13', expected='auto'), C('value', '단가', 3, range='E4:E13', expected='auto'),
      C('formula', 'INDEX·MATCH 사용', 3, range='C4:C13', funcs=['INDEX', 'MATCH']),
      C('value', '할인 금액', 5, range='F4:F13', expected='auto'), C('formula', 'HLOOKUP 사용', 2, range='F4:F13', funcs=['HLOOKUP']),
      C('value', '지점·월 목표', 2, range='C18', expected='auto'), C('formula', 'INDEX·MATCH 두 번', 2, range='C18', funcs=['INDEX', 'MATCH'])],
     'C4: `=INDEX($I$5:$I$9,MATCH(B4,$H$5:$H$9,0))`, E4는 $J$5:$J$9로\nF4: `=D4*E4*HLOOKUP(D4,$I$12:$L$13,2,TRUE)`\nC18: `=INDEX($I$17:$K$19,MATCH(C16,$H$17:$H$19,0),MATCH(C17,$I$16:$K$16,0))`',
     'MATCH(값, 범위, 0)으로 몇 번째인지 찾고 INDEX로 그 위치의 값을 가져와요. HLOOKUP의 TRUE는 찾는 값 이하 중 가장 큰 값(구간)을 찾으므로 첫 행이 오름차순이어야 해요.',
     build=order_sheet_b, solve=s_t07b, sheet='계산작업', lv=1)

unit(8, 'B2', '데이터베이스 함수', 'DSUM·DAVERAGE·DCOUNTA·DMAX로 조건 범위에 맞는 레코드만 계산하는 계산작업이에요.',
     ['DSUM·DAVERAGE', 'DCOUNTA·DMAX', '조건 범위', '필드 번호·이름'],
     '데이터베이스 함수는 (표 전체, 계산할 필드, 조건 범위) 순서로 써요. 표 전체에는 필드 이름 행까지 넣고, 필드는 열 번호(예: 5)나 필드 이름 셀(예: E3)로 지정해요.',
     (['수식', '뜻'], [['=DSUM(A3:E15,5,H3:H4)', '조건에 맞는 매출 합계'], ['=DAVERAGE(A3:E15,"수량",H3:H4)', '조건에 맞는 수량 평균'], ['=DCOUNTA(A3:E15,2,조건)', '조건에 맞는 담당자 수']]))


def sale_sheet(ws):
    title(ws, '지점별 판매 현황', 'A1')
    table(ws, 3, SALE_HEAD, SALE)
    ws['H3'], ws['H4'] = '지점', '강남'
    ws['I3'], ws['I4'] = '제품', '노트북'
    ws['A17'], ws['A18'] = '강남 지점 매출 합계', '노트북 평균 수량'
    for r in range(4, 16):
        ws[f'E{r}'].number_format = '#,##0'
    widths(ws, {'A': 18, 'E': 13})


def s_t08a(wb):
    ws = wb.active
    ws['D17'] = '=DSUM(A3:E15,5,H3:H4)'
    ws['D18'] = '=ROUND(DAVERAGE(A3:E15,4,I3:I4),1)'


task(8, 'a', '지점 합계·제품 평균', '‘계산작업’ 시트의 판매 현황에서 다음 값을 구하십시오.',
     ['강남 지점의 매출 합계를 [D17] 셀에 구하시오. 조건은 [H3:H4]를 쓰시오. (DSUM 함수)',
      '제품이 노트북인 판매의 평균 수량을 [D18] 셀에 소수 첫째 자리까지 반올림해 구하시오. 조건은 [I3:I4]를 쓰시오. (ROUND, DAVERAGE 함수)'],
     [C('value', '강남 매출 합계', 6, range='D17', expected='auto'), C('formula', 'DSUM 사용', 4, range='D17', funcs=['DSUM']),
      C('value', '노트북 평균 수량', 6, range='D18', expected='auto'), C('formula', 'ROUND·DAVERAGE 사용', 4, range='D18', funcs=['ROUND', 'DAVERAGE'])],
     'D17: `=DSUM(A3:E15,5,H3:H4)` (5 = 매출 열, E3으로 써도 됨)\nD18: `=ROUND(DAVERAGE(A3:E15,4,I3:I4),1)`',
     '데이터베이스 함수의 첫 인수에는 필드 이름 행(3행)까지 포함해야 해요. 조건 범위도 필드 이름과 조건 값 두 행이에요.',
     build=sale_sheet, solve=s_t08a, sheet='계산작업')


def sale_sheet_b(ws):
    sale_sheet(ws)
    ws['A17'], ws['A18'] = '홍대·태블릿 담당자 수', '노트북 최대 매출 지점'
    ws['H6'], ws['I6'], ws['H7'], ws['I7'] = '지점', '제품', '홍대', '태블릿'


def s_t08b(wb):
    ws = wb.active
    ws['D17'] = '=DCOUNTA(A3:E15,2,H6:I7)&"명"'
    ws['D18'] = '=INDEX(A4:A15,MATCH(DMAX(A3:E15,5,I3:I4),E4:E15,0))'


task(8, 'b', '두 조건 개수·최댓값의 지점', '‘계산작업’ 시트의 판매 현황에서 다음 값을 구하십시오.',
     ['지점이 홍대이면서 제품이 태블릿인 판매의 담당자 수를 [D17] 셀에 "2명"처럼 구하시오. 조건은 [H6:I7]을 쓰시오. (DCOUNTA 함수, & 연산자)',
      '노트북 판매 가운데 매출이 가장 큰 판매의 지점을 [D18] 셀에 표시하시오. 조건은 [I3:I4]를 쓰시오. (INDEX, MATCH, DMAX 함수)'],
     [C('value', '담당자 수', 5, range='D17', expected='auto'), C('formula', 'DCOUNTA 사용', 4, range='D17', funcs=['DCOUNTA']),
      C('value', '최대 매출 지점', 6, range='D18', expected='auto'), C('formula', 'INDEX·MATCH·DMAX 사용', 5, range='D18', funcs=['INDEX', 'MATCH', 'DMAX'])],
     'D17: `=DCOUNTA(A3:E15,2,H6:I7)&"명"`(조건 두 개를 같은 행에 = 그리고)\nD18: `=INDEX(A4:A15,MATCH(DMAX(A3:E15,5,I3:I4),E4:E15,0))`',
     'DMAX로 조건에 맞는 최대 매출을 구한 뒤, MATCH로 그 매출이 몇 번째 행인지 찾고 INDEX로 같은 행의 지점을 가져와요.',
     build=sale_sheet_b, solve=s_t08b, sheet='계산작업', lv=1)

# ───────────────────────────── B3 분석작업 ─────────────────────────────
unit(9, 'B3', '정렬과 부분합', '데이터를 정렬한 뒤 그룹별 합계·평균을 넣는 분석작업이에요(1급은 부분합을 겹쳐 넣기까지).',
     ['여러 기준 정렬', '부분합(합계·평균)', '새로운 값으로 대치 해제(중첩)', '윤곽 기호'],
     '부분합은 그룹으로 묶을 필드로 먼저 정렬한 뒤 데이터 → 부분합에서 그룹화할 항목·사용할 함수·부분합 계산 항목을 골라요. 두 번째 부분합을 겹쳐 넣을 때는 ‘새로운 값으로 대치’를 해제해요.',
     (['순서', '할 일'], [['1', '데이터 → 정렬(지역 오름차순 등)'], ['2', '데이터 → 부분합 → 그룹화할 항목·함수·계산 항목'], ['3', '(중첩) 다시 부분합 → 새로운 값으로 대치 해제']]))


def region_sheet(ws):
    title(ws, '지역별 판매 실적', 'A1')
    table(ws, 3, REGION_HEAD, REGION)
    widths(ws, {'E': 12})


def sorted_region():
    order = {'남부': 0, '북부': 1, '중부': 2}
    return sorted(REGION, key=lambda r: (order[r[0]], -r[4]))


def subtotal_layout(ws, avg=False):
    """엑셀 부분합 결과와 같은 모양으로 다시 쓴다(모범 풀이용)."""
    rows = sorted_region()
    for r in range(4, 40):
        for c in range(1, 6):
            ws.cell(row=r, column=c).value = None
    cur = 4
    groups = []
    for g in ['남부', '북부', '중부']:
        start = cur
        for row in [x for x in rows if x[0] == g]:
            for j, v in enumerate(row):
                ws.cell(row=cur, column=1 + j, value=v)
            ws.row_dimensions[cur].outlineLevel = 3 if avg else 2
            cur += 1
        end = cur - 1
        if avg:
            ws.cell(row=cur, column=1, value=f'{g} 평균')
            ws.cell(row=cur, column=4, value=f'=SUBTOTAL(1,D{start}:D{end})')
            ws.row_dimensions[cur].outlineLevel = 2
            cur += 1
        ws.cell(row=cur, column=1, value=f'{g} 요약')
        ws.cell(row=cur, column=5, value=f'=SUBTOTAL(9,E{start}:E{end})')
        ws.row_dimensions[cur].outlineLevel = 1
        groups.append((start, end))
        cur += 1
    last = cur - 1
    if avg:
        ws.cell(row=cur, column=1, value='전체 평균')
        ws.cell(row=cur, column=4, value=f'=SUBTOTAL(1,D4:D{last})')
        cur += 1
    ws.cell(row=cur, column=1, value='총합계')
    ws.cell(row=cur, column=5, value=f'=SUBTOTAL(9,E4:E{last})')
    return cur


def s_t09a(wb):
    subtotal_layout(wb.active)


N_REG = len(REGION)
task(9, 'a', '지역별 금액 합계', '‘분석작업’ 시트의 판매 실적 표에 다음 지시사항에 따라 정렬과 부분합을 실행하십시오.',
     ['‘지역’을 기준으로 오름차순 정렬하고, 같은 지역 안에서는 ‘금액’을 기준으로 내림차순 정렬하시오.',
      '지역별 ‘금액’의 합계를 부분합으로 계산하시오.'],
     [C('value', '정렬된 금액 순서', 6, range=f'E4:E{4 + N_REG + 3}', expected='auto'),
      C('formulaAny', '부분합 합계(SUBTOTAL 9)', 6, range=f'A4:E{6 + N_REG + 3}', contains='SUBTOTAL(9,', min=4),
      C('outline', '부분합 윤곽', 4, level=1),
      C('value', '총합계 금액', 4, range=f'E{4 + N_REG + 3}', expected='auto')],
     '표 안 셀 선택 → 데이터 → 정렬 → 첫째 기준 지역(오름차순), 기준 추가 → 금액(내림차순)\n데이터 → 부분합 → 그룹화할 항목 ‘지역’, 사용할 함수 ‘합계’, 계산 항목 ‘금액’만 체크 → 확인',
     '부분합은 정렬된 그룹이 바뀌는 곳마다 요약 행을 넣어요. 왼쪽의 1·2·3 윤곽 단추로 요약만 볼 수도 있어요.',
     build=region_sheet, solve=s_t09a, sheet='분석작업')


def s_t09b(wb):
    subtotal_layout(wb.active, avg=True)


task(9, 'b', '합계와 평균을 겹친 부분합', '‘분석작업’ 시트의 판매 실적 표에 다음 지시사항에 따라 정렬과 부분합을 실행하십시오.',
     ['‘지역’ 오름차순, 같은 지역 안에서는 ‘금액’ 내림차순으로 정렬하시오.',
      '지역별 ‘금액’의 합계를 구한 다음, 지역별 ‘수량’의 평균을 구하시오.',
      '두 번째 부분합은 첫 번째 부분합을 지우지 않고 겹쳐 넣으시오(평균이 합계 위에 오도록).'],
     [C('formulaAny', '금액 합계(SUBTOTAL 9)', 5, range=f'A4:E{4 + N_REG + 8}', contains='SUBTOTAL(9,', min=4),
      C('formulaAny', '수량 평균(SUBTOTAL 1)', 5, range=f'A4:E{4 + N_REG + 8}', contains='SUBTOTAL(1,', min=4),
      C('outline', '부분합이 두 단계로 겹침', 4, level=2),
      C('value', '평균·합계 행의 값(D·E열)', 6, range=f'D4:E{4 + N_REG + 7}', expected='auto')],
     '정렬 후 데이터 → 부분합: 지역, 합계, 금액 → 확인\n다시 데이터 → 부분합: 지역, 평균, 수량(금액 체크 해제), ‘새로운 값으로 대치’ 체크 해제 → 확인',
     '‘새로운 값으로 대치’를 해제하면 앞의 부분합을 남긴 채 새 부분합이 안쪽에 들어가요. 그래서 각 지역에서 평균 행이 요약(합계) 행 위에 와요.',
     build=region_sheet, solve=s_t09b, sheet='분석작업', lv=1)

unit(10, 'B3', '피벗 테이블', '많은 데이터를 행·열·값 필드로 끌어다 놓아 요약표를 만드는 분석작업이에요.',
     ['피벗 테이블 위치', '행·열·필터 필드', '값 필드 계산 방법', '숫자 서식'],
     '피벗 테이블은 삽입 → 피벗 테이블에서 원본 범위와 넣을 위치를 정한 뒤, 필드 목록에서 필드를 행·열·값·필터 영역으로 끌어요. 값 필드는 합계가 기본이고, 값 필드 설정에서 평균·개수 등으로 바꿔요.',
     (['영역', '하는 일'], [['행', '세로로 나열할 항목(예: 지점)'], ['열', '가로로 나열할 항목(예: 분기)'], ['값', '계산할 숫자(예: 매출 합계)'], ['필터', '전체 표를 거를 항목(예: 담당)']]))


def piv_sheet(ws):
    title(ws, '분기별 판매 자료', 'A1')
    table(ws, 3, PIV_HEAD, PIV)
    widths(ws, {'E': 12})


task(10, 'a', '지점×분기 매출 합계', '‘분석작업’ 시트의 판매 자료로 다음 지시사항에 따라 피벗 테이블을 만드십시오.',
     ['원본 데이터는 A3:F15 영역을 사용하고, 피벗 테이블은 같은 시트의 H3 셀에서 시작하시오.',
      '행에는 ‘지점’, 열에는 ‘분기’, 값에는 ‘매출’의 합계를 표시하시오.'],
     [C('pivot', '피벗 테이블 위치 H3', 5, sheet='분석작업', at='H3'),
      C('pivot', '행 ‘지점’·열 ‘분기’', 8, sheet='분석작업', rows=['지점'], cols=['분기']),
      C('pivot', '값 ‘매출’ 합계', 7, sheet='분석작업', data=[['매출', 'sum']])],
     'A3:F15 안 셀 선택 → 삽입 → 피벗 테이블 → ‘기존 워크시트’, 위치 H3\n지점 → 행, 분기 → 열, 매출 → 값(합계)',
     '피벗 테이블은 원본을 바꾸지 않고 요약표만 새로 만들어요. 원본을 고치면 [새로 고침]을 눌러 반영해요.',
     build=piv_sheet, sheet='분석작업', lo_pivot=['지점', '분기', '매출:sum', 'H3'])

task(10, 'b', '필터와 두 값 필드', '‘분석작업’ 시트의 판매 자료로 다음 지시사항에 따라 피벗 테이블을 만드십시오.',
     ['원본 데이터는 A3:F15 영역을 사용하고, 피벗 테이블 보고서는 같은 시트의 H3 셀에서 시작하시오.',
      '필터에는 ‘담당’, 행에는 ‘제품’, 값에는 ‘판매량’의 평균과 ‘매출’의 합계를 차례로 표시하시오.'],
     [C('pivot', '피벗 테이블 위치(H3에서 시작)', 4, sheet='분석작업', at='H3'),
      C('pivot', '필터 ‘담당’', 4, sheet='분석작업', pages=['담당']),
      C('pivot', '행 ‘제품’', 4, sheet='분석작업', rows=['제품']),
      C('pivot', '값 ‘판매량’ 평균, ‘매출’ 합계', 8, sheet='분석작업', data=[['판매량', 'average'], ['매출', 'sum']])],
     '삽입 → 피벗 테이블 → 기존 워크시트 H3\n담당 → 필터, 제품 → 행, 판매량·매출 → 값\n값의 ‘합계 : 판매량’ → 값 필드 설정 → 평균',
     '필터 필드가 있으면 H3에 필터가 놓이고 표 본문은 두 줄 아래에서 시작해요. 값 필드가 두 개면 열에 ‘Σ 값’이 생겨요.',
     build=piv_sheet, sheet='분석작업', lo_pivot=['제품', '', '판매량:average;매출:sum', 'H3', '담당'], lv=1)

unit(11, 'B3', '목표값 찾기·시나리오', '수식의 결과를 원하는 값으로 만드는 입력값을 찾거나(목표값 찾기), 여러 입력값 묶음의 결과를 비교하는(시나리오) 분석작업이에요.',
     ['목표값 찾기', '시나리오 추가', '시나리오 요약 보고서', '이름 정의'],
     '목표값 찾기는 데이터 → 가상 분석 → 목표값 찾기에서 수식 셀·찾는 값·값을 바꿀 셀을 지정해요. 시나리오는 가상 분석 → 시나리오 관리자에서 변경 셀 값을 이름별로 저장하고 요약 보고서로 비교해요.',
     (['기능', '지정할 것'], [['목표값 찾기', '수식 셀, 찾는 값, 값을 바꿀 셀'], ['시나리오', '시나리오 이름, 변경 셀, 변경 값'], ['요약 보고서', '결과 셀']]))


def goal_sheet(ws):
    title(ws, '행사 이익 계산', 'A1')
    rows = [['판매가', 25000], ['판매 수량', 300], ['고정 비용', 2500000], ['개당 원가', 12000], ['이익', '=B3*B4-B5-B6*B4']]
    for i, (k, v) in enumerate(rows):
        ws.cell(row=3 + i, column=1, value=k)
        ws.cell(row=3 + i, column=2, value=v)
    for r in range(3, 8):
        ws[f'B{r}'].number_format = '#,##0'
    widths(ws, {'A': 12, 'B': 14})


def s_t11a(wb):
    wb.active['B4'] = 500


task(11, 'a', '이익 4,000,000원이 되는 수량', '‘분석작업’ 시트의 행사 이익 계산표에서 목표값 찾기를 실행하십시오.',
     ['이익[B7]이 4,000,000이 되려면 판매 수량[B4]이 얼마여야 하는지 목표값 찾기로 구하시오.'],
     [C('value', '판매 수량 B4', 14, range='B4', expected=[500], tol=0.5),
      C('formula', '이익 B7은 수식 그대로', 6, range='B7')],
     '데이터 → 가상 분석 → 목표값 찾기\n수식 셀 B7, 찾는 값 4000000, 값을 바꿀 셀 B4 → 확인 → 확인',
     '이익 = 판매가×수량 − 고정 비용 − 원가×수량이므로, 4,000,000 = 25000×수량 − 2,500,000 − 12000×수량 → 수량 = 500이에요. 목표값 찾기는 이런 계산을 대신해 줘요.',
     build=goal_sheet, solve=s_t11a, sheet='분석작업')

task(11, 'b', '판매가 시나리오', '‘분석작업’ 시트의 행사 이익 계산표에서 시나리오를 만드십시오.',
     ['셀 B3의 이름을 ‘판매가’, 셀 B7의 이름을 ‘이익’으로 정의하시오.',
      '시나리오 ‘가격인상’: 판매가를 28000으로, 시나리오 ‘가격인하’: 판매가를 22000으로 설정하시오.',
      '시나리오 요약 보고서를 ‘분석작업’ 시트 앞에 만드시오(결과 셀은 B7).'],
     [C('name', '이름 ‘판매가’', 3, name='판매가', ref='B3'), C('name', '이름 ‘이익’', 3, name='이익', ref='B7'),
      C('scenario', '시나리오 ‘가격인상’·‘가격인하’', 8, sheet='분석작업', names=['가격인상', '가격인하'], cells=['B3']),
      C('sheet', '‘시나리오 요약’ 시트', 6, name='시나리오 요약')],
     'B3 선택 → 이름 상자에 판매가, B7 → 이익\n데이터 → 가상 분석 → 시나리오 관리자 → 추가: 가격인상, 변경 셀 B3 → 값 28000\n추가: 가격인하, B3 → 22000\n요약 → 시나리오 요약, 결과 셀 B7 → 확인',
     '이름을 먼저 정의해 두면 요약 보고서에 셀 주소 대신 ‘판매가’, ‘이익’이 보여 읽기 쉬워요. 요약 보고서는 새 시트로 만들어져요.',
     build=goal_sheet, sheet='분석작업', noref=True, lv=1)

# ───────────────────────────── B4 기타작업 ─────────────────────────────
unit(12, 'B4', '차트', '표 데이터로 차트를 만들고 제목·범례·데이터 레이블·보조 축 같은 요소를 지정하는 기타작업이에요.',
     ['차트 종류(묶은 세로 막대형 등)', '차트 제목', '범례 위치', '데이터 레이블', '혼합 차트·보조 축(1급)'],
     '차트는 데이터를 고른 뒤 삽입 → 차트에서 만들고, 차트 요소(+) 단추나 [차트 디자인] 탭에서 제목·범례·데이터 레이블을 지정해요. 계열의 차트 종류를 바꾸려면 [차트 종류 변경] → 혼합에서 계열마다 종류와 보조 축을 정해요.',
     (['지시', '어디서'], [['차트 제목', '차트 요소(+) → 차트 제목'], ['범례 아래쪽', '차트 요소 → 범례 → 아래쪽'], ['데이터 레이블(값)', '계열 선택 → 데이터 레이블 추가'], ['보조 축', '차트 종류 변경 → 혼합 → 보조 축 체크']]))


def chart_sheet(ws):
    title(ws, '지역별 월 판매량', 'A1')
    table(ws, 3, CHART_HEAD, CHART)


def s_t12a(wb):
    ws = wb.active
    ch = BarChart()
    ch.type, ch.grouping = 'col', 'clustered'
    ch.title = '지역별 월 판매량'
    ch.add_data(Reference(ws, min_col=2, max_col=4, min_row=3, max_row=9), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=4, max_row=9))
    ch.legend.position = 'b'
    ws.add_chart(ch, 'F3')


task(12, 'a', '묶은 세로 막대형 차트', '‘기타작업’ 시트의 판매량 표로 다음 지시사항에 따라 차트를 만드십시오.',
     ['A3:D9 영역으로 ‘묶은 세로 막대형’ 차트를 만들어 F3 셀 근처에 놓으시오.',
      '차트 제목은 ‘지역별 월 판매량’으로 지정하시오.',
      '범례는 아래쪽에 표시하시오.'],
     [C('chart', '묶은 세로 막대형', 6, kind='barChart', barDir='col', grouping='clustered'),
      C('chart', '계열 3개(서울·부산·대구)', 4, kind='barChart', series=3, refs=['B4:B9', 'C4:C9', 'D4:D9']),
      C('chart', '차트 제목', 5, title='지역별 월 판매량'),
      C('chart', '범례 아래쪽', 5, legend='b')],
     'A3:D9 선택 → 삽입 → 세로 또는 가로 막대형 → 묶은 세로 막대형\n차트 제목 클릭 → ‘지역별 월 판매량’ 입력\n차트 요소(+) → 범례 → 아래쪽',
     '첫 행(월·서울·부산·대구)과 첫 열(1월~6월)을 함께 골라야 범례와 가로 축 이름이 바르게 붙어요.',
     build=chart_sheet, solve=s_t12a, sheet='기타작업')


def s_t12b(wb):
    from openpyxl.chart.label import DataLabelList
    ws = wb.active
    bar = BarChart()
    bar.type, bar.grouping = 'col', 'clustered'
    bar.title = '지역별 월 판매량'
    bar.add_data(Reference(ws, min_col=3, max_col=4, min_row=3, max_row=9), titles_from_data=True)
    bar.set_categories(Reference(ws, min_col=1, min_row=4, max_row=9))
    line = LineChart()
    line.add_data(Reference(ws, min_col=2, min_row=3, max_row=9), titles_from_data=True)
    line.y_axis.axId = 200
    line.y_axis.crosses = 'max'
    line.dataLabels = DataLabelList()
    line.dataLabels.showVal = True
    bar += line
    ws.add_chart(bar, 'F3')


task(12, 'b', '혼합 차트와 보조 축', '‘기타작업’ 시트의 판매량 표로 다음 지시사항에 따라 차트를 만드십시오.',
     ['A3:D9 영역으로 ‘묶은 세로 막대형’ 차트를 만들고, 차트 제목을 ‘지역별 월 판매량’으로 지정하시오.',
      '‘서울’ 계열의 차트 종류를 ‘꺾은선형’으로 바꾸고 보조 세로 축에 표시하시오.',
      '‘서울’ 계열에만 데이터 레이블(값)을 표시하시오.'],
     [C('chart', '막대형+꺾은선형 혼합', 6, combo=['barChart', 'lineChart']),
      C('chart', '보조 세로 축', 5, secondary=True),
      C('chart', '데이터 레이블(값)', 5, dataLabels=True),
      C('chart', '차트 제목', 4, title='지역별 월 판매량')],
     'A3:D9 → 묶은 세로 막대형 → 제목 입력\n차트 선택 → 차트 디자인 → 차트 종류 변경 → 혼합 → 서울: 꺾은선형, 보조 축 체크\n서울 꺾은선 클릭 → 차트 요소(+) → 데이터 레이블',
     '값의 크기가 다른 계열을 보조 축에 올리면 두 계열을 함께 비교하기 쉬워요. 데이터 레이블은 선택한 계열에만 붙어요.',
     build=chart_sheet, solve=s_t12b, sheet='기타작업', lv=1)

unit(13, 'B4', '매크로', '반복 작업을 매크로로 기록하고, 도형·단추에 연결해 실행하는 기타작업이에요.',
     ['매크로 기록', '양식 컨트롤 단추', '매크로 연결', '.xlsm으로 저장'],
     '매크로는 개발 도구 → 매크로 기록으로 작업을 기록해요(개발 도구 탭이 없으면 파일 → 옵션 → 리본 사용자 지정에서 켜요). 단추(양식 컨트롤)를 그리면 연결할 매크로를 고르는 창이 떠요. 매크로가 든 파일은 ‘Excel 매크로 사용 통합 문서(*.xlsm)’로 저장해야 해요.',
     (['순서', '할 일'], [['1', '개발 도구 → 매크로 기록 → 이름 입력'], ['2', '작업한 뒤 기록 중지'], ['3', '개발 도구 → 삽입 → 단추(양식 컨트롤) → 매크로 연결'], ['4', '단추 텍스트 바꾸기, .xlsm으로 저장']]))


def macro_sheet(ws):
    title(ws, '지역별 월 판매량', 'A1')
    table(ws, 3, CHART_HEAD + ['합계'], [r + [None] for r in CHART])


MAC_SUM = [sum(r[1:]) for r in CHART]
task(13, 'a', '합계·서식 매크로와 단추', '‘기타작업’ 시트에서 다음 지시사항에 따라 매크로를 만들고 실행하십시오.',
     ['E4:E9 영역에 월별 합계를 구하는 매크로 ‘합계’를 만드시오(SUM 함수 사용).',
      '개발 도구 → 삽입 → 양식 컨트롤의 ‘단추’를 G3 셀 근처에 그리고 텍스트를 ‘합계’로 바꾼 뒤 ‘합계’ 매크로를 연결하시오.',
      'A3:E3 영역에 채우기 색 ‘표준 색 - 노랑’을 적용하는 매크로 ‘서식’을 만들고, 텍스트가 ‘서식’인 단추를 G6 셀 근처에 그려 연결하시오.',
      '두 단추를 눌러 매크로를 실행한 뒤 ‘Excel 매크로 사용 통합 문서(*.xlsm)’로 저장해 올리시오.'],
     [C('macro', '매크로 파일(.xlsm)', 2),
      C('macro', '‘합계’ 단추에 ‘합계’ 매크로', 4, button='합계', name='합계'),
      C('macro', '‘서식’ 단추에 ‘서식’ 매크로', 4, button='서식', name='서식'),
      C('value', '합계 결과 E4:E9', 4, range='E4:E9', expected=MAC_SUM), C('formula', '합계는 SUM 수식', 2, range='E4:E9', funcs=['SUM']),
      C('fill', 'A3:E3 노랑', 4, range='A3:E3', color=YELLOW)],
     '개발 도구 → 매크로 기록 → 이름 ‘합계’ → E4:E9 선택 → `=SUM(B4:D4)` 입력 후 Ctrl+Enter → 기록 중지\n개발 도구 → 삽입 → 단추(양식 컨트롤) → G3 근처에 그리기 → ‘합계’ 매크로 선택 → 단추 텍스트를 ‘합계’로\n같은 방법으로 ‘서식’ 매크로(A3:E3 채우기 노랑)와 ‘서식’ 단추\n두 단추 실행 → 다른 이름으로 저장 → Excel 매크로 사용 통합 문서(*.xlsm)',
     '매크로 기록 중에는 클릭한 셀까지 모두 기록되니 필요한 동작만 해요. 매크로가 든 파일을 .xlsx로 저장하면 매크로가 사라져요.',
     build=macro_sheet, sheet='기타작업', noref=True, macro=True)

# ───────────────────────────── 1급 전용 ─────────────────────────────
unit(14, 'B2', '배열 수식', '여러 셀을 한꺼번에 계산하는 배열 수식으로 조건별 개수·합계·최댓값·평균을 구하는 계산작업이에요(1급만).',
     ['SUM((조건)*(값))', '조건 개수 SUM((조건)*1)', 'MAX·AVERAGE(IF())', 'Ctrl+Shift+Enter'],
     '배열 수식은 범위끼리 한꺼번에 계산한 뒤 결과를 모아요. (조건)은 참이면 1, 거짓이면 0이 되므로 (조건)*(값)을 SUM하면 조건에 맞는 값만 더해져요. 수식을 다 쓰고 Ctrl+Shift+Enter를 누르면 { }로 묶인 배열 수식이 돼요.',
     (['구할 것', '배열 수식'], [['조건 개수', '{=SUM(($C$4:$C$15=H4)*1)}'], ['조건 합계', '{=SUM(($C$4:$C$15=H4)*$E$4:$E$15)}'], ['조건 최댓값', '{=MAX(($C$4:$C$15=H4)*$E$4:$E$15)}'], ['조건 평균', '{=AVERAGE(IF($C$4:$C$15=H4,$F$4:$F$15))}']]), level=1)


def staff_sheet(ws):
    title(ws, '직원 급여 현황', 'A1')
    table(ws, 3, STAFF_HEAD, STAFF)
    table(ws, 3, ['부서', '인원', '기본급 합계', '최대 기본급', '평균 수당'], [['개발', None, None, None, None], ['영업', None, None, None, None], ['인사', None, None, None, None]], left=8)
    for r in range(4, 16):
        for c in 'EF':
            ws[f'{c}{r}'].number_format = '#,##0'
    widths(ws, {'E': 12, 'F': 10, 'J': 13, 'K': 13, 'L': 12})


def s_t14a(wb):
    ws = wb.active
    for r in range(4, 7):
        ws[f'I{r}'] = ArrayFormula(f'I{r}', f'=SUM(($C$4:$C$15=H{r})*1)')
        ws[f'J{r}'] = ArrayFormula(f'J{r}', f'=SUM(($C$4:$C$15=H{r})*$E$4:$E$15)')


task(14, 'a', '부서별 인원·합계', '‘계산작업’ 시트의 직원 급여 현황에서 배열 수식으로 다음 값을 구하십시오.',
     ['인원[I4:I6]: 부서별 인원수를 구하시오. (SUM 함수를 사용한 배열 수식)',
      '기본급 합계[J4:J6]: 부서별 기본급 합계를 구하시오. (SUM 함수를 사용한 배열 수식)'],
     [C('value', '부서별 인원', 5, range='I4:I6', expected='auto'), C('array', '인원 배열 수식', 4, range='I4:I6'), C('formula', '인원 SUM', 1, range='I4:I6', funcs=['SUM']),
      C('value', '부서별 기본급 합계', 5, range='J4:J6', expected='auto'), C('array', '합계 배열 수식', 4, range='J4:J6'), C('formula', '합계 SUM', 1, range='J4:J6', funcs=['SUM'])],
     'I4: `=SUM(($C$4:$C$15=H4)*1)` 입력 후 Ctrl+Shift+Enter → I6까지 채우기\nJ4: `=SUM(($C$4:$C$15=H4)*$E$4:$E$15)` 입력 후 Ctrl+Shift+Enter → J6까지',
     '($C$4:$C$15=H4)는 부서가 같으면 1, 다르면 0인 배열이에요. 1을 곱해 더하면 인원, 기본급을 곱해 더하면 합계가 돼요.',
     build=staff_sheet, solve=s_t14a, sheet='계산작업', lv=1)


def s_t14b(wb):
    ws = wb.active
    for r in range(4, 7):
        ws[f'K{r}'] = ArrayFormula(f'K{r}', f'=MAX(($C$4:$C$15=H{r})*$E$4:$E$15)')
        ws[f'L{r}'] = ArrayFormula(f'L{r}', f'=ROUND(AVERAGE(IF($C$4:$C$15=H{r},$F$4:$F$15)),-3)')


task(14, 'b', '부서별 최댓값·평균', '‘계산작업’ 시트의 직원 급여 현황에서 배열 수식으로 다음 값을 구하십시오.',
     ['최대 기본급[K4:K6]: 부서별 가장 큰 기본급을 구하시오. (MAX 함수를 사용한 배열 수식)',
      '평균 수당[L4:L6]: 부서별 수당의 평균을 천 단위로 반올림해 구하시오. (ROUND, AVERAGE, IF 함수를 사용한 배열 수식)'],
     [C('value', '최대 기본급', 5, range='K4:K6', expected='auto'), C('array', '최대 배열 수식', 3, range='K4:K6'), C('formula', 'MAX 사용', 2, range='K4:K6', funcs=['MAX']),
      C('value', '평균 수당', 5, range='L4:L6', expected='auto'), C('array', '평균 배열 수식', 3, range='L4:L6'), C('formula', 'ROUND·AVERAGE·IF 사용', 2, range='L4:L6', funcs=['ROUND', 'AVERAGE', 'IF'])],
     'K4: `=MAX(($C$4:$C$15=H4)*$E$4:$E$15)` → Ctrl+Shift+Enter → K6까지\nL4: `=ROUND(AVERAGE(IF($C$4:$C$15=H4,$F$4:$F$15)),-3)` → Ctrl+Shift+Enter → L6까지',
     '평균은 (조건)*값으로 하면 0이 함께 평균에 들어가 틀려요. IF(조건, 값)으로 조건에 맞는 값만 남겨(나머지는 FALSE) AVERAGE해요.',
     build=staff_sheet, solve=s_t14b, sheet='계산작업', lv=1)

unit(15, 'B2', '사용자 정의 함수', 'VBA로 함수(Function)를 직접 만들어 셀에서 쓰는 계산작업이에요(1급만).',
     ['Public Function', 'If … ElseIf … Else', 'Select Case', '셀에서 사용자 정의 함수 쓰기'],
     '개발 도구 → Visual Basic(Alt+F11) → 삽입 → 모듈에서 Public Function 함수이름(인수) … End Function으로 함수를 만들어요. 함수 안에서 함수이름 = 값 으로 결과를 돌려주고, 시트에서는 =함수이름(셀)처럼 써요. 파일은 .xlsm으로 저장해요.',
     (['VBA', '뜻'], [['Public Function fn등급(점수)', '함수 시작(인수: 점수)'], ['If 점수 >= 90 Then … ElseIf … Else … End If', '조건에 따라 나누기'], ['fn등급 = "A"', '결과 돌려주기'], ['End Function', '함수 끝']]), level=1)


def udf_sheet(ws):
    title(ws, '1학기 성적 현황', 'A1')
    table(ws, 3, SCORE_HEAD + ['등급'], [r + [None] for r in SCORE])


def grade(m, f):
    avg = (m + f) / 2
    return 'A' if avg >= 90 else 'B' if avg >= 80 else 'C' if avg >= 70 else 'D'


task(15, 'a', 'fn등급 함수 만들기', '‘계산작업’ 시트의 성적 표에서 사용자 정의 함수로 등급을 구하십시오.',
     ['사용자 정의 함수 ‘fn등급’을 만들어 등급[H4:H15]을 표시하시오.',
      '‘fn등급’은 중간과 기말을 인수로 받아, 두 점수의 평균이 90 이상이면 "A", 80 이상이면 "B", 70 이상이면 "C", 그 밖에는 "D"를 돌려주시오.',
      'If 문을 사용하고, 파일은 ‘Excel 매크로 사용 통합 문서(*.xlsm)’로 저장해 올리시오.'],
     [C('macro', '매크로 파일(.xlsm)', 4),
      C('formula', 'H4:H15에 fn등급 사용', 6, range='H4:H15', funcs=['FN등급']),
      C('value', '등급 결과', 10, range='H4:H15', expected=[grade(r[3], r[4]) for r in SCORE])],
     'Alt+F11 → 삽입 → 모듈 → 아래 코드 입력\n`Public Function fn등급(중간, 기말)` / `평균 = (중간 + 기말) / 2`\n`If 평균 >= 90 Then` `fn등급 = "A"` `ElseIf 평균 >= 80 Then` `fn등급 = "B"` `ElseIf 평균 >= 70 Then` `fn등급 = "C"` `Else` `fn등급 = "D"` `End If`\n`End Function` → 시트의 H4에 `=fn등급(D4,E4)` → H15까지 채우기 → .xlsm으로 저장',
     '사용자 정의 함수는 함수 이름에 값을 넣어 결과를 돌려줘요. 셀에서 쓰려면 일반 모듈에 Public Function으로 만들어야 해요.',
     build=udf_sheet, sheet='계산작업', noref=True, macro=True, lv=1)

# ───────────────────────────── B5 데이터베이스 실무(액세스, 1급) — 객관식 ─────────────────────────────
unit(16, 'B5', 'DB 구축(테이블·관계)', '액세스 테이블의 필드 속성과 관계 설정을 실기 시험 지시사항대로 고르는 단원이에요(1급만, 객관식).',
     ['필드 속성 설정값', '입력 마스크', '유효성 검사 규칙', '관계와 참조 무결성'],
     '실기의 DB 구축은 테이블 디자인 보기에서 필드 속성을 지시사항대로 바꾸고, 관계 창에서 테이블을 연결하는 작업이에요. 액세스 파일은 브라우저에서 열 수 없어, 여기서는 지시사항에 맞는 설정값을 고르는 객관식으로 연습해요.',
     (['지시사항', '설정할 속성'], [['반드시 입력되도록', '필수 → 예'], ['중복 값이 없도록', '인덱스 → 예(중복 불가능)'], ['새 레코드에 오늘 날짜', '기본값 → Date()'], ['1~100만 입력', '유효성 검사 규칙 → Between 1 And 100']]), level=1, kind='choice')

DBQ = [
    (16, 'a', '오늘 날짜 기본값', '[주문] 테이블의 ‘주문일’ 필드에 새 레코드를 추가하면 **오늘 날짜**가 자동으로 입력되도록 하려고 합니다. 설정으로 옳은 것은 무엇입니까?',
     ['기본값 속성에 Date() 입력', '형식 속성에 Date() 입력', '유효성 검사 규칙에 =Date() 입력', '입력 마스크에 0000-00-00 입력'], 0,
     ['기본값은 새 레코드에 미리 들어갈 값이에요(정답).', '형식은 보이는 모양만 정해요.', '유효성 검사 규칙에 쓰면 오늘 날짜만 입력할 수 있게 돼요.', '입력 마스크는 입력 모양을 정할 뿐 값을 넣지 않아요.'],
     '기본값에 Date()를 넣으면 새 레코드의 날짜가 오늘로 채워져요. Now()는 날짜와 시간을 함께 넣어요.'),
    (16, 'b', '중복 없는 필드', '[회원] 테이블의 ‘전화번호’ 필드에 **같은 값이 두 번 입력되지 않도록** 하려고 합니다. 설정으로 옳은 것은 무엇입니까?',
     ['필수 → 예', '인덱스 → 예(중복 불가능)', '인덱스 → 예(중복 가능)', '빈 문자열 허용 → 아니요'], 1,
     ['필수는 빈 값을 막을 뿐 중복은 막지 않아요.', '중복 값을 막아요(정답).', '중복 가능 인덱스는 검색만 빠르게 해요.', '빈 문자열("")만 막아요.'],
     '인덱스 → 예(중복 불가능)는 기본키가 아닌 필드에서도 중복 입력을 막아요.'),
    (16, 'c', '관계 설정', '[고객]과 [주문]을 ‘고객번호’로 일대다 관계를 맺고, [고객]의 고객번호를 바꾸면 [주문]의 고객번호도 **함께 바뀌도록** 하려고 합니다. 관계 편집 창의 설정으로 옳은 것은 무엇입니까?',
     ['항상 참조 무결성 유지 + 관련 필드 모두 업데이트', '항상 참조 무결성 유지 + 관련 레코드 모두 삭제', '조인 유형만 2번으로 바꾼다', '관계를 맺지 않고 쿼리에서만 연결한다'], 0,
     ['참조 무결성을 켜고 ‘관련 필드 모두 업데이트’를 체크해요(정답).', '이 설정은 고객을 지울 때 관련 주문도 지워요.', '조인 유형은 쿼리에서 어떤 레코드를 보일지 정할 뿐이에요.', '그러면 함께 바뀌지 않아요.'],
     '‘관련 필드 모두 업데이트’는 기본키를 바꿀 때 외래키를, ‘관련 레코드 모두 삭제’는 기본 레코드를 지울 때 관련 레코드를 함께 처리해요. 둘 다 참조 무결성을 켜야 고를 수 있어요.'),
]
unit(17, 'B5', '조회·처리 쿼리', '실기의 조회 및 처리 기능 구현(선택·매개 변수·크로스탭·업데이트 쿼리)을 SQL로 연습하는 단원이에요(1급만, 객관식).',
     ['선택 쿼리 SQL', '매개 변수 쿼리', '크로스탭 쿼리', '업데이트·테이블 만들기 쿼리'],
     '쿼리 디자인에서 만든 쿼리는 SQL 보기로 확인할 수 있어요. 실기에서는 조건·정렬·그룹화를 지시사항대로 지정하고, 업데이트 쿼리처럼 데이터를 바꾸는 쿼리는 실행(!)까지 해야 해요.',
     (['쿼리', 'SQL 모양'], [['선택', 'SELECT … FROM … WHERE … ORDER BY …'], ['매개 변수', 'WHERE 고객명 Like "*" & [이름 입력] & "*"'], ['업데이트', 'UPDATE 주문 SET 할인율 = 0.1 WHERE …'], ['크로스탭', 'TRANSFORM Sum(…) SELECT … GROUP BY … PIVOT …']]), level=1, kind='choice')
DBQ += [
    (17, 'a', '포함 검색 매개 변수', '고객명에 **입력한 글자가 포함된** 고객을 찾는 매개 변수 쿼리의 조건으로 옳은 것은 무엇입니까?',
     ['Like "*" & [고객명 일부를 입력] & "*"', '= [고객명 일부를 입력]', 'Like [고객명 일부를 입력] & "*"', 'In ([고객명 일부를 입력])'], 0,
     ['앞뒤에 *를 붙여 어디에 있든 찾게 해요(정답).', '정확히 같은 이름만 찾아요.', '입력한 글자로 시작하는 이름만 찾아요.', 'In은 목록의 값과 정확히 같을 때만 찾아요.'],
     '매개 변수 [ ]에 입력한 값을 & 로 *와 이어 붙이면 포함 검색이 돼요.'),
    (17, 'b', '업데이트 쿼리', '[주문] 테이블에서 수량이 100 이상인 주문의 할인율을 **0.1로 바꾸는** SQL은 무엇입니까?',
     ['UPDATE 주문 SET 할인율 = 0.1 WHERE 수량 >= 100;', 'SELECT 할인율 = 0.1 FROM 주문 WHERE 수량 >= 100;', 'UPDATE 주문 WHERE 수량 >= 100 SET 할인율 = 0.1;', 'INSERT INTO 주문 (할인율) VALUES (0.1);'], 0,
     ['UPDATE 테이블 SET 필드 = 값 WHERE 조건 순서예요(정답).', 'SELECT는 값을 바꾸지 않아요.', 'SET이 WHERE보다 먼저 와야 해요.', 'INSERT는 새 레코드를 추가해요.'],
     '업데이트 쿼리는 디자인 보기에서 [업데이트]로 바꾼 뒤 ‘업데이트’ 행에 새 값을 쓰고 실행(!)해요.'),
    (17, 'c', '그룹별 개수와 정렬', '[대여] 테이블에서 도서별 대여 횟수를 구해 **많은 순서로** 보이는 SQL은 무엇입니까?',
     ['SELECT 도서코드, Count(*) AS 대여횟수 FROM 대여 GROUP BY 도서코드 ORDER BY Count(*) DESC;', 'SELECT 도서코드, Count(*) FROM 대여 ORDER BY 도서코드 DESC;', 'SELECT 도서코드, Sum(*) AS 대여횟수 FROM 대여 GROUP BY 도서코드;', 'SELECT DISTINCT 도서코드 FROM 대여 ORDER BY 도서코드;'], 0,
     ['도서코드로 묶어 개수를 세고 내림차순 정렬해요(정답).', 'GROUP BY가 없어 도서별로 세지 못해요.', 'Sum(*)은 쓸 수 없고, 정렬도 없어요.', '중복 없는 도서코드 목록일 뿐이에요.'],
     '요약(Σ) 쿼리에서 묶을 필드는 ‘묶는 방법’, 셀 필드는 ‘개수’로 지정하면 GROUP BY와 Count가 만들어져요.'),
]
unit(18, 'B5', '입력·출력 기능(폼·보고서)', '실기의 입력 및 수정 기능 구현(폼·컨트롤·이벤트)과 보고서 작업을 고르는 단원이에요(1급만, 객관식).',
     ['폼 속성(레코드 원본·기본 보기)', '컨트롤 원본 식', '이벤트 프로시저', '보고서 그룹·누적 합계'],
     '폼·보고서 작업은 속성 시트(F4)에서 지시사항대로 속성 값을 바꾸거나, 컨트롤 원본에 =식을 쓰거나, 단추의 On Click 이벤트에 VBA를 쓰는 작업이에요. 여기서는 지시사항에 맞는 설정·코드를 고르는 객관식으로 연습해요.',
     (['지시사항', '설정'], [['폼에 여러 레코드를 표로', '기본 보기 → 연속 폼'], ['수량×단가 표시', '컨트롤 원본 → =[수량]*[단가]'], ['그룹 안에서 번호 매기기', '컨트롤 원본 =1, 누적 합계 → 그룹'], ['단추로 보고서 미리 보기', 'DoCmd.OpenReport "보고서", acViewPreview']]), level=1, kind='choice')
DBQ += [
    (18, 'a', '폼 기본 보기', '폼의 본문에 **여러 레코드가 한 줄씩 이어서** 보이도록 하려면 폼의 어떤 속성을 바꿉니까?',
     ['기본 보기 → 연속 폼', '기본 보기 → 단일 폼', '레코드 선택기 → 아니요', '탐색 단추 → 아니요'], 0,
     ['연속 폼은 여러 레코드를 이어서 보여 줘요(정답).', '단일 폼은 한 번에 레코드 하나만 보여 줘요.', '레코드 선택기는 왼쪽의 선택 막대예요.', '탐색 단추는 아래쪽 이동 단추예요.'],
     '기본 보기에는 단일 폼·연속 폼·데이터시트·분할 표시 폼이 있어요.'),
    (18, 'b', '그룹 안 순번', '보고서에서 지점 그룹마다 **1, 2, 3 … 순번**이 다시 시작되도록 텍스트 상자를 설정하려고 합니다. 옳은 것은 무엇입니까?',
     ['컨트롤 원본 =1, 누적 합계 → 그룹', '컨트롤 원본 =1, 누적 합계 → 모두', '컨트롤 원본 =[Page], 누적 합계 → 아니요', '컨트롤 원본 =Count(*), 누적 합계 → 그룹'], 0,
     ['그룹마다 1씩 쌓이다가 새 그룹에서 다시 시작해요(정답).', '모두는 보고서 끝까지 이어서 번호가 늘어나요.', '페이지 번호가 보여요.', '그룹의 전체 개수가 모든 행에 보여요.'],
     '=1에 누적 합계를 지정하면 행마다 1씩 더해져 순번이 돼요. ‘그룹’은 그룹마다, ‘모두’는 보고서 전체에서 이어서 쌓여요.'),
    (18, 'c', '단추 클릭 이벤트', '폼의 ‘보고서보기’ 단추(cmd보기)를 누르면 **현재 폼의 고객번호와 같은 레코드만** [고객별주문] 보고서를 미리 보기로 여는 코드로 옳은 것은 무엇입니까?',
     ['DoCmd.OpenReport "고객별주문", acViewPreview, , "고객번호 = \'" & Me.고객번호 & "\'"', 'DoCmd.OpenForm "고객별주문", acViewPreview, , "고객번호 = Me.고객번호"', 'DoCmd.OpenReport "고객별주문", acViewDesign', 'MsgBox "고객별주문", acViewPreview'], 0,
     ['네 번째 인수(Where 조건)에 현재 폼의 값을 이어 붙여요(정답).', '폼을 여는 명령이고, 조건 문자열 안에 Me.고객번호가 글자로 들어가요.', '디자인 보기로 열고 조건도 없어요.', 'MsgBox는 메시지 상자예요.'],
     'DoCmd.OpenReport 보고서, 보기, 필터 이름, Where 조건 순서예요. 문자 값은 작은따옴표로 감싸 & 로 이어 붙여요.'),
]
for n, letter, ttl, stem, opts, ans, why, expl in DBQ:
    task(n, letter, ttl, stem, [], [], '', expl, lv=1, choice=dict(options=opts, answer=ans, why=why))



# ───────────────────────────── 2급 연습 더하기(2차) ─────────────────────────────
from openpyxl.worksheet.datavalidation import DataValidation  # noqa: E402

LGREEN, RED = '92D050', 'FF0000'


def s_t01c(wb):
    ws = wb.active
    ws['A1'].font = Font(name='굴림', size=18, underline='double')
    for row in ws['C4:C11']:
        for c in row:
            c.alignment = Alignment(horizontal='center')
    for row in ws['D4:D11']:
        for c in row:
            c.number_format = 'yyyy"년" m"월" d"일"'
    for row in ws['E4:E11']:
        for c in row:
            c.number_format = '0"개"'
    ws.row_dimensions[3].height = 24


task(1, 'c', '글꼴·날짜 형식·행 높이', '‘기본작업’ 시트의 재고 현황 표를 다음 지시사항에 따라 꾸미십시오.',
     ['A1 셀의 글꼴을 ‘굴림’, 크기 18, 밑줄 ‘이중 밑줄’로 지정하시오.',
      'C4:C11 영역은 가로 가운데 맞춤으로 지정하시오.',
      'D4:D11 영역에 사용자 지정 표시 형식으로 날짜를 표시하시오. [표시 예: 2027-03-02 → 2027년 3월 2일]',
      'E4:E11 영역에 사용자 지정 표시 형식으로 숫자 뒤에 "개"를 표시하시오. [표시 예: 35 → 35개]',
      '3행의 높이를 24로 지정하시오.'],
     [C('font', 'A1 굴림·18·이중 밑줄', 5, range='A1', name='굴림', size=18, underline='double'),
      C('align', 'C4:C11 가운데 맞춤', 3, range='C4:C11', horizontal='center'),
      C('numfmt', 'D4:D11 yyyy"년" m"월" d"일"', 5, range='D4:D11', fmt=['yyyy"년" m"월" d"일"', 'yyyy년 m월 d일', 'yyyy"년"m"월"d"일"']),
      C('numfmt', 'E4:E11 0"개"', 4, range='E4:E11', fmt=['0"개"', '0개', '#"개"', 'General"개"', '#,##0"개"']),
      C('rowheight', '3행 높이 24', 3, row=3, height=24)],
     'A1 선택 → 글꼴 ‘굴림’, 크기 18, Ctrl+1 → 글꼴 → 밑줄 ‘이중’\nC4:C11 → 가운데 맞춤\nD4:D11 → Ctrl+1 → 사용자 지정 `yyyy"년" m"월" d"일"`\nE4:E11 → 사용자 지정 `0"개"`\n3행 머리글 오른쪽 클릭 → 행 높이 → 24',
     'm·d를 한 글자로 쓰면 앞에 0을 붙이지 않아요(3월 2일). mm·dd로 쓰면 03월 02일이 돼요.',
     build=stock_sheet, solve=s_t01c, sheet='기본작업')


def s_t01d(wb):
    ws = wb.active
    dv1 = DataValidation(type='whole', operator='between', formula1='1', formula2='100', showInputMessage=True, promptTitle='입력 범위', prompt='1~100 사이 수량')
    dv1.add('E4:E11')
    dv2 = DataValidation(type='list', formula1='"주변기기,디스플레이,액세서리"', allow_blank=True)
    dv2.add('C4:C11')
    ws.add_data_validation(dv1)
    ws.add_data_validation(dv2)


task(1, 'd', '데이터 유효성 검사', '‘기본작업’ 시트의 재고 현황 표에 다음 지시사항에 따라 데이터 유효성 검사를 지정하십시오.',
     ['E4:E11 영역에는 1부터 100까지의 정수만 입력되도록 제한하시오.',
      'E4:E11 영역의 셀을 선택하면 설명 메시지가 나타나게 하시오. [제목: 입력 범위, 메시지: 1~100 사이 수량]',
      'C4:C11 영역에는 ‘주변기기, 디스플레이, 액세서리’ 중 하나만 목록으로 골라 입력하게 하시오.'],
     [C('dv', 'E4:E11 정수 1~100', 7, range='E4:E11', type='whole', operator='between', formula1='1', formula2='100'),
      C('dv', 'E4:E11 설명 메시지', 5, range='E4:E11', promptTitle='입력 범위', prompt='1~100 사이 수량'),
      C('dv', 'C4:C11 목록', 8, range='C4:C11', type='list', formula1='"주변기기,디스플레이,액세서리"')],
     'E4:E11 → 데이터 → 데이터 유효성 검사 → 설정: 제한 대상 ‘정수’, 해당 범위, 최소값 1, 최대값 100\n설명 메시지 탭: 제목 ‘입력 범위’, 설명 메시지 ‘1~100 사이 수량’\nC4:C11 → 데이터 유효성 검사 → 제한 대상 ‘목록’, 원본에 `주변기기,디스플레이,액세서리` 입력',
     '목록의 원본은 쉼표(,)로 구분해 직접 쓰거나 셀 범위를 지정해요. 유효성 검사는 이미 입력된 값은 검사하지 않고 새로 입력할 때 막아요.',
     build=stock_sheet, solve=s_t01d, sheet='기본작업')


def s_t02c(wb):
    wb.active.conditional_formatting.add('A4:G15', FormulaRule(formula=['OR($D4<60,$E4<60)'], font=Font(bold=True, color='FF' + RED)))


CF_C = ['OR($D4<60,$E4<60)', 'OR($E4<60,$D4<60)', 'OR($D4<=59,$E4<=59)']
task(2, 'c', '하나라도 60점 미만인 행', '‘기본작업’ 시트의 성적 표에 다음 지시사항에 따라 조건부 서식을 지정하십시오.',
     ['A4:G15 영역에서 중간 또는 기말 점수가 60 미만인 행 전체에 글꼴 스타일 ‘굵게’, 글꼴 색 ‘표준 색 - 빨강’을 적용하시오.',
      'OR 함수를 사용한 수식 규칙 한 개로 만드시오.'],
     [C('cf', '적용 범위 A4:G15', 4, range='A4:G15'),
      C('cf', '수식 =OR($D4<60,$E4<60)', 9, range='A4:G15', formula=CF_C),
      C('cf', '굵게·표준 색 빨강', 7, range='A4:G15', formula=CF_C, font={'bold': True, 'color': RED})],
     'A4:G15 선택 → 조건부 서식 → 새 규칙 → 수식 사용 → `=OR($D4<60,$E4<60)`\n서식 → 글꼴 굵게, 색 ‘표준 색 - 빨강’',
     'OR는 조건 가운데 하나만 참이어도 참이에요. 열만 고정($D4)해야 행 전체가 그 행의 점수를 보고 칠해져요.',
     build=score_sheet, solve=s_t02c, sheet='기본작업')


def s_t02d(wb):
    wb.active.conditional_formatting.add('A4:G15', FormulaRule(formula=['MOD(ROW(),2)=0'], fill=PatternFill(bgColor='FF' + LGREEN, fill_type='solid')))


CF_D = ['MOD(ROW(),2)=0', 'ISEVEN(ROW())', 'MOD(ROW(),2)<>1']
task(2, 'd', '짝수 행에 채우기 색', '‘기본작업’ 시트의 성적 표에 다음 지시사항에 따라 조건부 서식을 지정하십시오.',
     ['A4:G15 영역에서 행 번호가 짝수인 행에 채우기 색 ‘표준 색 - 연한 녹색’을 적용하시오.',
      'MOD, ROW 함수를 사용한 수식 규칙 한 개로 만드시오.'],
     [C('cf', '적용 범위 A4:G15', 4, range='A4:G15'),
      C('cf', '수식 =MOD(ROW(),2)=0', 9, range='A4:G15', formula=CF_D),
      C('cf', '채우기 표준 색 연한 녹색', 7, range='A4:G15', formula=CF_D, fill=LGREEN)],
     'A4:G15 선택 → 조건부 서식 → 새 규칙 → 수식 사용 → `=MOD(ROW(),2)=0`\n서식 → 채우기 → ‘표준 색 - 연한 녹색’',
     'ROW()는 그 셀의 행 번호, MOD(수, 2)는 2로 나눈 나머지예요. 나머지가 0이면 짝수 행이에요.',
     build=score_sheet, solve=s_t02d, sheet='기본작업')

ADV_C = [r for r in BOOK if r[2] == '역사' or r[5] >= 20000]


def s_t03c(wb):
    ws = wb.active
    ws['A22'], ws['B22'], ws['A23'], ws['B24'] = '분류', '가격', '역사', '>=20000'
    for j, h in enumerate(BOOK_HEAD):
        ws.cell(row=26, column=1 + j, value=h)
    for i, r in enumerate(ADV_C):
        for j, v in enumerate(r):
            ws.cell(row=27 + i, column=1 + j, value=v)


task(3, 'c', '역사이거나 2만 원 이상', '‘기본작업’ 시트의 도서 대여 현황 표에서 다음 지시사항에 따라 고급 필터를 실행하십시오.',
     ['분류가 ‘역사’이거나 가격이 20000 이상인 행만 추출하시오.',
      '조건은 A22 셀부터 입력하시오.',
      '결과는 A26 셀부터 표시하시오.'],
     [C('value', '조건 범위 A22:B24(다른 행 = 또는)', 6, range='A22:B24', expected=[['분류', '가격'], ['역사', ''], ['', '>=20000']],
        alts=[[['분류', '가격'], ['', '>=20000'], ['역사', '']], [['가격', '분류'], ['', '역사'], ['>=20000', '']], [['가격', '분류'], ['>=20000', ''], ['', '역사']]]),
      C('value', '추출 결과', 11, range=f'A26:F{26 + len(ADV_C)}', expected='auto'),
      C('empty', '조건에 맞지 않는 행은 없음', 3, range=f'A{27 + len(ADV_C)}:F{30 + len(ADV_C)}')],
     'A22에 분류, B22에 가격, A23에 역사, B24에 >=20000 입력(서로 다른 행 = 또는)\n데이터 → 고급 → 다른 장소에 복사, 목록 A3:F19, 조건 A22:B24, 복사 위치 A26',
     '두 조건 중 하나만 만족해도 되면(또는) 조건을 서로 다른 행에 써요. 같은 행에 쓰면 둘 다 만족해야 해요.',
     build=book_sheet, solve=s_t03c, sheet='기본작업')

ADV_D = [r for r in BOOK if '의' in r[1] and r[4] < 30]


def s_t03d(wb):
    ws = wb.active
    ws['A22'], ws['B22'], ws['A23'], ws['B23'] = '도서명', '대여횟수', '*의*', '<30'
    for j, h in enumerate(BOOK_HEAD):
        ws.cell(row=26, column=1 + j, value=h)
    for i, r in enumerate(ADV_D):
        for j, v in enumerate(r):
            ws.cell(row=27 + i, column=1 + j, value=v)


task(3, 'd', '글자가 들어간 도서 찾기', '‘기본작업’ 시트의 도서 대여 현황 표에서 다음 지시사항에 따라 고급 필터를 실행하십시오.',
     ['도서명에 ‘의’가 들어 있으면서 대여횟수가 30 미만인 행만 추출하시오.',
      '조건은 A22 셀부터 입력하시오(만능 문자 * 사용).',
      '결과는 A26 셀부터 표시하시오.'],
     [C('value', '조건 범위 A22:B23', 6, range='A22:B23', expected=[['도서명', '대여횟수'], ['*의*', '<30']], alts=[[['대여횟수', '도서명'], ['<30', '*의*']]]),
      C('value', '추출 결과', 11, range=f'A26:F{26 + len(ADV_D)}', expected='auto'),
      C('empty', '조건에 맞지 않는 행은 없음', 3, range=f'A{27 + len(ADV_D)}:F{30 + len(ADV_D)}')],
     'A22에 도서명, B22에 대여횟수, A23에 `*의*`, B23에 <30 입력\n데이터 → 고급 → 다른 장소에 복사, 조건 A22:B23, 복사 위치 A26',
     '*는 여러 글자를 대신하는 만능 문자예요. *의*는 앞뒤에 무엇이 있든 ‘의’가 들어 있는 글자를 찾아요.',
     build=book_sheet, solve=s_t03d, sheet='기본작업')


def emp_sheet_c(ws):
    title(ws, '사원 실적 현황', 'A1')
    table(ws, 3, EMP_HEAD + ['차이', '비고'], [r + [None, None] for r in EMP])
    ws['A17'], ws['A18'], ws['A19'] = '상반기 최고 점수', '하반기 평균', '기획 하반기 합계'
    widths(ws, {'A': 18})


def s_t04c(wb):
    ws = wb.active
    for r in range(4, 16):
        ws[f'F{r}'] = f'=ABS(E{r}-D{r})'
        ws[f'G{r}'] = f'=IF(E{r}>D{r},"상승",IF(E{r}=D{r},"유지","하락"))'
    ws['D17'] = '=MAX(D4:D15)'
    ws['D18'] = '=ROUNDUP(AVERAGE(E4:E15),1)'
    ws['D19'] = '=SUMIF(C4:C15,"기획",E4:E15)'


task(4, 'c', '차이·상승 여부·최고 점수', '‘계산작업’ 시트의 사원 실적 표에서 다음 값을 함수로 구하십시오.',
     ['차이[F4:F15]: 하반기와 상반기 점수 차이를 양수로 구하시오. (ABS 함수)',
      '비고[G4:G15]: 하반기가 상반기보다 크면 "상승", 같으면 "유지", 작으면 "하락"으로 표시하시오. (IF 함수)',
      '상반기 최고 점수[D17], 하반기 평균을 소수 둘째 자리에서 올림해 첫째 자리까지[D18], 기획 부서 하반기 합계[D19]를 구하시오. (MAX, ROUNDUP, AVERAGE, SUMIF 함수)'],
     [C('value', '차이', 3, range='F4:F15', expected='auto'), C('formula', 'ABS 사용', 2, range='F4:F15', funcs=['ABS']),
      C('value', '비고', 4, range='G4:G15', expected='auto'), C('formula', 'IF 사용', 2, range='G4:G15', funcs=['IF']),
      C('value', '상반기 최고 점수', 2, range='D17', expected='auto'), C('formula', 'MAX 사용', 1, range='D17', funcs=['MAX']),
      C('value', '하반기 평균(올림)', 2, range='D18', expected='auto'), C('formula', 'ROUNDUP·AVERAGE 사용', 1, range='D18', funcs=['ROUNDUP', 'AVERAGE']),
      C('value', '기획 하반기 합계', 2, range='D19', expected='auto'), C('formula', 'SUMIF 사용', 1, range='D19', funcs=['SUMIF'])],
     'F4: `=ABS(E4-D4)`, G4: `=IF(E4>D4,"상승",IF(E4=D4,"유지","하락"))` → 15행까지\nD17: `=MAX(D4:D15)`\nD18: `=ROUNDUP(AVERAGE(E4:E15),1)`\nD19: `=SUMIF(C4:C15,"기획",E4:E15)`',
     'IF 안에 IF를 넣으면 세 가지 이상으로 나눌 수 있어요. ROUNDUP(수, 1)은 소수 첫째 자리까지 남기고 올려요.',
     build=emp_sheet_c, solve=s_t04c, sheet='계산작업')


def exam_sheet_c(ws):
    title(ws, '자격 시험 결과', 'A1')
    table(ws, 3, EXAM_HEAD + ['결과', '등급'], [r + [None, None] for r in EXAM])
    ws['A18'], ws['A19'], ws['A20'] = '총점 160 이상 인원', '서울 필기 평균', '실기 최저 점수'
    ws['I3'] = '[등급표]'
    table(ws, 4, ['총점', '등급'], [[0, 'D'], [130, 'C'], [150, 'B'], [170, 'A']], left=9)
    widths(ws, {'A': 18})


def s_t05c(wb):
    ws = wb.active
    for r in range(4, 16):
        ws[f'G{r}'] = f'=IF(_xlfn.RANK.EQ(F{r},$F$4:$F$15)<=3,"우수","")'
    ws['D18'] = '=COUNTIF(F4:F15,">=160")'
    ws['D19'] = '=AVERAGEIFS(D4:D15,C4:C15,"서울")'
    ws['D20'] = '=MIN(E4:E15)'


task(5, 'c', '상위 3명·조건 인원·최저 점수', '‘계산작업’ 시트의 자격 시험 결과 표에서 다음 값을 함수로 구하십시오.',
     ['결과[G4:G15]: 총점 순위가 3위 안이면 "우수", 아니면 빈칸으로 표시하시오. (IF, RANK.EQ 함수)',
      '총점이 160 이상인 인원[D18]을 구하시오. (COUNTIF 함수)',
      '서울 응시자의 필기 평균[D19]과 실기 최저 점수[D20]를 구하시오. (AVERAGEIFS, MIN 함수)'],
     [C('value', '결과', 5, range='G4:G15', expected='auto'), C('formula', 'IF·RANK.EQ 사용', 3, range='G4:G15', funcs=['IF', 'RANK.EQ']),
      C('value', '160 이상 인원', 3, range='D18', expected='auto'), C('formula', 'COUNTIF 사용', 2, range='D18', funcs=['COUNTIF']),
      C('value', '서울 필기 평균', 3, range='D19', expected='auto'), C('formula', 'AVERAGEIFS 사용', 1, range='D19', funcs=['AVERAGEIFS']),
      C('value', '실기 최저 점수', 2, range='D20', expected='auto'), C('formula', 'MIN 사용', 1, range='D20', funcs=['MIN'])],
     'G4: `=IF(RANK.EQ(F4,$F$4:$F$15)<=3,"우수","")` → G15까지\nD18: `=COUNTIF(F4:F15,">=160")`\nD19: `=AVERAGEIFS(D4:D15,C4:C15,"서울")`\nD20: `=MIN(E4:E15)`',
     'COUNTIF의 조건에 비교 연산자를 쓸 때는 ">=160"처럼 큰따옴표로 묶어요. AVERAGEIFS는 평균 범위를 먼저 쓰고 조건 범위·조건을 짝지어 써요.',
     build=exam_sheet_c, solve=s_t05c, sheet='계산작업')


def s_t07c(wb):
    ws = wb.active
    for r in range(4, 16):
        ws[f'H{r}'] = f'=VLOOKUP(F{r},$I$5:$J$8,2,TRUE)'


task(7, 'c', '구간으로 등급 찾기', '‘계산작업’ 시트의 자격 시험 결과 표에서 등급을 구하십시오.',
     ['등급[H4:H15]: 총점으로 [등급표](I5:J8)에서 등급을 찾아 표시하시오. 등급표의 총점은 그 점수 이상을 뜻합니다(예: 150 이상 170 미만은 B). (VLOOKUP 함수)'],
     [C('value', '등급', 12, range='H4:H15', expected='auto'), C('formula', 'VLOOKUP 사용', 8, range='H4:H15', funcs=['VLOOKUP'])],
     'H4: `=VLOOKUP(F4,$I$5:$J$8,2,TRUE)` → H15까지 채우기',
     'VLOOKUP의 마지막 인수가 TRUE(또는 생략)이면 찾는 값 이하 중 가장 큰 값을 찾아요. 그래서 등급표 첫 열은 오름차순이어야 해요.',
     build=exam_sheet_c, solve=s_t07c, sheet='계산작업')


def mem_sheet_c(ws):
    mem_sheet(ws, ['구분', '가입월', '끝 번호'])


def s_t06c(wb):
    ws = wb.active
    for r in range(4, 12):
        ws[f'F{r}'] = f'=IF(LEFT(A{r},1)="G","일반",IF(LEFT(A{r},1)="S","학생","VIP"))'
        ws[f'G{r}'] = f'=MONTH(C{r})&"월"'
        ws[f'H{r}'] = f'=RIGHT(E{r},4)'


task(6, 'c', '구분·가입월·끝 번호', '‘계산작업’ 시트의 회원 명단에서 다음 값을 함수로 구하십시오.',
     ['구분[F4:F11]: 회원번호의 첫 글자가 "G"면 "일반", "S"면 "학생", 그 밖은 "VIP"로 표시하시오. (IF, LEFT 함수)',
      '가입월[G4:G11]: 가입일의 월 뒤에 "월"을 붙여 "3월"처럼 표시하시오. (MONTH 함수, & 연산자)',
      '끝 번호[H4:H11]: 전화번호의 마지막 네 글자를 표시하시오. (RIGHT 함수)'],
     [C('value', '구분', 5, range='F4:F11', expected='auto'), C('formula', 'IF·LEFT 사용', 2, range='F4:F11', funcs=['IF', 'LEFT']),
      C('value', '가입월', 5, range='G4:G11', expected='auto'), C('formula', 'MONTH 사용', 2, range='G4:G11', funcs=['MONTH']),
      C('value', '끝 번호', 4, range='H4:H11', expected='auto'), C('formula', 'RIGHT 사용', 2, range='H4:H11', funcs=['RIGHT'])],
     'F4: `=IF(LEFT(A4,1)="G","일반",IF(LEFT(A4,1)="S","학생","VIP"))`\nG4: `=MONTH(C4)&"월"`\nH4: `=RIGHT(E4,4)` → 모두 11행까지',
     'LEFT·RIGHT(글자, 개수)는 왼쪽·오른쪽에서 글자를 꺼내요. 숫자처럼 보여도 RIGHT의 결과는 글자예요.',
     build=mem_sheet_c, solve=s_t06c, sheet='계산작업')


def prod_sheet_d(ws):
    order_sheet(ws)
    ws['A16'], ws['A17'], ws['A18'] = '가장 비싼 상품', '주문 수량 합계', '머그컵 주문 건수'


def s_t07d(wb):
    ws = wb.active
    for r in range(4, 14):
        ws[f'C{r}'] = f'=VLOOKUP(B{r},$H$5:$J$9,2,FALSE)'
    ws['D16'] = '=INDEX(I5:I9,MATCH(MAX(J5:J9),J5:J9,0))'
    ws['D17'] = '=SUM(D4:D13)'
    ws['D18'] = '=COUNTIF(C4:C13,"머그컵")'


task(7, 'd', '최댓값의 이름 찾기', '‘계산작업’ 시트의 주문 내역에서 다음 값을 구하십시오.',
     ['상품명[C4:C13]: 상품코드로 [상품표](H5:J9)에서 상품명을 찾아 표시하시오. (VLOOKUP 함수)',
      '[상품표]에서 단가가 가장 비싼 상품의 상품명을 [D16] 셀에 표시하시오. (INDEX, MATCH, MAX 함수)',
      '주문 수량 합계[D17]와 상품명이 머그컵인 주문 건수[D18]를 구하시오. (SUM, COUNTIF 함수)'],
     [C('value', '상품명', 5, range='C4:C13', expected='auto'), C('formula', 'VLOOKUP 사용', 2, range='C4:C13', funcs=['VLOOKUP']),
      C('value', '가장 비싼 상품', 5, range='D16', expected='auto'), C('formula', 'INDEX·MATCH·MAX 사용', 3, range='D16', funcs=['INDEX', 'MATCH', 'MAX']),
      C('value', '수량 합계·머그컵 건수', 3, range='D17:D18', expected='auto'), C('formula', 'COUNTIF 사용', 2, range='D18', funcs=['COUNTIF'])],
     'C4: `=VLOOKUP(B4,$H$5:$J$9,2,FALSE)` → C13까지\nD16: `=INDEX(I5:I9,MATCH(MAX(J5:J9),J5:J9,0))`\nD17: `=SUM(D4:D13)`, D18: `=COUNTIF(C4:C13,"머그컵")`',
     'MAX로 가장 큰 단가를 구하고, MATCH로 그 단가가 몇 번째인지 찾은 뒤, INDEX로 같은 위치의 상품명을 가져와요.',
     build=prod_sheet_d, solve=s_t07d, sheet='계산작업')


def sale_sheet_c(ws):
    sale_sheet(ws)
    ws['A17'], ws['A18'], ws['A19'] = '모니터 최대 수량', '잠실 최소 매출', '홍대 판매 건수'
    ws['H6'], ws['H7'], ws['I6'], ws['I7'], ws['J6'], ws['J7'] = '제품', '모니터', '지점', '잠실', '지점', '홍대'


def s_t08c(wb):
    ws = wb.active
    ws['D17'] = '=DMAX(A3:E15,4,H6:H7)'
    ws['D18'] = '=DMIN(A3:E15,5,I6:I7)'
    ws['D19'] = '=DCOUNT(A3:E15,4,J6:J7)&"건"'


task(8, 'c', '최댓값·최솟값·건수', '‘계산작업’ 시트의 판매 현황에서 다음 값을 구하십시오.',
     ['제품이 모니터인 판매의 최대 수량을 [D17] 셀에 구하시오. 조건은 [H6:H7]을 쓰시오. (DMAX 함수)',
      '지점이 잠실인 판매의 최소 매출을 [D18] 셀에 구하시오. 조건은 [I6:I7]을 쓰시오. (DMIN 함수)',
      '지점이 홍대인 판매 건수를 [D19] 셀에 "4건"처럼 구하시오. 조건은 [J6:J7], 수량 필드를 쓰시오. (DCOUNT 함수, & 연산자)'],
     [C('value', '모니터 최대 수량', 4, range='D17', expected='auto'), C('formula', 'DMAX 사용', 3, range='D17', funcs=['DMAX']),
      C('value', '잠실 최소 매출', 4, range='D18', expected='auto'), C('formula', 'DMIN 사용', 3, range='D18', funcs=['DMIN']),
      C('value', '홍대 판매 건수', 3, range='D19', expected='auto'), C('formula', 'DCOUNT 사용', 3, range='D19', funcs=['DCOUNT'])],
     'D17: `=DMAX(A3:E15,4,H6:H7)`\nD18: `=DMIN(A3:E15,5,I6:I7)`\nD19: `=DCOUNT(A3:E15,4,J6:J7)&"건"`',
     'DCOUNT는 지정한 필드에서 숫자가 든 셀만 세고, DCOUNTA는 비어 있지 않은 셀을 세요. 그래서 DCOUNT에는 숫자 필드(수량)를 지정해요.',
     build=sale_sheet_c, solve=s_t08c, sheet='계산작업')


def region_subtotal(ws, key, order, func, col, word):
    """한 기준 열로 정렬 후 부분합 한 번(모범 풀이용)."""
    rows = sorted(REGION, key=lambda r: (order.index(r[key]), -r[4]))
    for r in range(4, 40):
        for c in range(1, 6):
            ws.cell(row=r, column=c).value = None
    cur = 4
    L = 'ABCDE'[col]
    for g in order:
        start = cur
        for row in [x for x in rows if x[key] == g]:
            for j, v in enumerate(row):
                ws.cell(row=cur, column=1 + j, value=v)
            ws.row_dimensions[cur].outlineLevel = 2
            cur += 1
        ws.cell(row=cur, column=1 + key, value=f'{g} {word}')
        ws.cell(row=cur, column=1 + col, value=f'=SUBTOTAL({func},{L}{start}:{L}{cur - 1})')
        ws.row_dimensions[cur].outlineLevel = 1
        cur += 1
    ws.cell(row=cur, column=1 + key, value='전체 ' + word if word != '요약' else '총합계')
    ws.cell(row=cur, column=1 + col, value=f'=SUBTOTAL({func},{L}4:{L}{cur - 1})')
    return cur


def s_t09c(wb):
    region_subtotal(wb.active, 2, ['샴푸', '세제', '치약'], 4, 3, '최대')


task(9, 'c', '제품별 최대 수량', '‘분석작업’ 시트의 판매 실적 표에 다음 지시사항에 따라 정렬과 부분합을 실행하십시오.',
     ['‘제품’을 기준으로 오름차순 정렬하고, 같은 제품 안에서는 ‘금액’을 기준으로 내림차순 정렬하시오.',
      '제품별 ‘수량’의 최대를 부분합으로 계산하시오.'],
     [C('value', '정렬된 수량과 최대 행', 8, range=f'D4:D{4 + N_REG + 3}', expected='auto'),
      C('formulaAny', '부분합 최대(SUBTOTAL 4)', 7, range=f'A4:E{6 + N_REG + 3}', contains='SUBTOTAL(4,', min=4),
      C('outline', '부분합 윤곽', 5, level=1)],
     '표 안 셀 선택 → 데이터 → 정렬 → 제품(오름차순), 기준 추가 → 금액(내림차순)\n데이터 → 부분합 → 그룹화할 항목 ‘제품’, 사용할 함수 ‘최대’, 계산 항목 ‘수량’만 체크',
     '부분합의 함수는 합계(9)·평균(1)·개수(3)·최대(4)·최소(5) 등을 고를 수 있어요. 수식 안의 SUBTOTAL 번호가 그 함수예요.',
     build=region_sheet, solve=s_t09c, sheet='분석작업')

task(10, 'c', '제품×지점 판매량', '‘분석작업’ 시트의 판매 자료로 다음 지시사항에 따라 피벗 테이블을 만드십시오.',
     ['원본 데이터는 A3:F15 영역을 사용하고, 피벗 테이블은 같은 시트의 H5 셀에서 시작하시오.',
      '행에는 ‘제품’, 열에는 ‘지점’, 값에는 ‘판매량’의 합계를 표시하시오.'],
     [C('pivot', '피벗 테이블 위치 H5', 5, sheet='분석작업', at='H5'),
      C('pivot', '행 ‘제품’·열 ‘지점’', 8, sheet='분석작업', rows=['제품'], cols=['지점']),
      C('pivot', '값 ‘판매량’ 합계', 7, sheet='분석작업', data=[['판매량', 'sum']])],
     '삽입 → 피벗 테이블 → 기존 워크시트 H5\n제품 → 행, 지점 → 열, 판매량 → 값(합계)',
     '행과 열에 어떤 필드를 놓느냐에 따라 같은 자료를 다른 모양으로 요약할 수 있어요.',
     build=piv_sheet, sheet='분석작업', lo_pivot=['제품', '지점', '판매량:sum', 'H5'])


def table_sheet(ws):
    goal_sheet(ws)
    ws['A10'] = '[수량별 이익]'
    ws['A11'], ws['B11'] = '수량', '=B7'
    for i, q in enumerate([300, 400, 500, 600, 700]):
        ws[f'A{12 + i}'] = q
    for r in range(11, 17):
        ws[f'B{r}'].number_format = '#,##0'


def s_t11c(wb):
    ws = wb.active
    for r in range(12, 17):
        ws[f'B{r}'] = f'=$B$3*A{r}-$B$5-$B$6*A{r}'


task(11, 'c', '수량별 이익 데이터 표', '‘분석작업’ 시트의 행사 이익 계산표에서 데이터 표를 만드십시오.',
     ['판매 수량[B4]이 A12:A16의 값으로 바뀔 때 이익[B7]이 어떻게 달라지는지 B12:B16에 데이터 표로 구하시오(B11에는 이익을 가리키는 수식이 있습니다).'],
     [C('value', '수량별 이익 B12:B16', 14, range='B12:B16', expected='auto'),
      C('datatable', '데이터 표(열 입력 셀 B4)', 6, range='B12:B16', r1='B4')],
     'A11:B16 선택 → 데이터 → 가상 분석 → 데이터 표\n‘열 입력 셀’에 B4 → 확인',
     '입력값이 열(세로)로 늘어서 있으면 ‘열 입력 셀’에 바꿀 셀(B4)을 지정해요. 결과는 {=TABLE(,B4)} 배열 수식으로 들어가 일부만 고칠 수 없어요.',
     build=table_sheet, solve=s_t11c, sheet='분석작업', refskip=['datatable'])


def s_t12c(wb):
    ws = wb.active
    ch = LineChart()
    ch.title = '부산 월 판매량'
    ch.add_data(Reference(ws, min_col=3, min_row=3, max_row=9), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=4, max_row=9))
    ch.y_axis.title = '판매량'
    ws.add_chart(ch, 'F3')


task(12, 'c', '꺾은선형 차트와 축 제목', '‘기타작업’ 시트의 판매량 표로 다음 지시사항에 따라 차트를 만드십시오.',
     ['월(A3:A9)과 부산(C3:C9) 데이터로 ‘표식이 있는 꺾은선형’ 차트를 만들어 F3 셀 근처에 놓으시오.',
      '차트 제목은 ‘부산 월 판매량’, 세로 (값) 축 제목은 ‘판매량’으로 지정하시오.'],
     [C('chart', '꺾은선형', 6, kind='lineChart'),
      C('chart', '부산 계열 하나', 5, kind='lineChart', series=1, refs=['C4:C9']),
      C('chart', '차트 제목', 5, title='부산 월 판매량'),
      C('chart', '세로 축 제목', 4, axisTitle='판매량')],
     'A3:A9 선택 → Ctrl을 누른 채 C3:C9 선택 → 삽입 → 꺾은선형 → 표식이 있는 꺾은선형\n제목 입력 → 차트 요소(+) → 축 제목 → 기본 세로 → ‘판매량’',
     '떨어진 범위는 Ctrl을 누른 채 골라요. 꺾은선형은 시간에 따른 변화를 보기에 알맞아요.',
     build=chart_sheet, solve=s_t12c, sheet='기타작업')


def s_t12d(wb):
    from openpyxl.chart import PieChart
    from openpyxl.chart.label import DataLabelList
    ws = wb.active
    pie = PieChart()
    pie.title = '서울 월별 판매 비율'
    pie.add_data(Reference(ws, min_col=2, min_row=3, max_row=9), titles_from_data=True)
    pie.set_categories(Reference(ws, min_col=1, min_row=4, max_row=9))
    pie.dataLabels = DataLabelList()
    pie.dataLabels.showPercent = True
    pie.legend.position = 'r'
    ws.add_chart(pie, 'F3')


task(12, 'd', '원형 차트와 백분율 레이블', '‘기타작업’ 시트의 판매량 표로 다음 지시사항에 따라 차트를 만드십시오.',
     ['월(A3:A9)과 서울(B3:B9) 데이터로 ‘2차원 원형’ 차트를 만들어 F3 셀 근처에 놓으시오.',
      '차트 제목은 ‘서울 월별 판매 비율’로 지정하시오.',
      '데이터 레이블은 ‘백분율’만 표시하고, 범례는 오른쪽에 표시하시오.'],
     [C('chart', '원형 차트(서울 계열)', 6, kind='pieChart', series=1, refs=['B4:B9']),
      C('chart', '차트 제목', 5, title='서울 월별 판매 비율'),
      C('chart', '데이터 레이블 백분율', 5, dataLabels='percent'),
      C('chart', '범례 오른쪽', 4, legend='r')],
     'A3:B9 선택 → 삽입 → 원형 또는 도넛형 → 2차원 원형\n제목 입력 → 차트 요소(+) → 데이터 레이블 → 기타 옵션 → ‘백분율’만 체크(값 해제)\n차트 요소 → 범례 → 오른쪽',
     '원형 차트는 계열 하나의 항목별 비율을 보여 줘요. 데이터 레이블 서식에서 값 대신 백분율을 고르면 전체에서 차지하는 비율이 표시돼요.',
     build=chart_sheet, solve=s_t12d, sheet='기타작업')


# ───────────────────────────── 1급 계산작업 더하기(2차) ─────────────────────────────
def emp_sheet_e(ws):
    title(ws, '사원 실적 현황', 'A1')
    table(ws, 3, EMP_HEAD + ['등급', '부서코드'], [r + [None, None] for r in EMP])
    ws['A17'] = '두 반기 모두 80 이상'
    widths(ws, {'A': 20})


def s_t04e(wb):
    ws = wb.active
    for r in range(4, 16):
        ws[f'F{r}'] = f'=_xlfn.IFS(AVERAGE(D{r}:E{r})>=90,"A",AVERAGE(D{r}:E{r})>=80,"B",TRUE,"C")'
        ws[f'G{r}'] = f'=_xlfn.SWITCH(C{r},"영업","S","기획","P","총무","G")'
    ws['D17'] = '=SUMPRODUCT((D4:D15>=80)*(E4:E15>=80))&"명"'


task(4, 'e', 'IFS·SWITCH·SUMPRODUCT', '‘계산작업’ 시트의 사원 실적 표에서 다음 값을 함수로 구하십시오.',
     ['등급[F4:F15]: 상·하반기 평균이 90 이상이면 "A", 80 이상이면 "B", 그 밖은 "C"로 표시하시오. (IFS, AVERAGE 함수)',
      '부서코드[G4:G15]: 부서가 영업이면 "S", 기획이면 "P", 총무면 "G"로 표시하시오. (SWITCH 함수)',
      '상반기와 하반기가 모두 80 이상인 사원 수를 [D17] 셀에 "3명"처럼 구하시오. (SUMPRODUCT 함수, & 연산자)'],
     [C('value', '등급', 5, range='F4:F15', expected='auto'), C('formula', 'IFS·AVERAGE 사용', 2, range='F4:F15', funcs=['IFS', 'AVERAGE']),
      C('value', '부서코드', 5, range='G4:G15', expected='auto'), C('formula', 'SWITCH 사용', 2, range='G4:G15', funcs=['SWITCH']),
      C('value', '두 반기 모두 80 이상', 4, range='D17', expected='auto'), C('formula', 'SUMPRODUCT 사용', 2, range='D17', funcs=['SUMPRODUCT'])],
     'F4: `=IFS(AVERAGE(D4:E4)>=90,"A",AVERAGE(D4:E4)>=80,"B",TRUE,"C")`\nG4: `=SWITCH(C4,"영업","S","기획","P","총무","G")`\nD17: `=SUMPRODUCT((D4:D15>=80)*(E4:E15>=80))&"명"`',
     'IFS는 (조건, 값) 짝을 앞에서부터 따지고, 마지막의 TRUE는 ‘그 밖의 경우’예요. SUMPRODUCT 안의 (조건)*(조건)은 둘 다 참일 때만 1이 되어 개수가 돼요.',
     build=emp_sheet_e, solve=s_t04e, sheet='계산작업', lv=1)


def exam_sheet_d(ws):
    title(ws, '자격 시험 결과', 'A1')
    table(ws, 3, EXAM_HEAD + ['지역 순위'], [r + [None] for r in EXAM])
    ws['A18'], ws['A19'] = '서울 최고 총점', '필기 표준편차'
    widths(ws, {'A': 16})


def s_t05d(wb):
    ws = wb.active
    for r in range(4, 16):
        ws[f'G{r}'] = f'=COUNTIFS($C$4:$C$15,C{r},$F$4:$F$15,">"&F{r})+1'
    ws['D18'] = '=_xlfn.MAXIFS(F4:F15,C4:C15,"서울")'
    ws['D19'] = '=ROUND(_xlfn.STDEV.S(D4:D15),2)'


task(5, 'd', '지역 안 순위·조건 최댓값·표준편차', '‘계산작업’ 시트의 자격 시험 결과 표에서 다음 값을 함수로 구하십시오.',
     ['지역 순위[G4:G15]: 같은 지역 안에서 총점 순위를 구하시오(총점이 자기보다 큰 사람 수 + 1). (COUNTIFS 함수, & 연산자)',
      '서울 응시자의 최고 총점을 [D18] 셀에 구하시오. (MAXIFS 함수)',
      '필기 점수의 표본 표준편차를 [D19] 셀에 소수 둘째 자리까지 반올림해 구하시오. (ROUND, STDEV.S 함수)'],
     [C('value', '지역 순위', 6, range='G4:G15', expected='auto'), C('formula', 'COUNTIFS 사용', 3, range='G4:G15', funcs=['COUNTIFS']),
      C('value', '서울 최고 총점', 3, range='D18', expected='auto'), C('formula', 'MAXIFS 사용', 2, range='D18', funcs=['MAXIFS']),
      C('value', '필기 표준편차', 4, range='D19', expected='auto', tol=0.005), C('formula', 'ROUND·STDEV.S 사용', 2, range='D19', funcs=['ROUND', 'STDEV.S'])],
     'G4: `=COUNTIFS($C$4:$C$15,C4,$F$4:$F$15,">"&F4)+1` → G15까지\nD18: `=MAXIFS(F4:F15,C4:C15,"서울")`\nD19: `=ROUND(STDEV.S(D4:D15),2)`',
     '조건에 셀 값을 쓸 때는 ">"&F4처럼 비교 연산자와 셀을 & 로 이어요. 같은 지역(C4)이면서 총점이 더 큰 사람 수에 1을 더하면 지역 안 순위가 돼요.',
     build=exam_sheet_d, solve=s_t05d, sheet='계산작업', lv=1)


def mem_sheet_d(ws):
    mem_sheet(ws, ['가입 분기', '생일 표기', '첫 월말'])


def s_t06d(wb):
    ws = wb.active
    for r in range(4, 12):
        ws[f'F{r}'] = f'="Q"&ROUNDUP(MONTH(C{r})/3,0)'
        ws[f'G{r}'] = f'=TEXT(D{r},"yyyy.mm.dd")'
        ws[f'H{r}'] = f'=EOMONTH(C{r},0)'
        ws[f'H{r}'].number_format = 'yyyy-mm-dd'


task(6, 'd', '분기·날짜 글자·월말', '‘계산작업’ 시트의 회원 명단에서 다음 값을 함수로 구하십시오.',
     ['가입 분기[F4:F11]: 가입일의 월로 분기를 구해 "Q1"처럼 표시하시오(1~3월 Q1). (ROUNDUP, MONTH 함수, & 연산자)',
      '생일 표기[G4:G11]: 생년월일을 "1998.05.12" 모양의 글자로 표시하시오. (TEXT 함수)',
      '첫 월말[H4:H11]: 가입한 달의 마지막 날짜를 구하시오(표시 형식은 이미 날짜로 지정되어 있음). (EOMONTH 함수)'],
     [C('value', '가입 분기', 5, range='F4:F11', expected='auto'), C('formula', 'ROUNDUP·MONTH 사용', 2, range='F4:F11', funcs=['ROUNDUP', 'MONTH']),
      C('value', '생일 표기', 5, range='G4:G11', expected='auto'), C('formula', 'TEXT 사용', 2, range='G4:G11', funcs=['TEXT']),
      C('value', '첫 월말', 4, range='H4:H11', expected='auto'), C('formula', 'EOMONTH 사용', 2, range='H4:H11', funcs=['EOMONTH'])],
     'F4: `="Q"&ROUNDUP(MONTH(C4)/3,0)`\nG4: `=TEXT(D4,"yyyy.mm.dd")`\nH4: `=EOMONTH(C4,0)` → 모두 11행까지',
     '월을 3으로 나눠 올리면 분기(1~4)가 돼요. TEXT는 숫자·날짜를 원하는 모양의 글자로 바꾸고, EOMONTH(날짜, 0)은 그달의 마지막 날을 구해요.',
     build=mem_sheet_d, solve=s_t06d, sheet='계산작업', lv=1)


def order_sheet_e(ws):
    order_sheet(ws)
    ws['G3'] = '고객 등급'
    ws['A16'] = '가장 많이 주문한 상품코드'


def s_t07e(wb):
    ws = wb.active
    for r in range(4, 14):
        ws[f'C{r}'] = f'=VLOOKUP(B{r},$H$5:$J$9,2,FALSE)'
        ws[f'E{r}'] = f'=VLOOKUP(B{r},$H$5:$J$9,3,FALSE)'
        ws[f'F{r}'] = f'=D{r}*E{r}'
        ws[f'G{r}'] = f'=LOOKUP(F{r},{{0,100000,200000}},{{"일반","우수","VIP"}})'
    ws['D16'] = '=INDEX(B4:B13,MATCH(MAX(D4:D13),D4:D13,0))'


task(7, 'e', 'LOOKUP과 배열 상수', '‘계산작업’ 시트의 주문 내역에서 다음 값을 구하십시오.',
     ['상품명[C4:C13]·단가[E4:E13]는 [상품표]에서 찾고, 금액[F4:F13]은 수량 × 단가로 구하시오. (VLOOKUP 함수)',
      '고객 등급[G4:G13]: 금액이 200000 이상이면 "VIP", 100000 이상이면 "우수", 그 밖은 "일반"으로 표시하시오. (LOOKUP 함수와 배열 상수 {0,100000,200000})',
      '수량이 가장 많은 주문의 상품코드를 [D16] 셀에 표시하시오. (INDEX, MATCH, MAX 함수)'],
     [C('value', '상품명·단가·금액', 5, range='C4:F13', expected='auto'),
      C('value', '고객 등급', 6, range='G4:G13', expected='auto'), C('formula', 'LOOKUP 사용', 3, range='G4:G13', funcs=['LOOKUP']),
      C('value', '가장 많이 주문한 상품코드', 4, range='D16', expected='auto'), C('formula', 'INDEX·MATCH·MAX 사용', 2, range='D16', funcs=['INDEX', 'MATCH', 'MAX'])],
     'C4: `=VLOOKUP(B4,$H$5:$J$9,2,FALSE)`, E4: `=VLOOKUP(B4,$H$5:$J$9,3,FALSE)`, F4: `=D4*E4`\nG4: `=LOOKUP(F4,{0,100000,200000},{"일반","우수","VIP"})` → 13행까지\nD16: `=INDEX(B4:B13,MATCH(MAX(D4:D13),D4:D13,0))`',
     'LOOKUP(값, 기준 배열, 결과 배열)은 기준 배열에서 값 이하 중 가장 큰 값을 찾아 같은 위치의 결과를 돌려줘요. { } 안에 쉼표로 늘어놓은 것을 배열 상수라고 해요.',
     build=order_sheet_e, solve=s_t07e, sheet='계산작업', lv=1)


_avg = sum(r[4] for r in SALE) / len(SALE)
_q = [r[3] for r in SALE if r[4] >= _avg]
DAVG_ABOVE = round(sum(_q) / len(_q) + 1e-9, 1)  # LibreOffice는 수식 조건의 DAVERAGE를 계산하지 못해(#VALUE!) 파이썬으로 구한다


def sale_sheet_d(ws):
    sale_sheet(ws)
    ws['A17'], ws['A18'] = '평균 이상 매출의 평균 수량', '강남·노트북 매출 합계'
    ws['H6'], ws['I6'], ws['H7'], ws['I7'] = '지점', '제품', '강남', '노트북'


def s_t08d(wb):
    ws = wb.active
    ws['K3'], ws['K4'] = '조건', '=E4>=AVERAGE($E$4:$E$15)'
    ws['D17'] = '=ROUND(DAVERAGE(A3:E15,4,K3:K4),1)'
    ws['D18'] = '=DSUM(A3:E15,5,H6:I7)'


task(8, 'd', '수식 조건의 데이터베이스 함수', '‘계산작업’ 시트의 판매 현황에서 다음 값을 구하십시오.',
     ['매출이 전체 매출 평균 이상인 판매의 평균 수량을 [D17] 셀에 소수 첫째 자리까지 반올림해 구하시오. 조건은 K3:K4에 직접 만들되, K3에는 ‘조건’, K4에는 AVERAGE 함수를 쓴 수식을 입력하시오. (ROUND, DAVERAGE 함수)',
      '지점이 강남이면서 제품이 노트북인 판매의 매출 합계를 [D18] 셀에 구하시오. 조건은 [H6:I7]을 쓰시오. (DSUM 함수)'],
     [C('formula', 'K4 수식 조건(AVERAGE)', 3, range='K4', funcs=['AVERAGE']),
      C('value', '평균 이상 매출의 평균 수량', 7, range='D17', expected=[DAVG_ABOVE]), C('formula', 'ROUND·DAVERAGE 사용', 3, range='D17', funcs=['ROUND', 'DAVERAGE']),
      C('value', '강남·노트북 매출 합계', 5, range='D18', expected='auto'), C('formula', 'DSUM 사용', 2, range='D18', funcs=['DSUM'])],
     'K3에 조건, K4에 `=E4>=AVERAGE($E$4:$E$15)` 입력(첫 데이터 행 기준, 평균 범위 고정)\nD17: `=ROUND(DAVERAGE(A3:E15,4,K3:K4),1)`\nD18: `=DSUM(A3:E15,5,H6:I7)`',
     '수식 조건은 첫 데이터 행(4행)을 기준으로 쓰면 행마다 자동으로 바뀌어 검사돼요. 이때 조건 범위의 첫 칸에는 필드 이름이 아닌 다른 이름을 써요.',
     build=sale_sheet_d, solve=s_t08d, sheet='계산작업', lv=1, refskip=['평균 이상 매출의 평균 수량'])


def macro_sheet_c(ws):
    title(ws, '지역별 월 판매량', 'A1')
    table(ws, 3, CHART_HEAD, CHART + [['평균', None, None, None]])


MAC_AVG = [round(sum(r[k] for r in CHART) / len(CHART), 10) for k in (1, 2, 3)]
task(13, 'c', '평균·서식 매크로와 단추', '‘기타작업’ 시트에서 다음 지시사항에 따라 매크로를 만들고 실행하십시오.',
     ['B10:D10 영역에 지역별 평균을 구하는 매크로 ‘평균’을 만드시오(AVERAGE 함수 사용).',
      '양식 컨트롤의 ‘단추’를 F3 셀 근처에 그리고 텍스트를 ‘평균’으로 바꾼 뒤 ‘평균’ 매크로를 연결하시오.',
      'B4:D10 영역에 표시 형식을 ‘숫자’, 소수 자릿수 1로 지정하는 매크로 ‘서식’을 만들고, 텍스트가 ‘서식’인 단추를 F6 셀 근처에 그려 연결하시오.',
      '두 단추를 눌러 실행한 뒤 .xlsm으로 저장해 올리시오.'],
     [C('macro', '매크로 파일(.xlsm)', 2),
      C('macro', '‘평균’ 단추에 ‘평균’ 매크로', 4, button='평균', name='평균'),
      C('macro', '‘서식’ 단추에 ‘서식’ 매크로', 4, button='서식', name='서식'),
      C('value', '평균 결과 B10:D10', 4, range='B10:D10', expected=MAC_AVG), C('formula', 'AVERAGE 수식', 2, range='B10:D10', funcs=['AVERAGE']),
      C('numfmt', 'B4:D10 소수 한 자리', 4, range='B4:D10', fmt=['0.0', '#,##0.0'])],
     '개발 도구 → 매크로 기록 → ‘평균’ → B10:D10 선택 → `=AVERAGE(B4:B9)` 입력 후 Ctrl+Enter → 기록 중지\n삽입 → 단추(양식 컨트롤) → ‘평균’ 연결 → 텍스트 ‘평균’\n매크로 기록 ‘서식’ → B4:D10 → Ctrl+1 → 숫자, 소수 자릿수 1 → 기록 중지 → 단추 ‘서식’\n두 단추 실행 → .xlsm으로 저장',
     '셀 서식의 ‘숫자’ 범주에서 소수 자릿수 1을 고르면 표시 형식이 0.0이 돼요. 단추 텍스트는 단추를 오른쪽 클릭 → 텍스트 편집으로 바꿔요.',
     build=macro_sheet_c, sheet='기타작업', noref=True, macro=True)


def s_t02e(wb):
    from openpyxl.formatting.rule import DataBarRule, Rule
    from openpyxl.styles.differential import DifferentialStyle
    ws = wb.active
    ws.conditional_formatting.add('E4:E15', DataBarRule(start_type='min', end_type='max', color='FF638EC6'))
    ws.conditional_formatting.add('D4:D15', Rule(type='top10', rank=3, dxf=DifferentialStyle(font=Font(bold=True, color='FF' + RED))))


task(2, 'e', '데이터 막대와 상위 규칙', '‘기본작업’ 시트의 성적 표에 다음 지시사항에 따라 조건부 서식을 지정하십시오.',
     ['E4:E15(기말) 영역에 ‘데이터 막대’의 ‘그라데이션 채우기 - 파랑 데이터 막대’를 적용하시오.',
      'D4:D15(중간) 영역에서 상위 3개 항목의 셀에 글꼴 스타일 ‘굵게’, 글꼴 색 ‘표준 색 - 빨강’을 적용하시오.'],
     [C('cf', 'E4:E15 데이터 막대', 8, range='E4:E15', type='dataBar'),
      C('cf', 'D4:D15 상위 3개 규칙', 7, range='D4:D15', type='top10', rank=3),
      C('cf', '상위 3개 굵게·빨강', 5, range='D4:D15', type='top10', rank=3, font={'bold': True, 'color': RED})],
     'E4:E15 선택 → 홈 → 조건부 서식 → 데이터 막대 → 그라데이션 채우기 → 파랑 데이터 막대\nD4:D15 선택 → 조건부 서식 → 상위/하위 규칙 → 상위 10개 항목 → 개수 3 → 적용할 서식: 사용자 지정 서식 → 굵게, 빨강',
     '데이터 막대는 값의 크기를 셀 안의 막대 길이로 보여 줘요. 상위/하위 규칙은 개수(또는 %)를 정해 큰 값·작은 값에만 서식을 줘요.',
     build=score_sheet, solve=s_t02e, sheet='기본작업', lv=1)


# ───────────────────────────── 2급 분석작업 더하기(4차) ─────────────────────────────
def s_t09d(wb):
    region_subtotal(wb.active, 0, ['남부', '북부', '중부'], 3, 1, '개수')


task(9, 'd', '지역별 담당자 수', '‘분석작업’ 시트의 판매 실적 표에 다음 지시사항에 따라 정렬과 부분합을 실행하십시오.',
     ['‘지역’을 기준으로 오름차순 정렬하고, 같은 지역 안에서는 ‘금액’을 기준으로 내림차순 정렬하시오.',
      '지역별 ‘담당’의 개수를 부분합으로 계산하시오.'],
     [C('value', '정렬된 담당과 개수 행', 8, range=f'B4:B{4 + N_REG + 3}', expected='auto'),
      C('formulaAny', '부분합 개수(SUBTOTAL 3)', 7, range=f'A4:E{6 + N_REG + 3}', contains='SUBTOTAL(3,', min=4),
      C('outline', '부분합 윤곽', 5, level=1)],
     '데이터 → 정렬: 지역(오름차순), 금액(내림차순)\n데이터 → 부분합: 그룹화할 항목 ‘지역’, 사용할 함수 ‘개수’, 계산 항목 ‘담당’만 체크',
     '부분합의 ‘개수’는 비어 있지 않은 셀을 세는 SUBTOTAL(3, …)이라 글자 열(담당)도 셀 수 있어요.',
     build=region_sheet, solve=s_t09d, sheet='분석작업')

Q1 = [['서울', 120, 95], ['부산', 88, 70], ['대구', 64, 51]]
Q2 = [['부산', 92, 77], ['서울', 131, 102], ['광주', 45, 38]]


def consol_sheet(ws):
    title(ws, '분기별 지점 판매', 'A1')
    ws['A3'] = '[1분기]'
    table(ws, 4, ['지점', '노트', '펜'], Q1)
    ws['E3'] = '[2분기]'
    table(ws, 4, ['지점', '노트', '펜'], Q2, left=5)
    ws['A10'] = '[상반기 합계]'
    ws['A11'], ws['B11'], ws['C11'] = '지점', '노트', '펜'


CONSOL = {}
for r in Q1 + Q2:
    a = CONSOL.setdefault(r[0], [0, 0])
    a[0] += r[1]
    a[1] += r[2]


def s_t11d(wb):
    ws = wb.active
    for i, (k, v) in enumerate(CONSOL.items()):
        ws.cell(row=12 + i, column=1, value=k)
        ws.cell(row=12 + i, column=2, value=v[0])
        ws.cell(row=12 + i, column=3, value=v[1])


task(11, 'd', '두 분기 표 통합', '‘분석작업’ 시트에서 데이터 통합을 실행하십시오.',
     ['[1분기](A4:C7)와 [2분기](E4:G7)의 지점별 노트·펜 판매량 합계를 [상반기 합계] 표의 A11 셀부터 통합으로 구하시오.',
      '사용할 레이블은 ‘첫 행’과 ‘왼쪽 열’을 모두 고르시오(두 표의 지점 순서가 달라도 같은 지점끼리 더해짐).'],
     [C('value', '지점별 합계(A12:C15)', 16, range='A12:C15', expected='auto',
        alts=[[[k] + v for k, v in sorted(CONSOL.items())]]),
      C('empty', '그 아래는 비어 있음', 4, range='A16:C17')],
     'A11:C11 선택(머리글 행) → 데이터 → 통합 → 함수 ‘합계’\n참조에 A4:C7 추가, E4:G7 추가 → 사용할 레이블 ‘첫 행’·‘왼쪽 열’ 체크 → 확인',
     '통합은 여러 범위를 같은 항목끼리 합계·평균 등으로 모아요. 왼쪽 열을 레이블로 쓰면 지점 순서가 달라도 같은 지점끼리 더해지고, 처음 나온 순서대로 나열돼요.',
     build=consol_sheet, solve=s_t11d, sheet='분석작업')


# ───────────────────────────── 단원 19: 페이지 설정과 시트 보호(3차) ─────────────────────────────
unit(19, 'B1', '페이지 설정과 시트 보호', '용지 방향·가운데 맞춤·인쇄 제목·머리글/바닥글로 인쇄 모양을 정하고, 시트를 보호하는 기본작업이에요.',
     ['용지 방향·페이지 가운데 맞춤', '인쇄 영역·반복할 행', '머리글·바닥글 코드', '셀 잠금 해제·수식 숨김·시트 보호(1급)'],
     '페이지 설정은 [페이지 레이아웃] 탭 → 페이지 설정 창(오른쪽 아래 작은 단추)에서 페이지·여백·머리글/바닥글·시트 탭으로 정해요. 바닥글의 &[페이지 번호]는 파일 안에서 &P, &[전체 페이지 수]는 &N으로 저장돼요.',
     (['지시', '어디서'], [['용지 방향 가로', '페이지 탭 → 가로'], ['페이지 가운데 맞춤', '여백 탭 → 가로 체크'], ['반복할 행', '시트 탭 → 인쇄 제목 → 반복할 행'], ['바닥글', '머리글/바닥글 탭 → 바닥글 편집']]))


def stock_page(ws):
    stock_sheet(ws)
    for r in range(4, 12):
        ws[f'G{r}'] = f'=E{r}*F{r}'


def s_t19a(wb):
    ws = wb.active
    ws.page_setup.orientation = 'landscape'
    ws.print_options.horizontalCentered = True
    ws.print_title_rows = '3:3'
    ws.print_area = 'A1:G11'


task(19, 'a', '용지 방향·가운데 맞춤·인쇄 제목', '‘기본작업’ 시트를 다음 지시사항에 따라 인쇄하도록 페이지를 설정하십시오.',
     ['용지 방향을 ‘가로’로 지정하시오.',
      '페이지가 가로 방향의 가운데에 인쇄되도록 지정하시오.',
      '3행이 모든 페이지에 반복해서 인쇄되도록 인쇄 제목을 지정하시오.',
      '인쇄 영역을 A1:G11로 지정하시오.'],
     [C('page', '용지 방향 가로', 5, orientation='landscape'), C('page', '페이지 가운데 맞춤(가로)', 5, hcenter=True),
      C('page', '반복할 행 3행', 5, titles='3:3'), C('page', '인쇄 영역 A1:G11', 5, area='A1:G11')],
     '페이지 레이아웃 → 페이지 설정 창 열기 → 페이지 탭: 가로\n여백 탭: 페이지 가운데 맞춤 ‘가로’ 체크\n시트 탭: 인쇄 영역 A1:G11, 반복할 행 $3:$3 → 확인',
     '인쇄 제목의 반복할 행은 행 머리글(3)을 클릭해 $3:$3처럼 지정해요. 인쇄 영역은 [인쇄 영역 → 인쇄 영역 설정]으로도 정할 수 있어요.',
     build=stock_page, solve=s_t19a, sheet='기본작업')


def s_t19b(wb):
    ws = wb.active
    ws.oddFooter.center.text = '&P / &N'
    ws.oddHeader.right.text = '&D'
    ws.print_options.gridLines = True


task(19, 'b', '머리글·바닥글과 눈금선', '‘기본작업’ 시트를 다음 지시사항에 따라 인쇄하도록 페이지를 설정하십시오.',
     ['바닥글 가운데 구역에 ‘페이지 번호 / 전체 페이지 수’가 표시되도록 지정하시오. [표시 예: 1 / 3]',
      '머리글 오른쪽 구역에 인쇄 날짜가 표시되도록 지정하시오.',
      '셀 눈금선이 인쇄되도록 지정하시오.'],
     [C('page', '바닥글 가운데 &[페이지 번호] / &[전체 페이지 수]', 8, footer=['&P', '/', '&N']),
      C('page', '머리글 오른쪽 &[날짜]', 6, header=['&D'], headerAt='right'),
      C('page', '눈금선 인쇄', 6, gridLines=True)],
     '페이지 설정 창 → 머리글/바닥글 탭 → 바닥글 편집 → 가운데 구역: [페이지 번호 삽입] / [전체 페이지 수 삽입]\n머리글 편집 → 오른쪽 구역: [날짜 삽입]\n시트 탭 → 인쇄의 ‘눈금선’ 체크',
     '머리글·바닥글 편집 창의 단추로 넣은 코드는 &[페이지 번호], &[전체 페이지 수], &[날짜]처럼 보이고, 인쇄할 때 실제 값으로 바뀌어요.',
     build=stock_page, solve=s_t19b, sheet='기본작업')


def s_t19c(wb):
    from openpyxl.styles import Protection
    ws = wb.active
    for row in ws['E4:E11']:
        for c in row:
            c.protection = Protection(locked=False)
    for row in ws['G4:G11']:
        for c in row:
            c.protection = Protection(locked=True, hidden=True)
    ws.protection.sheet = True


task(19, 'c', '입력 칸만 열고 시트 보호', '‘기본작업’ 시트를 다음 지시사항에 따라 보호하십시오.',
     ['수량[E4:E11]만 고칠 수 있도록 이 영역의 셀 [잠금]을 해제하시오.',
      '금액[G4:G11]은 수식이 보이지 않도록 셀 [숨김]을 지정하시오.',
      '시트를 보호하시오(암호는 지정하지 않음).'],
     [C('cellprot', 'E4:E11 잠금 해제', 7, range='E4:E11', locked=False),
      C('cellprot', 'G4:G11 수식 숨김', 6, range='G4:G11', hidden=True),
      C('protect', '시트 보호', 7)],
     'E4:E11 → Ctrl+1 → 보호 탭 → ‘잠금’ 체크 해제\nG4:G11 → Ctrl+1 → 보호 탭 → ‘숨김’ 체크\n검토 → 시트 보호 → 확인(암호 없음)',
     '모든 셀은 처음에 [잠금] 상태라, 시트를 보호하면 잠금을 푼 셀만 고칠 수 있어요. [숨김]은 시트를 보호했을 때 수식 입력줄에 수식이 보이지 않게 해요.',
     build=stock_page, solve=s_t19c, sheet='기본작업', lv=1)




# ───────────────────────────────────────── 만들기·검증 ─────────────────────────────────────────

def S(q, options, answer, explain):
    return dict(kind='mcq', q=q, options=options, answer=answer, explain=explain)


# 풀이 도움(선택): 단원마다 같은 디딤돌 질문(엑셀을 처음 쓰는 학생용). 문제 id별로 s1, s2…
HELP = {
    1: [S('셀 서식 창을 바로 여는 바로 가기 키는 무엇일까요?', ['Ctrl+1', 'Ctrl+F', 'Ctrl+S', 'Alt+Enter'], 0, '셀 서식 창(Ctrl+1)에서 표시 형식·맞춤·글꼴·테두리·채우기를 한곳에서 바꿀 수 있어요. 사용자 지정 형식은 표시 형식 탭 → 사용자 지정에 있어요.'),
        S('사용자 지정 표시 형식 `#,##0"원"`에서 큰따옴표로 묶은 "원"은 무슨 뜻일까요?', ['숫자 뒤에 글자 원을 그대로 보여 준다', '숫자를 원 단위로 반올림한다', '숫자를 1000으로 나눈다', '셀 값을 글자로 바꾼다'], 0, '큰따옴표 안의 글자는 그대로 보이는 장식이에요. 값은 숫자 그대로라 계산에 쓸 수 있어요.')],
    2: [S('조건부 서식에서 수식으로 규칙을 만들려면 새 규칙의 어떤 유형을 고를까요?', ['수식을 사용하여 서식을 지정할 셀 결정', '셀 값을 기준으로 모든 셀의 서식 지정', '상위 또는 하위 값만 서식 지정', '고유 또는 중복 값만 서식 지정'], 0, '‘수식을 사용하여 서식을 지정할 셀 결정’을 고르면 =$E4>=80 처럼 원하는 조건을 수식으로 쓸 수 있어요.'),
        S('A4:G15에 서식을 주면서 각 행이 자기 행의 E열 값을 보게 하려면 수식에 무엇을 써야 할까요?', ['$E4', 'E4', 'E$4', '$E$4'], 0, '열 앞에만 $를 붙인 $E4는 오른쪽으로 가도 E열을 보고, 아래로 가면 행 번호가 바뀌어 그 행의 값을 봐요.')],
    3: [S('고급 필터의 조건 범위에서 두 조건을 같은 행에 쓰면 어떤 뜻일까요?', ['두 조건을 모두 만족(그리고)', '두 조건 중 하나만 만족(또는)', '첫 번째 조건만 쓴다', '조건이 무시된다'], 0, '같은 행 = AND(그리고), 다른 행 = OR(또는)이에요.'),
        S('결과를 다른 위치에 표시하려면 고급 필터 창에서 무엇을 골라야 할까요?', ['다른 장소에 복사', '현재 위치에 필터', '동일한 레코드는 하나만', '조건 범위 지우기'], 0, '‘다른 장소에 복사’를 고르고 복사 위치(예: A26)를 지정해요. 목록 범위·조건 범위는 필드 이름 행까지 포함해요.')],
    4: [S('수식을 첫 셀에 만들고 아래로 채울 때 바뀌면 안 되는 범위(예: 기준 금액 G2)는 어떻게 쓸까요?', ['$G$2', 'G2', 'G$', '"G2"'], 0, '$G$2처럼 행·열을 모두 고정하면 복사해도 같은 셀을 가리켜요.'),
        S('IF(조건, 참일 때 값, 거짓일 때 값)에서 빈칸을 나타내는 값은 무엇일까요?', ['""(큰따옴표 두 개)', '0', 'FALSE', '" "(공백 한 칸)'], 0, '""는 아무 글자도 없는 빈 문자열이에요. 공백 한 칸(" ")은 보기에는 비어 보여도 글자가 있는 거예요.')],
    5: [S('RANK.EQ(수, 범위)에서 세 번째 인수를 생략하면 순위는 어떻게 매겨질까요?', ['큰 값이 1위(내림차순)', '작은 값이 1위(오름차순)', '입력한 순서대로', '같은 값은 모두 1위'], 0, '세 번째 인수가 0이거나 생략이면 내림차순(큰 값이 1위), 1이면 오름차순(작은 값이 1위)이에요.'),
        S('COUNTIF에서 "160 이상" 조건은 어떻게 쓸까요?', ['">=160"', '>=160', '"=>160"', '160>='], 0, '비교 연산자가 들어간 조건은 ">=160"처럼 큰따옴표로 묶어요.')],
    6: [S('WEEKDAY(날짜, 2)는 월요일을 몇으로 돌려줄까요?', ['1', '2', '0', '7'], 0, '반환 유형 2는 월요일=1 … 일요일=7이라 CHOOSE의 1~7번째 값(월~일)과 바로 짝지을 수 있어요.'),
        S('MID("G-2301-M", 3, 2)의 결과는 무엇일까요?', ['23', '-2', '2301', 'G-'], 0, 'MID(글자, 시작 위치, 개수): 3번째 글자 2부터 2글자 → 23이에요.')],
    7: [S('VLOOKUP(찾을 값, 범위, 열 번호, FALSE)의 FALSE는 무슨 뜻일까요?', ['정확히 같은 값만 찾는다', '비슷한 값(구간)을 찾는다', '찾는 값이 없으면 0을 돌려준다', '범위를 오름차순으로 정렬한다'], 0, 'FALSE(또는 0)는 정확히 일치하는 값만 찾고, 없으면 #N/A가 나와요. TRUE는 구간(근삿값) 찾기예요.'),
        S('VLOOKUP은 범위의 어느 열에서 찾을 값을 찾을까요?', ['범위의 첫 번째 열', '범위의 마지막 열', '열 번호로 지정한 열', '모든 열'], 0, 'VLOOKUP은 범위의 첫 열에서 찾고, 열 번호 번째 열의 값을 돌려줘요. 그래서 찾을 값이 든 열이 범위의 맨 왼쪽이어야 해요.')],
    8: [S('DSUM(데이터베이스, 필드, 조건 범위)의 첫 인수 ‘데이터베이스’에는 무엇을 넣을까요?', ['필드 이름 행을 포함한 표 전체', '필드 이름 행을 뺀 데이터만', '합계를 낼 열 하나', '조건 범위'], 0, '데이터베이스 함수는 필드 이름으로 열을 알아보므로 3행(필드 이름)부터 넣어요.'),
        S('조건 범위 H3:H4에 ‘지점 / 강남’이 있을 때 DSUM(A3:E15, 5, H3:H4)는 무엇을 구할까요?', ['강남 지점 레코드의 5번째 필드(매출) 합계', '5번째 레코드의 합계', '강남 지점의 개수', '모든 매출의 합계'], 0, '두 번째 인수 5는 표의 5번째 열(매출)이에요. 필드 이름 셀(E3)이나 "매출"로 써도 돼요.')],
    9: [S('부분합을 실행하기 전에 꼭 해야 할 일은 무엇일까요?', ['그룹으로 묶을 필드로 정렬하기', '필터 걸기', '표를 지우고 다시 입력하기', '피벗 테이블 만들기'], 0, '같은 그룹끼리 모여 있어야 그룹마다 요약 행이 한 번씩 들어가요.'),
        S('두 번째 부분합을 앞의 부분합을 남긴 채 더하려면 무엇을 해제할까요?', ['새로운 값으로 대치', '그룹 사이에서 페이지 나누기', '데이터 아래에 요약 표시', '모두 제거'], 0, '‘새로운 값으로 대치’를 해제하면 앞의 부분합이 그대로 남고 새 부분합이 더해져요.')],
    10: [S('피벗 테이블의 값 필드 계산을 합계에서 평균으로 바꾸려면 어디서 할까요?', ['값 필드 설정', '피벗 테이블 옵션', '새로 고침', '필드 목록 닫기'], 0, '값 영역의 필드(예: 합계 : 판매량)를 클릭 → 값 필드 설정에서 평균·개수·최대 등을 골라요.'),
         S('피벗 테이블을 같은 시트의 H3에 만들려면 만들기 창에서 무엇을 골라야 할까요?', ['기존 워크시트, 위치 H3', '새 워크시트', '데이터 모델에 추가', '외부 데이터 원본 사용'], 0, '‘기존 워크시트’를 고르고 위치 칸을 클릭한 뒤 H3 셀을 클릭해요.')],
    11: [S('목표값 찾기 창의 ‘수식 셀’에는 무엇을 넣을까요?', ['결과를 원하는 값으로 만들 수식이 든 셀', '바꿀 입력값 셀', '찾는 값(숫자)', '아무 빈 셀'], 0, '수식 셀 = 결과 셀(예: 이익 B7), 찾는 값 = 원하는 결과(예: 4000000), 값을 바꿀 셀 = 입력값(예: 수량 B4)이에요.'),
         S('가상 분석 기능 가운데 입력값 하나가 바뀔 때 결과를 표로 한꺼번에 보여 주는 것은 무엇일까요?', ['데이터 표', '시나리오 관리자', '목표값 찾기', '통합'], 0, '데이터 표는 입력값 목록에 따른 결과를 표로 채워요. 시나리오는 이름 붙인 입력값 묶음을 비교해요.')],
    12: [S('차트의 범례 위치를 아래쪽으로 바꾸려면 어디서 할까요?', ['차트 요소(+) → 범례 → 아래쪽', '셀 서식 → 맞춤', '페이지 설정 → 여백', '데이터 → 정렬'], 0, '차트를 클릭하면 오른쪽 위에 + 단추(차트 요소)가 나타나요. 제목·범례·데이터 레이블을 여기서 켜고 위치를 골라요.'),
         S('한 계열만 다른 차트 종류로 바꾸려면 어느 메뉴를 쓸까요?', ['차트 종류 변경 → 혼합', '데이터 선택', '행/열 전환', '빠른 레이아웃'], 0, '차트 종류 변경 → 혼합에서 계열마다 차트 종류와 보조 축을 정할 수 있어요.')],
    13: [S('매크로가 든 통합 문서는 어떤 형식으로 저장해야 할까요?', ['Excel 매크로 사용 통합 문서(*.xlsm)', 'Excel 통합 문서(*.xlsx)', 'CSV(쉼표로 분리)', 'PDF'], 0, '.xlsx로 저장하면 매크로가 지워져요. .xlsm으로 저장해야 매크로가 남아요.'),
         S('단추(양식 컨트롤)는 어디에서 삽입할까요?', ['개발 도구 → 삽입 → 양식 컨트롤 → 단추', '삽입 → 도형 → 사각형', '홈 → 셀 스타일', '보기 → 매크로'], 0, '개발 도구 탭이 없으면 파일 → 옵션 → 리본 사용자 지정에서 ‘개발 도구’를 체크해요. 단추를 그리면 매크로 지정 창이 떠요.')],
    14: [S('배열 수식을 입력할 때 누르는 키는 무엇일까요?', ['Ctrl+Shift+Enter', 'Ctrl+Enter', 'Alt+Enter', 'Shift+Enter'], 0, 'Ctrl+Shift+Enter로 입력하면 수식이 { }로 묶여 배열 수식이 돼요. { }를 직접 입력하면 안 돼요.'),
         S('배열 수식에서 ($C$4:$C$15="개발")의 결과는 어떤 모양일까요?', ['행마다 TRUE/FALSE(곱하면 1/0)인 배열', '개발 부서의 인원수 하나', '개발 부서의 기본급 합계', '오류 값'], 0, '조건 비교는 행마다 TRUE·FALSE를 만들고, 곱셈을 하면 1·0으로 바뀌어요. 그래서 (조건)*값을 SUM하면 조건에 맞는 값만 더해져요.')],
    15: [S('사용자 정의 함수는 VBA 편집기의 어디에 만들까요?', ['삽입 → 모듈(표준 모듈)', '시트 코드 창', 'ThisWorkbook', '사용자 정의 폼'], 0, '셀에서 쓰는 함수는 표준 모듈에 Public Function으로 만들어요.'),
         S('Function 안에서 결과를 돌려주는 방법은 무엇일까요?', ['함수 이름 = 값', 'Return 값', 'MsgBox 값', 'Range("A1") = 값'], 0, 'VBA 함수는 함수 이름에 값을 넣어 결과를 돌려줘요. 예: fn등급 = "A"')],
}


HELP[19] = [S('용지 방향·여백·머리글/바닥글·인쇄 제목을 한곳에서 바꾸는 창은 무엇일까요?', ['페이지 설정', '셀 서식', '조건부 서식 규칙 관리자', '이름 관리자'], 0, '[페이지 레이아웃] 탭의 페이지 설정 그룹 오른쪽 아래 작은 단추를 누르면 페이지 설정 창이 열려요.'),
            S('시트를 보호해도 일부 셀만 입력할 수 있게 하려면 그 셀에 무엇을 해야 할까요?', ['셀 서식 → 보호 → 잠금 해제', '셀 서식 → 보호 → 숨김', '조건부 서식 지정', '데이터 유효성 검사'], 0, '모든 셀은 기본으로 잠겨 있어서, 시트 보호 전에 입력받을 셀만 [잠금]을 풀어 둬요.')]

def place(opts, why, ans, k, seed):
    """정답이 한 자리에 몰리지 않게: k번째 객관식의 정답을 k % 4 자리로 옮기고 나머지 보기는 seed로 섞는다(같은 입력이면 늘 같은 결과)."""
    import random
    rnd = random.Random(seed)
    others = [i for i in range(4) if i != ans]
    rnd.shuffle(others)
    target = k % 4
    order = others[:target] + [ans] + others[target:]
    return [opts[i] for i in order], [why[i] for i in order], target


def stabilize(path):
    """같은 내용이면 같은 파일이 되게(저장소에 쓸데없는 변경이 생기지 않게): zip 시각·문서 속성 날짜를 고정한다."""
    import re as _re
    import zipfile
    with zipfile.ZipFile(path) as z:
        items = [(i.filename, z.read(i.filename)) for i in z.infolist()]
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in items:
            if name == 'docProps/core.xml':
                data = _re.sub(rb'(<dcterms:(created|modified)[^>]*>)[^<]*', rb'\g<1>2027-01-01T00:00:00Z', data)
                data = data.replace(b'>openpyxl<', '>컴활 연습<'.encode())
            zi = zipfile.ZipInfo(name, date_time=(2027, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)


def pid(t):
    return f"kp-t{t['n']:02d}-{t['letter']}"


def fill_auto(checks, values_path):
    wv = load_workbook(values_path, data_only=True)
    out = copy.deepcopy(checks)
    for c in out:
        if c.get('expected') == 'auto':
            ws = wv[c['sheet']] if c.get('sheet') else wv[wv.sheetnames[0]]
            rows = [[cell.value for cell in row] for row in ws[c['range']]] if ':' in c['range'] else [[ws[c['range']].value]]
            for r in rows:
                for i, v in enumerate(r):
                    if isinstance(v, (dt.datetime, dt.date)):
                        from openpyxl.utils.datetime import to_excel
                        r[i] = to_excel(v)
                    if isinstance(v, float) and v.is_integer():
                        r[i] = int(v)
                    if v is None:
                        r[i] = ''  # 수식 결과 빈 문자열("")
                    if isinstance(v, str) and v.startswith('#') and v.endswith(('!', '?', 'A')):
                        raise SystemExit(f"{c['label']}: 모범 풀이 계산 결과가 오류 값 {v}({values_path})")
            c['expected'] = rows if len(rows) > 1 and len(rows[0]) > 1 else [x for r in rows for x in r]
            flat_v = c['expected'] if not isinstance(c['expected'][0], list) else [x for r in c['expected'] for x in r]
            if all(v == '' for v in flat_v):
                raise SystemExit(f"{c['label']}: 모범 풀이의 계산 결과가 모두 빈 칸({values_path})")
    return out


def main():
    for d in (OUT, DATA):
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f.endswith(('.json', '.xlsx')) and not f.startswith('kp-m'):  # 모의고사 파일(kp-mN)은 tools/gen_kp_mock.py가 만든다
                os.remove(os.path.join(d, f))
    shutil.rmtree(REF, ignore_errors=True)
    os.makedirs(os.path.join(REF, 'calc'), exist_ok=True)
    xl = [t for t in TASKS if not t['choice']]
    for t in xl:
        wb = Workbook()
        ws = wb.active
        ws.title = t['sheet']
        t['build'](ws)
        path = os.path.join(DATA, pid(t) + '.xlsx')
        wb.save(path)
        stabilize(path)
        if t['solve']:
            wb2 = load_workbook(path)
            t['solve'](wb2)
            wb2.save(os.path.join(REF, pid(t) + '.xlsx'))
        if t['lo_pivot']:
            for attempt in range(3):  # LibreOffice가 가끔 처음 띄울 때 멈추거나 죽는다
                r = subprocess.run(['python3', os.path.join(ROOT, 'tools', 'lo_pivot.py'), path, os.path.join(REF, pid(t) + '.pivot.xlsx')] + t['lo_pivot'], capture_output=True, timeout=180)
                if r.returncode == 0:
                    break
            else:
                raise SystemExit(f'{pid(t)}: LibreOffice 피벗 만들기 실패')
    refs = [os.path.join(REF, pid(t) + '.xlsx') for t in xl if t['solve']]
    subprocess.run(['soffice', '--headless', '--calc', '--convert-to', 'xlsx', '--outdir', os.path.join(REF, 'calc')] + refs, check=True, capture_output=True, timeout=600)
    jobs = []
    for t in xl:
        if t['solve']:
            t['checks'] = fill_auto(t['checks'], os.path.join(REF, 'calc', pid(t) + '.xlsx'))
            jobs.append(dict(checks=t['checks'], file=os.path.join(REF, pid(t) + '.xlsx'), values=os.path.join(REF, 'calc', pid(t) + '.xlsx'), want='full', id=pid(t),
                             skip=[c['label'] for c in t['checks'] if c['t'] in t['refskip'] or c['label'] in t['refskip']]))
        if t['lo_pivot']:
            jobs.append(dict(checks=t['checks'], file=os.path.join(REF, pid(t) + '.pivot.xlsx'), want='full', id=pid(t) + '(LibreOffice 피벗)'))
        assert all(c.get('expected') != 'auto' for c in t['checks']), pid(t)
        jobs.append(dict(checks=t['checks'], file=os.path.join(DATA, pid(t) + '.xlsx'), want='notfull', id=pid(t)))
    jp = os.path.join(REF, 'jobs.json')
    with open(jp, 'w', encoding='utf-8') as fh:
        json.dump(jobs, fh, ensure_ascii=False, default=str)
    res = json.loads(subprocess.run(['node', os.path.join(ROOT, 'tools', 'xlsx_runner.mjs'), '--batch', jp], check=True, capture_output=True, text=True, timeout=600).stdout)
    bad = []
    for j, r in zip(jobs, res):
        if 'error' in r:
            bad.append(f"{j['id']} ({j['want']}): {r['error']}")
            continue
        full = r['score'] == r['total']
        miss = [x for x in r['results'] if not x['ok'] and x['label'] not in j.get('skip', [])]
        if j['want'] == 'full' and miss:
            bad.append(f"{j['id']} 모범 풀이가 만점이 아님: " + '; '.join(f"{x['label']}: {x['msg']}" for x in miss))
        if j['want'] == 'notfull' and full:
            bad.append(f"{j['id']} 손대지 않은 연습 파일이 만점")
    k = 0
    for t in TASKS:
        if t['choice']:
            c = t['choice']
            o, w, a = place(c['options'], c['why'], c['answer'], k + 1, pid(t))
            t['choice'] = {'options': o, 'answer': a, 'why': w}
            k += 1
    # 문제 파일 쓰기
    for t in TASKS:
        u = UNITS[t['n']]
        p = {'id': pid(t), 'version': VER, 'title': t['title'], 'statement': t['statement'],
             'params': [], 'returns': [], 'funcName': '', 'argNames': [], 'examples': [], 'code': '', 'tests': [],
             'solution': t['solution'], 'steps': [dict(id=f's{i + 1}', **st) for i, st in enumerate(HELP.get(t['n'], []))] if not t['choice'] else [], 'explain': t['explain']}
        if t['choice']:
            p['kind'] = 'choice'
            p['choice'] = t['choice']
        else:
            p['kind'] = 'xlsx'
            p['xlsx'] = {'file': pid(t) + '.xlsx', 'tasks': t['tasks'], 'checks': t['checks']}
            if t['macro']:
                p['xlsx']['macro'] = True
        if t['lv'] == 1 or u['level'] == 1:
            p['level'] = 1
        u['probs'].append(p)
    n2 = n1 = 0
    for u in UNITS.values():
        u['probs'].sort(key=lambda p: (p.get('level') == 1, p['id']))
    for n, u in sorted(UNITS.items()):
        head, rows = u['table']
        tf = {'course': 'kp2', 'type': n, 'typeTitle': u['title'], 'kind': u['kind'], 'area': u['area'], 'skills': u['skills'], 'intro': u['intro'],
              'concept': {'text': u['concept'], 'table': {'head': head, 'rows': rows}}, 'problems': u['probs']}
        if u['level'] == 1:
            tf['level'] = 1
        n1 += len(u['probs'])
        n2 += 0 if u['level'] == 1 else sum(1 for p in u['probs'] if p.get('level') != 1)
        with open(os.path.join(OUT, f't{n:02d}.json'), 'w', encoding='utf-8') as fh:
            json.dump(tf, fh, ensure_ascii=False, indent=2, default=str)
            fh.write('\n')
    noref = [pid(t) for t in xl if not t['solve'] and not t['lo_pivot']] + [pid(t) + '(' + ','.join(t['refskip']) + ')' for t in xl if t['refskip']]
    print(f'✓ 컴활 실기 단원 {len(UNITS)}개 · 2급 {n2}문제 · 1급 {n1}문제(엑셀 작업 {len(xl)}개) → src/content/kp/, public/data/kp/')
    print(f'  모범 풀이로 만점 확인 {len(xl) - len(noref)}개 · 모범 풀이 없이(연습 파일이 만점 아님만 확인) {len(noref)}개: {", ".join(noref)}')
    if bad:
        print('✗ 확인 실패')
        for b in bad:
            print(' - ' + b)
        sys.exit(1)


if __name__ == '__main__':
    main()
