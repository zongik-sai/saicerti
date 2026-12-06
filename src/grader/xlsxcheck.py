"""컴활 실기 엑셀 작업 확인(선생님 요청 2026-12-06: 파일 올려 채점).

학생이 엑셀에서 작업해 저장한 .xlsx/.xlsm을 이 브라우저 안(Pyodide + openpyxl)에서만 읽어 확인한다.
파일은 서버로 보내거나 저장하지 않는다. 검수 도구(tools/validate_kp.py)도 같은 파일을 쓴다.

check(data, checks_json, values_data=None) -> JSON 문자열
  data: 학생 파일 바이트. values_data: 계산 결과를 따로 읽을 파일(검수용, 없으면 data)
  checks: [{t, label, points, ...}] — 형식은 docs/KP_BRIEF.md
"""
import io
import json
import re
import zipfile

from openpyxl import load_workbook
from openpyxl.utils import range_boundaries, get_column_letter

FUNC_RE = re.compile(r'([A-Z_\u3131-\uD7A3][A-Z0-9_.\u3131-\uD7A3]*)\s*\(')


class Ctx:
    def __init__(self, data, values_data=None):
        self.zf = zipfile.ZipFile(io.BytesIO(data))
        self.wf = load_workbook(io.BytesIO(data), data_only=False, keep_vba=False)
        self.wv = load_workbook(io.BytesIO(values_data or data), data_only=True, keep_vba=False)
        self._xml = {}

    def ws(self, c, values=False):
        wb = self.wv if values else self.wf
        name = c.get('sheet')
        if name:
            if name not in wb.sheetnames:
                raise KeyError(f"'{name}' 시트가 없어요")
            return wb[name]
        return wb[wb.sheetnames[0]]

    def xml(self, name):
        if name not in self._xml:
            self._xml[name] = self.zf.read(name).decode('utf-8', 'replace')
        return self._xml[name]

    def names(self, prefix):
        return sorted(n for n in self.zf.namelist() if n.startswith(prefix))


def cells(ws, ref):
    """범위의 셀(행 우선)."""
    c1, r1, c2, r2 = range_boundaries(ref)
    return [ws.cell(row=r, column=c) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]


def addr(cell):
    return f'{get_column_letter(cell.column)}{cell.row}'


def norm_text(v):
    return re.sub(r'\s+', '', str(v)).lower()


def same_value(got, want, tol):
    if want is None or want == '':
        return got is None or got == ''
    if isinstance(want, bool):
        return got is want or (isinstance(got, (int, float)) and bool(got) == want and not isinstance(got, str))
    if isinstance(want, (int, float)):
        if isinstance(got, bool) or not isinstance(got, (int, float)):
            # 날짜는 엑셀 일련번호로 비교
            if hasattr(got, 'toordinal'):
                from openpyxl.utils.datetime import to_excel
                got = to_excel(got)
            else:
                return False
        return abs(float(got) - float(want)) <= tol
    return norm_text(got) == norm_text(want)


def flat(v):
    if isinstance(v, list) and v and isinstance(v[0], list):
        return [x for row in v for x in row]
    return v if isinstance(v, list) else [v]


# ---------------------------------------------------------------- 확인 종류

def c_value(ctx, c):
    """범위의 계산 결과(엑셀이 저장한 값). expected: 행 우선 목록(2차원도 됨), alts: 함께 인정할 다른 답(예: 조건 범위의 열 순서를 바꾼 것)"""
    ok, msg = value_one(ctx, c, c['expected'])
    for alt in c.get('alts', []) if not ok else []:
        if value_one(ctx, c, alt)[0]:
            return True, ''
    return ok, msg


def value_one(ctx, c, expected):
    ws = ctx.ws(c, values=True)
    want = flat(expected)
    got_cells = cells(ws, c['range'])
    if len(got_cells) != len(want):
        return False, '확인할 칸 수가 맞지 않아요(문제 오류)'
    tol = float(c.get('tol', 1e-6))
    vals = [x.value for x in got_cells]
    if all(v is None for v in vals) and any(w is not None for w in want):
        fws = ctx.ws(c)
        if any(isinstance(x.value, str) and x.value.startswith('=') for x in cells(fws, c['range'])):
            return False, '수식은 있지만 계산 결과가 파일에 없어요. 엑셀에서 저장한 파일을 올려 주세요.'
        return False, f"{c['range']}이(가) 비어 있어요"
    bad = [addr(x) for x, w in zip(got_cells, want) if not same_value(x.value, w, tol)]
    if bad:
        return False, f"값이 다른 칸: {', '.join(bad[:6])}{' 외' if len(bad) > 6 else ''}"
    return True, ''


