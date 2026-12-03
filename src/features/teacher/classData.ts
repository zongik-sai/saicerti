/**
 * 선생님 반 학습 현황의 계산(순수 함수, 테스트 대상): 학생 한 명 × 과정 하나의 요약, 전 과정 합치기, 검색·정렬, CSV.
 * 자료는 course_class_overview(과정별, 서버가 선생님인지 다시 확인)에서 받은 학생 브라우저의 자기 학습 기록이다.
 */
import type { Course, CourseId, MockSet } from '../../content/types';
import { compareStudentNo, studentId, type StudentId } from '../auth/accountKind';
import { sanitize, typeOfId, type CourseState } from '../progress/model';

/** course_class_overview 한 행 */
export interface ClassRow {
  user_id: string;
  name: string | null;
  email: string | null;
  state: unknown;
  updated_at: string;
}

export interface Student {
  user_id: string;
  name: string;
  email: string;
  sid: StudentId | null;
}

export interface TypeSum {
  solved: number;
  total: number;
  steps: number;
  adv: number;
  locks: number;
}

/** 학생 한 명 × 과정 하나 */
export interface CourseSum {
  /** 기본(연습) 해결 수 / 문제 수 */
  solved: number;
  total: number;
  adv: number;
  advTotal: number;
  /** 유형 초기화(3번 잠김) 누적 */
  resets: number;
  /** 지금 잠김 횟수 합(마지막 초기화 이후) */
  locks: number;
  tries: number;
  saw: number;
  /** 모의고사: 끝낸 회차의 해결 문항 수(응시 전 -1, 진행 중 -2) */
  mocks: Record<string, number>;
  types: TypeSum[];
  last: string;
}

export const studentOf = (r: Pick<ClassRow, 'user_id' | 'name' | 'email'>): Student => ({
  user_id: r.user_id,
  name: r.name?.trim() || '(이름 없음)',
  email: r.email ?? '',
  sid: studentId(r.email),
});

export const MOCK_NONE = -1;
export const MOCK_RUNNING = -2;

export function mockScore(state: CourseState, m: MockSet): number {
  const ms = state.mocks?.[m.key];
  if (!ms) return MOCK_NONE;
  if (!ms.endedAt) return MOCK_RUNNING;
  return Object.values(ms.results).filter((x) => x.solved).length;
}

export function courseSum(course: Course, raw: unknown, updatedAt: string): CourseSum {
  const state = sanitize(raw);
  const probs = state.probs;
  const types: TypeSum[] = course.types.map((t) => ({
    solved: t.problems.filter((p) => probs[p.id]?.solved).length,
    total: t.problems.length,
    steps: t.problems.filter((p) => probs[p.id]?.stepsDone).length,
    adv: (t.adv?.problems ?? []).filter((p) => probs[p.id]?.solved).length,
    locks: state.locks?.[`t${String(t.type).padStart(2, '0')}`]?.length ?? 0,
  }));
  // 지금 과정에 있는 문제만 센다(예전 판 기록·다른 과정 id는 빼고)
  const ids = new Set(course.types.flatMap((t) => [...t.problems, ...(t.adv?.problems ?? [])].map((p) => p.id)));
  const mine = Object.entries(probs).filter(([id]) => ids.has(id) && typeOfId(id) !== '');
  return {
    solved: types.reduce((n, t) => n + t.solved, 0),
    total: types.reduce((n, t) => n + t.total, 0),
    adv: types.reduce((n, t) => n + t.adv, 0),
    advTotal: course.types.reduce((n, t) => n + (t.adv?.problems.length ?? 0), 0),
    resets: Object.values(state.resets ?? {}).reduce((n, r) => n + r.n, 0),
    locks: types.reduce((n, t) => n + t.locks, 0),
    tries: mine.reduce((n, [, p]) => n + p.tries, 0),
    saw: mine.filter(([, p]) => p.sawAnswerAt).length,
    mocks: Object.fromEntries(course.mocks.map((m) => [m.key, mockScore(state, m)])),
    types,
    last: updatedAt,
  };
}

/** 과정 하나의 표 행 */
export interface CourseLine extends Student {
  sum: CourseSum;
}

export function courseLines(course: Course, rows: ClassRow[]): CourseLine[] {
  return rows.map((r) => ({ ...studentOf(r), sum: courseSum(course, r.state, r.updated_at) }));
}

