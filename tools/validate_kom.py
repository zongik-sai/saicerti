"""컴활(kw 필기·kp 실기) 공통 문제은행 검수 — tools/validate.py가 부른다.

- 구조: 단원 번호·영역·개념 정리, 문제 id(kw|kp-tNN-a~j)·version, 1급 표시(level)
- 객관식: 보기 4개·정답 번호·보기별 풀이
- 엑셀 작업(kp): 연습 파일이 public/data/kp/에 있고, 확인 항목의 종류·배점·expected가 채워져 있다
  (모범 풀이로 만점·연습 파일은 만점 아님 확인은 tools/gen_kp.py가 만들 때 한다)
"""
import json
import os
import re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
AREAS = {'kw': {'A1', 'A2', 'A3'}, 'kp': {'B1', 'B2', 'B3', 'B4', 'B5'}}
KINDS = {'value', 'formula', 'array', 'numfmt', 'font', 'fill', 'align', 'merge', 'border', 'cf', 'dv', 'empty', 'sheet', 'name', 'formulaAny',
         'outline', 'chart', 'pivot', 'macro', 'scenario', 'datatable', 'page', 'cellprot', 'protect', 'autofilter', 'colwidth', 'rowheight', 'comment', 'hyperlink'}


def check_mock(v, path, seen):
    """컴활 필기 모의고사(kw/mock/mN.json): 2급 40문항(컴퓨터 일반 20 + 스프레드시트 20) + 1급 데이터베이스 20문항(level 1, 맨 뒤)"""
    err = v.err
    where = os.path.relpath(path, ROOT)
    with open(path, encoding='utf-8') as fh:
        m = json.load(fh)
    items = m.get('items') or []
    lv = [it['problem'].get('level') == 1 for it in items]
    if len(items) != 60 or sum(lv) != 20 or any(lv[:40]):
        err(where, '모의고사는 60문항(앞 40문항 2급·1급 공통, 뒤 20문항 1급 데이터베이스 level 1)')
    for i, it in enumerate(items):
        p = it.get('problem') or {}
        w = f'{where} {p.get("id")}'
        if p.get('id') != f'kw-m{m.get("mock")}-q{i + 1:02d}' or p.get('id') in seen:
            err(w, 'id 형식·중복')
        seen.add(p.get('id'))
        if it.get('kind') != 'choice' or not (1 <= it.get('type', 0) <= 21):
            err(w, 'kind choice, type 1~21')
        ch = p.get('choice') or {}
        if not (len(ch.get('options', [])) == 4 and len(set(ch['options'])) == 4 and isinstance(ch.get('answer'), int) and 0 <= ch['answer'] < 4 and len(ch.get('why', [])) == 4):
            err(w, '보기 4개·정답·보기별 풀이')
        if not isinstance(p.get('explain'), str) or len(p['explain']) < 15:
            err(w, 'explain 필요')
    return len(items)


def check_kp_mock(v, path, seen):
    """컴활 2급 실기 모의고사: 한 파일(100점) 엑셀 작업 1문항. 만점 확인은 tools/gen_kp_mock.py가 만들 때 한다"""
    err = v.err
    where = os.path.relpath(path, ROOT)
    with open(path, encoding='utf-8') as fh:
        m = json.load(fh)
    items = m.get('items') or []
    for it in items:
        p = it.get('problem') or {}
        x = p.get('xlsx') or {}
        if p.get('id') in seen:
            err(where, 'id 중복')
        seen.add(p.get('id'))
        if it.get('kind') != 'xlsx' or not os.path.isfile(os.path.join(ROOT, 'public', 'data', 'kp', x.get('file', ''))):
            err(where, '엑셀 작업·연습 파일')
        if sum(c.get('points', 0) for c in x.get('checks', [])) != 100:
            err(where, '배점 합계 100')
        if any(c.get('t') not in KINDS or (c.get('t') == 'value' and c.get('expected') in (None, 'auto')) for c in x.get('checks', [])):
            err(where, '확인 항목 종류·기댓값')
    return len(items)