def c_formula(ctx, c):
    """범위가 모두 수식인지, 필요한 함수를 썼는지(funcs: 모두, anyFuncs: 하나 이상)."""
    ws = ctx.ws(c)
    need = [f.upper() for f in c.get('funcs', [])]
    anyf = [f.upper() for f in c.get('anyFuncs', [])]
    for x in cells(ws, c['range']):
        v = x.value
        txt = v.text if hasattr(v, 'text') else v  # 배열 수식
        if txt is None or txt == '':
            return False, f'{addr(x)}이(가) 비어 있어요'
        if not (isinstance(txt, str) and txt.startswith('=')):
            return False, f'{addr(x)}에 수식이 아니라 값이 들어 있어요(값을 직접 입력하면 점수가 없어요)'
        used = set(f.replace('_XLFN.', '') for f in FUNC_RE.findall(txt.upper()))
        miss = [f for f in need if f not in used]
        if miss:
            return False, f"{addr(x)}의 수식에 {', '.join(miss)} 함수가 없어요"
        if anyf and not (used & set(anyf)):
            return False, f"{addr(x)}의 수식에 {' 또는 '.join(anyf)} 함수를 써야 해요"
        for bad in c.get('noFuncs', []):
            if bad.upper() in used:
                return False, f'{addr(x)}에는 {bad} 함수를 쓰지 않아요'
    return True, ''


def c_array(ctx, c):
    """배열 수식(Ctrl+Shift+Enter)으로 입력했는지"""
    ws = ctx.ws(c)
    for x in cells(ws, c['range']):
        v = x.value
        if not (hasattr(v, 'text') or (getattr(ws, 'array_formulae', None) and addr(x) in str(ws.array_formulae))):
            return False, f'{addr(x)}이(가) 배열 수식이 아니에요(Ctrl+Shift+Enter)'
    return True, ''


def norm_fmt(s):
    """표시 형식 비교: 따옴표·역슬래시·공백, 지역 표시([$-ko-KR] 등), 엑셀 기본 날짜 형식 끝의 ;@ 는 무시"""
    t = re.sub(r'\[\$-[^\]]*\]', '', str(s or ''))
    t = re.sub(r'[\\"\s]', '', t).lower()
    return t[:-2] if t.endswith(';@') else t


def c_numfmt(ctx, c):
    ws = ctx.ws(c)
    wants = c['fmt'] if isinstance(c['fmt'], list) else [c['fmt']]
    ok = {norm_fmt(w) for w in wants}
    for x in cells(ws, c['range']):
        if norm_fmt(x.number_format) not in ok:
            return False, f"{addr(x)}의 표시 형식이 '{x.number_format}'이에요"
    return True, ''


def rgb_of(color):
    if color is None:
        return None
    if getattr(color, 'type', None) == 'rgb' and isinstance(color.rgb, str):
        return color.rgb[-6:].upper()
    if getattr(color, 'type', None) == 'indexed':
        from openpyxl.styles.colors import COLOR_INDEX
        try:
            return COLOR_INDEX[color.indexed][-6:].upper()
        except Exception:
            return None
    if getattr(color, 'type', None) == 'theme':
        return f'theme{color.theme}'
    return None


def font_bad(font, c):
    if 'bold' in c and bool(font.b) != c['bold']:
        return '굵게' + ('가 아니에요' if c['bold'] else '를 빼야 해요')
    if 'italic' in c and bool(font.i) != c['italic']:
        return '기울임꼴' + ('이 아니에요' if c['italic'] else '을 빼야 해요')
    if 'underline' in c and (font.u or None) != c['underline']:
        return '밑줄 종류가 달라요'
    if 'size' in c and float(font.sz or 11) != float(c['size']):
        return f'글꼴 크기가 {font.sz}이에요'
    if 'name' in c and (font.name or '') != c['name']:
        return f'글꼴이 {font.name}이에요'
    if 'color' in c:
        got = rgb_of(font.color)
        if got != c['color'].upper():
            return '글꼴 색이 달라요'
    return None