/** 전 과정 표의 행: 과정마다 요약(기록이 없으면 없음) */
export interface AllLine extends Student {
  per: Partial<Record<CourseId, CourseSum>>;
  solved: number;
  total: number;
  resets: number;
  last: string;
}

/** 과정별 행을 학생(user_id)으로 합친다. total은 기록이 없는 과정도 문제 수를 더한다(전체 진도율의 분모) */
export function mergeAll(courses: Course[], rows: Partial<Record<CourseId, ClassRow[]>>): AllLine[] {
  const by = new Map<string, AllLine>();
  const allTotal = courses.reduce((n, c) => n + c.types.reduce((m, t) => m + t.problems.length, 0), 0);
  for (const c of courses) {
    for (const r of rows[c.id] ?? []) {
      let line = by.get(r.user_id);
      if (!line) {
        line = { ...studentOf(r), per: {}, solved: 0, total: allTotal, resets: 0, last: '' };
        by.set(r.user_id, line);
      }
      // 과정마다 이름이 다르게 왔으면(이름 없음 등) 있는 쪽을 쓴다
      if (line.name === '(이름 없음)' && r.name?.trim()) line.name = r.name.trim();
      const s = courseSum(c, r.state, r.updated_at);
      line.per[c.id] = s;
      line.solved += s.solved;
      line.resets += s.resets;
      if (s.last > line.last) line.last = s.last;
    }
  }
  return [...by.values()];
}

/** 이름·이메일·학번(9자리·5자리)·'1학년 2반' 같은 풀이로 찾기 */
export function matchStudent(s: Student, q: string): boolean {
  const t = q.trim().toLowerCase();
  if (!t) return true;
  if (s.name.toLowerCase().includes(t) || s.email.toLowerCase().includes(t)) return true;
  if (s.sid && (s.sid.id.includes(t) || s.sid.no.includes(t))) return true;
  if (s.sid?.grade) {
    const p = `${s.sid.grade}학년 ${s.sid.cls}반 ${s.sid.num}번`;
    if (p.includes(q.trim()) || p.replace(/\s/g, '').includes(t.replace(/\s/g, ''))) return true;
  }
  return false;
}

export interface SortSpec {
  k: string;
  desc: boolean;
}

/**
 * 정렬: 'sid'(학번순, 학생 계정 먼저) · 'name'(이름 가나다순) · 그 밖은 숫자·문자 값(val)으로.
 * 값이 같으면 학번순으로 이어서 같은 반 학생이 모이게 한다.
 */
export function sortLines<T extends Student>(list: T[], sort: SortSpec, val: (x: T, k: string) => number | string): T[] {
  const dir = sort.desc ? -1 : 1;
  return [...list].sort((a, b) => {
    if (sort.k === 'sid') return dir * (compareStudentNo(a, b) || a.name.localeCompare(b.name, 'ko'));
    if (sort.k === 'name') return dir * (a.name.localeCompare(b.name, 'ko') || compareStudentNo(a, b));
    const x = val(a, sort.k);
    const y = val(b, sort.k);
    const c = typeof x === 'number' && typeof y === 'number' ? x - y : String(x).localeCompare(String(y), 'ko');
    return dir * c || compareStudentNo(a, b);
  });
}

/** 헤더를 처음 누를 때의 방향: 학번·이름은 오름차순, 숫자·날짜는 큰 것(최근)부터 */
export const firstDesc = (k: string) => k !== 'sid' && k !== 'name';

/** CSV(엑셀에서 한글이 깨지지 않게 BOM, 수식으로 읽히는 칸은 앞에 '를 붙임) */
export function toCsv(head: string[], rows: (string | number)[][]): string {
  const cell = (v: string | number) => {
    let s = String(v);
    if (/^[=+\-@\t\r]/.test(s) && typeof v === 'string') s = `'${s}`;
    return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  return '﻿' + [head, ...rows].map((r) => r.map(cell).join(',')).join('\r\n');
}

export function downloadText(filename: string, text: string) {
  const url = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }));
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const sidCsv = (s: StudentId | null): (string | number)[] => [s?.year ?? '', s?.no ?? '', s?.grade ?? '', s?.cls ?? '', s?.num ?? ''];
export const SID_CSV_HEAD = ['연도', '학번', '학년', '반', '번호'];

export const fmtTime = (iso: string | null | undefined) => (iso ? new Date(iso).toLocaleString('ko-KR', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' }) : '-');
export const today = () => new Date().toISOString().slice(0, 10);