def check_file(v, path, seen, fill=False):
    if re.search(r'[/\\]kp[/\\]mock1?[/\\]', path):
        return check_kp_mock(v, path, seen)
    if re.search(r'[/\\]mock[/\\]', path):
        return check_mock(v, path, seen)
    err = v.err
    bank = 'kw' if re.search(r'[/\\]kw[/\\]', path) else 'kp'
    where = os.path.relpath(path, ROOT)
    with open(path, encoding='utf-8') as fh:
        t = json.load(fh)
    m = re.search(r't(\d{2})\.json$', path)
    if not m or t.get('type') != int(m.group(1)):
        err(where, 'type이 파일 이름(tNN)과 다름')
    if t.get('area') not in AREAS[bank]:
        err(where, f"area {t.get('area')!r}")
    for k, lo in (('typeTitle', 2), ('intro', 20)):
        if not isinstance(t.get(k), str) or len(t[k]) < lo:
            err(where, f'{k} 필요')
    c = t.get('concept') or {}
    if not isinstance(c.get('text'), str) or not (60 <= len(c['text']) <= 320):
        err(where, 'concept.text는 60~320자')
    tb = c.get('table')
    if tb and any(len(r) != len(tb['head']) for r in tb['rows']):
        err(where, 'concept.table 칸 수')
    probs = t.get('problems') or []
    if not probs:
        err(where, '문제 없음')
    if t.get('level') == 1 and any(p.get('level') != 1 for p in probs):
        err(where, '1급 전용 단원의 문제는 모두 level 1')
    if t.get('level') != 1 and not any(p.get('level') != 1 for p in probs):
        err(where, '공통 단원에는 2급 문제가 하나 이상')
    n = 0
    for p in probs:
        pid = p.get('id')
        w = f'{where} {pid}'
        if not isinstance(pid, str) or not re.match(rf'^{bank}-t{t["type"]:02d}-[a-j]$', pid) or pid in seen:
            err(w, 'id 형식·중복')
        seen.add(pid)
        if not isinstance(p.get('version'), int) or p['version'] < 1:
            err(w, 'version')
        if p.get('level') not in (None, 1):
            err(w, 'level은 1이거나 없음')
        if not isinstance(p.get('explain'), str) or len(p['explain']) < 15:
            err(w, 'explain 필요')
        v.check_steps(w, p, kind=p.get('kind') or t.get('kind'), help_only=True)
        kind = p.get('kind') or t.get('kind')
        if kind == 'choice':
            ch = p.get('choice') or {}
            o, a, why = ch.get('options'), ch.get('answer'), ch.get('why')
            if not (isinstance(o, list) and len(o) == 4 and len(set(o)) == 4):
                err(w, '보기 4개(중복 없이)')
            if not (isinstance(a, int) and 0 <= a < 4):
                err(w, '정답 번호')
            if not (isinstance(why, list) and len(why) == 4 and all(isinstance(x, str) and len(x) >= 8 for x in why)):
                err(w, '보기별 풀이 4개')
        elif kind == 'xlsx':
            x = p.get('xlsx') or {}
            f = os.path.join(ROOT, 'public', 'data', 'kp', x.get('file', ''))
            if not x.get('file') or not os.path.isfile(f):
                err(w, f"연습 파일 없음 {x.get('file')}")
            if not x.get('tasks'):
                err(w, '지시사항 필요')
            checks = x.get('checks') or []
            if not checks:
                err(w, '확인 항목 필요')
            for i, ck in enumerate(checks):
                if ck.get('t') not in KINDS:
                    err(w, f"확인 {i + 1}: 종류 {ck.get('t')!r}")
                if not isinstance(ck.get('points'), int) or ck['points'] <= 0:
                    err(w, f'확인 {i + 1}: 배점')
                if not ck.get('label'):
                    err(w, f'확인 {i + 1}: label')
                if ck.get('t') == 'value' and (ck.get('expected') in (None, 'auto')):
                    err(w, f'확인 {i + 1}: expected를 채울 것(python3 tools/gen_kp.py)')
            if not p.get('solution'):
                err(w, '풀이(solution) 필요')
        else:
            err(w, f'형식 {kind!r}')
        n += 1
    return n