def c_font(ctx, c):
    ws = ctx.ws(c)
    for x in cells(ws, c['range']):
        bad = font_bad(x.font, c)
        if bad:
            return False, f'{addr(x)}: {bad}'
    return True, ''


def c_fill(ctx, c):
    ws = ctx.ws(c)
    want = c['color'].upper()
    for x in cells(ws, c['range']):
        f = x.fill
        got = rgb_of(f.fgColor) if f is not None and f.fill_type == 'solid' else None
        if got != want:
            return False, f'{addr(x)}의 채우기 색이 달라요'
    return True, ''


def c_align(ctx, c):
    ws = ctx.ws(c)
    for x in cells(ws, c['range']):
        a = x.alignment
        if 'horizontal' in c:
            ok = c['horizontal'] if isinstance(c['horizontal'], list) else [c['horizontal']]
            if (a.horizontal or 'general') not in ok:
                return False, f'{addr(x)}의 가로 맞춤이 달라요'
        if 'vertical' in c and (a.vertical or 'bottom') != c['vertical']:
            return False, f'{addr(x)}의 세로 맞춤이 달라요'
        if c.get('wrap') and not a.wrap_text:
            return False, f'{addr(x)}에 자동 줄 바꿈이 없어요'
        if 'indent' in c and int(a.indent or 0) != int(c['indent']):
            return False, f'{addr(x)}의 들여쓰기가 달라요'
    return True, ''


def c_merge(ctx, c):
    ws = ctx.ws(c)
    refs = {str(r) for r in ws.merged_cells.ranges}
    if c['range'] not in refs:
        # '선택 영역의 가운데로'도 인정할 때
        if c.get('orCenterAcross'):
            cs = cells(ws, c['range'])
            if all(x.alignment.horizontal == 'centerContinuous' for x in cs):
                return True, ''
        return False, f"{c['range']}이(가) 병합되어 있지 않아요"
    return True, ''


def c_border(ctx, c):
    ws = ctx.ws(c)
    style = c.get('style')
    c1, r1, c2, r2 = range_boundaries(c['range'])
    for x in cells(ws, c['range']):
        b = x.border
        sides = [b.left, b.right, b.top, b.bottom]
        if c.get('outline'):
            sides = []
            if x.column == c1:
                sides.append(b.left)
            if x.column == c2:
                sides.append(b.right)
            if x.row == r1:
                sides.append(b.top)
            if x.row == r2:
                sides.append(b.bottom)
        # 이웃 칸의 테두리로 그어진 선도 인정
        for s in sides:
            if s is None or not s.style:
                return False, f'{addr(x)}에 테두리가 없어요'
            if style and s.style != style:
                return False, f'{addr(x)}의 테두리 모양이 달라요'
    return True, ''


def norm_formula(s):
    return re.sub(r'[\s$]', '', str(s or '')).upper().lstrip('=')


def c_cf(ctx, c):
    """조건부 서식: range(적용 범위), formula(수식 규칙, $·공백 무시) 또는 type, 서식(font·fill)"""
    ws = ctx.ws(c)
    want_rng = c['range'].replace('$', '')
    found = []
    for cf in ws.conditional_formatting:
        rng = str(cf.sqref).replace('$', '')
        for rule in cf.rules:
            found.append((rng, rule))
    if not found:
        return False, '조건부 서식이 없어요'
    cand = [(rng, r) for rng, r in found if rng == want_rng]
    if not cand:
        return False, f"조건부 서식의 적용 범위가 {want_rng}이(가) 아니에요(지금: {', '.join(sorted({r for r, _ in found}))})"
    msgs = []
    for _, rule in cand:
        if 'type' in c and rule.type != c['type']:
            msgs.append('규칙 종류가 달라요')
            continue
        if 'rank' in c and (int(rule.rank or 0) != int(c['rank']) or bool(rule.percent) or bool(rule.bottom) != bool(c.get('bottom'))):
            msgs.append('상위/하위 규칙의 개수가 달라요')
            continue
        if 'formula' in c:
            fs = [norm_formula(f) for f in (rule.formula or [])]
            want = [norm_formula(f) for f in (c['formula'] if isinstance(c['formula'], list) else [c['formula']])]
            if not any(f in want for f in fs):
                msgs.append('규칙 수식이 달라요')
                continue
        dxf = rule.dxf
        if 'font' in c:
            if dxf is None or dxf.font is None:
                msgs.append('글꼴 서식이 없어요')
                continue
            bad = font_bad(dxf.font, c['font'])
            if bad:
                msgs.append(bad)
                continue
        if 'fill' in c:
            got = None
            if dxf is not None and dxf.fill is not None:
                got = rgb_of(dxf.fill.bgColor) or rgb_of(dxf.fill.fgColor)
            if got != c['fill'].upper():
                msgs.append('채우기 색이 달라요')
                continue
        return True, ''
    return False, msgs[0] if msgs else '조건부 서식이 달라요'


def c_dv(ctx, c):
    """데이터 유효성 검사: range, type(list·whole·decimal·textLength·date), formula1, operator, 메시지"""
    ws = ctx.ws(c)
    want_rng = c['range'].replace('$', '')
    for dv in ws.data_validations.dataValidation:
        if str(dv.sqref).replace('$', '') != want_rng:
            continue
        if 'type' in c and dv.type != c['type']:
            return False, '제한 대상이 달라요'
        if 'operator' in c and (dv.operator or 'between') != c['operator']:
            return False, '제한 방법이 달라요'
        if 'formula1' in c and norm_formula(dv.formula1).strip('"') != norm_formula(c['formula1']).strip('"'):
            return False, '원본·값이 달라요'
        if 'formula2' in c and norm_formula(dv.formula2) != norm_formula(c['formula2']):
            return False, '최댓값이 달라요'
        for k, attr in (('promptTitle', 'promptTitle'), ('prompt', 'prompt'), ('errorTitle', 'errorTitle'), ('error', 'error')):
            if k in c and norm_text(getattr(dv, attr) or '') != norm_text(c[k]):
                return False, '설명 메시지·오류 메시지가 달라요'
        if 'errorStyle' in c and (dv.errorStyle or 'stop') != c['errorStyle']:
            return False, '오류 메시지 스타일이 달라요'
        return True, ''
    return False, f"{want_rng}에 데이터 유효성 검사가 없어요"


def c_empty(ctx, c):
    ws = ctx.ws(c, values=True)
    for x in cells(ws, c['range']):
        if x.value not in (None, ''):
            return False, f'{addr(x)}이(가) 비어 있어야 해요'
    return True, ''


def c_sheet(ctx, c):
    names = ctx.wf.sheetnames
    if c['name'] not in names:
        return False, f"'{c['name']}' 시트가 없어요"
    if 'index' in c and names.index(c['name']) != c['index']:
        return False, f"'{c['name']}' 시트의 위치가 달라요"
    return True, ''


def c_name(ctx, c):
    """이름 정의: name이 ref를 가리키는지"""
    dn = ctx.wf.defined_names.get(c['name']) if hasattr(ctx.wf.defined_names, 'get') else None
    if dn is None:
        for ws in ctx.wf.worksheets:
            if c['name'] in getattr(ws, 'defined_names', {}):
                dn = ws.defined_names[c['name']]
    if dn is None:
        return False, f"'{c['name']}' 이름이 없어요"
    if 'ref' in c and norm_formula(dn.attr_text).split('!')[-1] != norm_formula(c['ref']):
        return False, f"'{c['name']}' 이름의 범위가 달라요"
    return True, ''


def c_formula_any(ctx, c):
    """범위 안에 이 글자가 든 수식이 min개 이상(부분합의 SUBTOTAL 등)"""
    ws = ctx.ws(c)
    need = norm_formula(c['contains'])
    n = sum(1 for x in cells(ws, c['range']) if isinstance(x.value, str) and need in norm_formula(x.value))
    if n < int(c.get('min', 1)):
        return False, f"{c['range']}에 '{c['contains']}' 수식이 {n}개예요"
    return True, ''


def c_outline(ctx, c):
    """윤곽(부분합·그룹): 행 수준이 level 이상인 행이 있는지"""
    ws = ctx.ws(c)
    lv = max((d.outlineLevel or 0) for d in ws.row_dimensions.values()) if ws.row_dimensions else 0
    if lv < int(c.get('level', 1)):
        return False, '부분합(윤곽)이 없어요'
    return True, ''


def sheet_xml_path(ctx, ws_title):
    """시트 이름 → xl/worksheets/sheetN.xml"""
    wbx = ctx.xml('xl/workbook.xml')
    rels = ctx.xml('xl/_rels/workbook.xml.rels')
    m = re.search(r'<sheet [^>]*name="' + re.escape(ws_title) + r'"[^>]*r:id="([^"]+)"', wbx) or re.search(r'<sheet [^>]*r:id="([^"]+)"[^>]*name="' + re.escape(ws_title) + '"', wbx)
    if not m:
        return None
    rid = m.group(1)
    t = re.search(r'<Relationship [^>]*Id="' + rid + r'"[^>]*Target="([^"]+)"', rels) or re.search(r'<Relationship [^>]*Target="([^"]+)"[^>]*Id="' + rid + '"', rels)
    if not t:
        return None
    tgt = t.group(1).lstrip('/')
    return tgt if tgt.startswith('xl/') else 'xl/' + tgt


def rel_targets(ctx, part, kind):
    d, f = part.rsplit('/', 1)
    rp = f'{d}/_rels/{f}.rels'
    if rp not in ctx.zf.namelist():
        return []
    out = []
    for m in re.finditer(r'<Relationship [^>]*>', ctx.xml(rp)):
        tag = m.group(0)
        if kind in tag:
            tg = re.search(r'Target="([^"]+)"', tag).group(1)
            parts = (d + '/' + tg).split('/') if not tg.startswith('/') else tg.lstrip('/').split('/')
            st = []
            for p in parts:
                if p == '..':
                    st.pop()
                elif p and p != '.':
                    st.append(p)
            out.append('/'.join(st))
    return out


def charts_of(ctx, c):
    """(시트에 있는) 차트 XML 목록"""
    if c.get('sheet') or c.get('anySheet') is False:
        ws = ctx.ws(c)
        sp = sheet_xml_path(ctx, ws.title)
        if not sp:
            return []
        out = []
        for dr in rel_targets(ctx, sp, '/drawing"'):
            out += rel_targets(ctx, dr, '/chart"')
        return [ctx.xml(x) for x in out if x in ctx.zf.namelist()]
    return [ctx.xml(n) for n in ctx.names('xl/charts/chart')]


def strip_ns(x):
    return re.sub(r'<(/?)[a-zA-Z0-9]+:', r'<\1', x)


def rich_text(x):
    return ''.join(re.findall(r'<t>([^<]*)</t>', x))


def c_chart(ctx, c):
    """차트: kind(barChart·lineChart·pieChart…), barDir(col 세로·bar 가로), title, series 수, ref(계열 범위에 들어갈 글자), legend 위치, dataLabels, axisTitle, combo"""
    charts = [strip_ns(x) for x in charts_of(ctx, c)]
    if not charts:
        return False, '차트가 없어요'
    msgs = []
    for x in charts:
        plot = re.search(r'<plotArea>(.*)</plotArea>', x, re.S)
        plot = plot.group(1) if plot else x
        kinds = re.findall(r'<(\w+Chart)>', plot)
        if 'kind' in c and c['kind'] not in kinds:
            msgs.append(f"차트 종류가 달라요({', '.join(kinds) or '없음'})")
            continue
        if 'combo' in c and not all(k in kinds for k in c['combo']):
            msgs.append('혼합 차트의 종류가 달라요')
            continue
        if 'barDir' in c:
            d = re.findall(r'<barDir val="(\w+)"', plot)
            if c['barDir'] not in d:
                msgs.append('막대 방향(세로/가로)이 달라요')
                continue
        if 'grouping' in c and c['grouping'] not in re.findall(r'<grouping val="(\w+)"', plot):
            msgs.append('묶은/누적 모양이 달라요')
            continue
        if 'title' in c:
            tm = re.search(r'<title>(.*?)</title>', re.sub(r'<(valAx|catAx|dateAx|serAx)>.*?</\1>', '', x, flags=re.S), re.S)
            if not tm or norm_text(c['title']) not in norm_text(rich_text(tm.group(1)) or re.sub(r'<[^>]+>', '', tm.group(1))):
                msgs.append('차트 제목이 달라요')
                continue
        sers = re.findall(r'<ser>(.*?)</ser>', plot, re.S)
        if 'series' in c and len(sers) != int(c['series']):
            msgs.append(f'계열이 {len(sers)}개예요')
            continue
        if 'refs' in c:
            allf = ' '.join(re.findall(r'<f>([^<]*)</f>', plot)).replace('$', '').replace("'", '')
            miss = [r for r in c['refs'] if r.replace('$', '') not in allf]
            if miss:
                msgs.append(f"데이터 범위에 {', '.join(miss)}이(가) 없어요")
                continue
        if 'legend' in c:
            lp = re.search(r'<legend>.*?<legendPos val="(\w+)"', x, re.S)
            want = c['legend']
            if (want is None and lp) or (want is not None and (not lp or lp.group(1) != want)):
                msgs.append('범례 위치가 달라요')
                continue
        if c.get('dataLabels'):
            tag, word = ('showPercent', '백분율') if c['dataLabels'] == 'percent' else ('showVal', '값')
            if not re.search(r'<dLbls>.*?<' + tag + r' val="1"', plot, re.S):
                msgs.append(f'데이터 레이블({word})이 없어요')
                continue
        if 'axisTitle' in c:
            ats = ' '.join(rich_text(m) for m in re.findall(r'<(?:valAx|catAx|dateAx)>.*?<title>(.*?)</title>', plot, re.S))
            if norm_text(c['axisTitle']) not in norm_text(ats):
                msgs.append('축 제목이 달라요')
                continue
        if c.get('secondary') and len(re.findall(r'<valAx>', plot)) < 2:
            msgs.append('보조 축이 없어요')
            continue
        return True, ''
    return False, msgs[0] if msgs else '차트가 달라요'


def c_pivot(ctx, c):
    """피벗 테이블: at(시작 셀이 들어갈 위치), rows·cols(필드 이름), data([필드, 함수(sum·average·count·max·min)])"""
    ws = ctx.ws(c)
    pivots = getattr(ws, '_pivots', [])
    if not pivots:
        return False, '이 시트에 피벗 테이블이 없어요'
    msgs = []
    for pv in pivots:
        names = [f.name for f in pv.cache.cacheFields]
        ref = str(pv.location.ref)
        if 'at' in c:
            c1, r1, _, _ = range_boundaries(ref)
            w1, wr1, _, _ = range_boundaries(c['at'] + ':' + c['at'])
            # 보고서 필터가 있으면 위로 두 줄 밀리므로 2줄까지 인정
            if not (c1 == w1 and 0 <= r1 - wr1 <= 3):
                msgs.append(f'피벗 테이블 위치가 달라요({ref})')
                continue
        rows = [names[f.x] for f in (pv.rowFields or []) if f.x is not None and f.x >= 0]
        cols = [names[f.x] for f in (pv.colFields or []) if f.x is not None and f.x >= 0]
        pages = [names[f.fld] for f in (pv.pageFields or [])]
        if 'rows' in c and rows != c['rows']:
            msgs.append(f"행 필드가 달라요({', '.join(rows) or '없음'})")
            continue
        if 'cols' in c and cols != c['cols']:
            msgs.append(f"열 필드가 달라요({', '.join(cols) or '없음'})")
            continue
        if 'pages' in c and pages != c['pages']:
            msgs.append('필터 필드가 달라요')
            continue
        if 'data' in c:
            got = [(names[d.fld], (d.subtotal or 'sum')) for d in (pv.dataFields or [])]
            want = [(f, fn) for f, fn in c['data']]
            if got != want:
                msgs.append('값 필드(계산 방법)가 달라요')
                continue
        return True, ''
    return False, msgs[0] if msgs else '피벗 테이블이 달라요'


def c_macro(ctx, c):
    """매크로: .xlsm(vbaProject.bin)이고, 단추(text)에 매크로(name)가 연결되어 있는지"""
    names = ctx.zf.namelist()
    if not any(n.endswith('vbaProject.bin') for n in names):
        return False, '매크로가 없어요(.xlsm으로 저장했는지 확인해요)'
    if 'button' in c or 'name' in c:
        vml = ' '.join(ctx.xml(n) for n in names if n.endswith('.vml'))
        draw = ' '.join(ctx.xml(n) for n in names if n.startswith('xl/drawings/drawing') and n.endswith('.xml'))
        ctrls = ' '.join(ctx.xml(n) for n in names if n.startswith('xl/ctrlProps/'))
        sheets = ' '.join(ctx.xml(n) for n in names if n.startswith('xl/worksheets/sheet'))
        allx = vml + draw + ctrls + sheets
        if 'button' in c and norm_text(c['button']) not in norm_text(re.sub(r'<[^>]+>', '', vml + draw)):
            return False, f"'{c['button']}' 단추가 없어요"
        if 'name' in c:
            macros = re.findall(r'<x:FmlaMacro>([^<]*)</x:FmlaMacro>', vml) + re.findall(r'macro="([^"]*)"', allx)
            if not any(m.split('!')[-1].strip().lower() == c['name'].lower() for m in macros):
                return False, f"단추에 '{c['name']}' 매크로가 연결되어 있지 않아요"
    return True, ''


def c_scenario(ctx, c):
    """시나리오: names(시나리오 이름 목록), cells(변경 셀)"""
    ws = ctx.ws(c)
    sp = sheet_xml_path(ctx, ws.title)
    x = strip_ns(ctx.xml(sp)) if sp else ''
    got = re.findall(r'<scenario [^>]*name="([^"]+)"', x)
    if not got:
        return False, '시나리오가 없어요'
    miss = [n for n in c.get('names', []) if n not in got]
    if miss:
        return False, f"'{', '.join(miss)}' 시나리오가 없어요"
    if 'cells' in c:
        refs = set(r.replace('$', '') for r in re.findall(r'<inputCells [^>]*r="([^"]+)"', x))
        want = set(r.replace('$', '') for r in c['cells'])
        if not want <= refs:
            return False, '변경 셀이 달라요'
    return True, ''


def c_datatable(ctx, c):
    """데이터 표(가상 분석): 결과 범위 ref에 t="dataTable" 수식이 있고 입력 셀(r1, 2차원이면 r2)이 맞는지"""
    ws = ctx.ws(c)
    sp = sheet_xml_path(ctx, ws.title)
    x = strip_ns(ctx.xml(sp)) if sp else ''
    want = c['range'].replace('$', '')
    for m in re.finditer(r'<f [^>]*t="dataTable"[^>]*/?>', x):
        tag = m.group(0)
        ref = re.search(r'ref="([^"]+)"', tag)
        if not ref or ref.group(1).replace('$', '') != want:
            continue
        for k in ('r1', 'r2'):
            if k in c:
                got = re.search(k + r'="([^"]+)"', tag)
                if not got or got.group(1).replace('$', '') != c[k].replace('$', ''):
                    return False, '데이터 표의 입력 셀이 달라요'
        return True, ''
    return False, f'{want}에 데이터 표가 없어요'


def c_page(ctx, c):
    """페이지 설정: orientation(landscape·portrait), hcenter·vcenter(페이지 가운데 맞춤), gridLines, titles(반복할 행 3:3),
    area(인쇄 영역), footer·header(가운데 등 구역 글자에 들어갈 코드 목록: &P 페이지 번호, &N 전체 페이지 수, &D 날짜, &F 파일 이름, &A 시트 이름)"""
    ws = ctx.ws(c)
    if 'orientation' in c and (ws.page_setup.orientation or 'portrait') != c['orientation']:
        return False, '용지 방향이 달라요'
    if c.get('hcenter') and not ws.print_options.horizontalCentered:
        return False, '페이지 가운데 맞춤(가로)이 없어요'
    if c.get('vcenter') and not ws.print_options.verticalCentered:
        return False, '페이지 가운데 맞춤(세로)이 없어요'
    if c.get('gridLines') and not ws.print_options.gridLines:
        return False, '눈금선 인쇄가 없어요'
    if 'titles' in c:
        got = str(ws.print_title_rows or '').replace('$', '')
        if got != c['titles'].replace('$', ''):
            return False, '인쇄 제목(반복할 행)이 달라요'
    if 'area' in c:
        got = str(ws.print_area or '').split('!')[-1].replace('$', '').replace("'", '')
        if got != c['area'].replace('$', ''):
            return False, '인쇄 영역이 달라요'
    for k, obj in (('footer', ws.oddFooter), ('header', ws.oddHeader)):
        if k in c:
            part = getattr(obj, c.get(k + 'At', 'center'))
            txt = (part.text or '') if part is not None else ''
            miss = [t for t in c[k] if t not in txt]
            if miss:
                return False, ('바닥글' if k == 'footer' else '머리글') + '이 달라요'
    return True, ''


def c_cellprot(ctx, c):
    """셀 보호 속성: locked(잠금), hidden(수식 숨김)"""
    ws = ctx.ws(c)
    for x in cells(ws, c['range']):
        pr = x.protection
        if 'locked' in c and bool(pr.locked) != c['locked']:
            return False, f"{addr(x)}의 [잠금]이 {'해제되어 있어요' if c['locked'] else '해제되어 있지 않아요'}"
        if 'hidden' in c and bool(pr.hidden) != c['hidden']:
            return False, f"{addr(x)}의 [숨김]이 달라요"
    return True, ''


def c_protect(ctx, c):
    ws = ctx.ws(c)
    if not ws.protection.sheet:
        return False, '시트 보호가 없어요'
    return True, ''


def c_autofilter(ctx, c):
    ws = ctx.ws(c)
    if not ws.auto_filter.ref:
        return False, '자동 필터가 없어요'
    return True, ''


def c_colwidth(ctx, c):
    ws = ctx.ws(c)
    w = ws.column_dimensions[c['col']].width
    if w is None or abs(float(w) - float(c['width'])) > float(c.get('tol', 0.8)):
        return False, f"{c['col']}열 너비가 달라요"
    return True, ''


def c_rowheight(ctx, c):
    ws = ctx.ws(c)
    h = ws.row_dimensions[int(c['row'])].height
    if h is None or abs(float(h) - float(c['height'])) > float(c.get('tol', 0.8)):
        return False, f"{c['row']}행 높이가 달라요"
    return True, ''


def c_comment(ctx, c):
    ws = ctx.ws(c)
    cm = ws[c['cell']].comment
    if cm is None:
        return False, f"{c['cell']}에 메모가 없어요"
    if 'text' in c and norm_text(c['text']) not in norm_text(cm.text):
        return False, '메모 내용이 달라요'
    return True, ''


def c_hyperlink(ctx, c):
    ws = ctx.ws(c)
    h = ws[c['cell']].hyperlink
    if h is None:
        return False, f"{c['cell']}에 하이퍼링크가 없어요"
    if 'target' in c and norm_text(c['target']) not in norm_text((h.target or '') + (h.location or '')):
        return False, '하이퍼링크 연결 대상이 달라요'
    return True, ''


CHECKS = {
    'value': c_value,
    'formula': c_formula,
    'array': c_array,
    'numfmt': c_numfmt,
    'font': c_font,
    'fill': c_fill,
    'align': c_align,
    'merge': c_merge,
    'border': c_border,
    'cf': c_cf,
    'dv': c_dv,
    'empty': c_empty,
    'sheet': c_sheet,
    'name': c_name,
    'formulaAny': c_formula_any,
    'outline': c_outline,
    'chart': c_chart,
    'pivot': c_pivot,
    'macro': c_macro,
    'scenario': c_scenario,
    'datatable': c_datatable,
    'page': c_page,
    'cellprot': c_cellprot,
    'protect': c_protect,
    'autofilter': c_autofilter,
    'colwidth': c_colwidth,
    'rowheight': c_rowheight,
    'comment': c_comment,
    'hyperlink': c_hyperlink,
}


def check(data, checks_json, values_data=None):
    checks = json.loads(checks_json) if isinstance(checks_json, str) else checks_json
    if not isinstance(data, (bytes, bytearray)):
        data = bytes(data)
    if values_data is not None and not isinstance(values_data, (bytes, bytearray)):
        values_data = bytes(values_data)
    try:
        ctx = Ctx(data, values_data)
    except zipfile.BadZipFile:
        return json.dumps({'error': '엑셀 파일(.xlsx·.xlsm)이 아니에요. 엑셀에서 저장한 파일을 올려 주세요.'}, ensure_ascii=False)
    except Exception as e:  # noqa: BLE001
        return json.dumps({'error': f'파일을 열지 못했어요: {type(e).__name__}'}, ensure_ascii=False)
    out = []
    for c in checks:
        fn = CHECKS.get(c.get('t'))
        try:
            ok, msg = fn(ctx, c) if fn else (False, '알 수 없는 확인 종류(문제 오류)')
        except KeyError as e:
            ok, msg = False, str(e).strip("'\"")
        except Exception as e:  # noqa: BLE001
            ok, msg = False, f'확인하지 못했어요({type(e).__name__})'
        out.append({'label': c.get('label', ''), 'points': c.get('points', 0), 'ok': bool(ok), 'msg': msg})
    score = sum(r['points'] for r in out if r['ok'])
    total = sum(r['points'] for r in out)
    return json.dumps({'results': out, 'score': score, 'total': total}, ensure_ascii=False)
