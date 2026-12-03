import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { COURSES, courseMeta, loadCourse } from '../../content';
import type { Course, CourseId } from '../../content/types';
import { onlyStudents, parsedText, type StudentId } from '../auth/accountKind';
import { supabase } from '../auth/supabase';
import { useRoles } from '../admin/roles';
import { LOCK_LIMIT } from '../progress/model';
import {
  courseLines, downloadText, firstDesc, fmtTime, matchStudent, mergeAll, MOCK_NONE, MOCK_RUNNING, SID_CSV_HEAD, sidCsv, sortLines, toCsv, today,
  type AllLine, type ClassRow, type CourseLine, type CourseSum, type SortSpec,
} from './classData';

/**
 * 선생님 화면(반 학습 현황, 읽기만). 지정된 선생님 계정(am_i_teacher)만 자료를 읽고, 서버 RPC(course_class_overview)도 다시 확인한다.
 * 탭: '전체 과정'(학생 × 과정 한눈에, 선생님 요청 2026-12-03) + 과정별 표. 모든 탭에서 이름·이메일·학번 검색,
 * 학번·이름·해결 수·유형·모의고사·초기화·최근 기록 정렬(머리글 클릭 또는 정렬 목록), '학생 계정만', CSV.
 * 주소: #/teacher?c=all|pyb|pya|cb|d2&q=검색어 (새로고침해도 같은 탭·검색)
 */
type Tab = 'all' | CourseId;
/** 짧은 과정 이름(위 메뉴와 같이 '프로그래밍 '을 뺌) */
const short = (name: string) => name.replace('프로그래밍 ', '');
const TABS: { id: Tab; name: string }[] = [{ id: 'all', name: '전체 과정' }, ...COURSES.map((c) => ({ id: c.id as Tab, name: short(c.name) }))];
const DEFAULT_SORT: SortSpec = { k: 'sid', desc: false };

interface ClassData {
  courses: Course[] | null;
  rows: Partial<Record<CourseId, ClassRow[]>>;
  errs: Partial<Record<CourseId, string>>;
  loading: boolean;
  at: string | null;
  reload: () => void;
}

/** 네 과정의 문제 목록과 반 기록을 한 번에 불러온다(탭을 바꿔도 다시 부르지 않음, '새로고침'으로 다시) */
function useClassData(enabled: boolean): ClassData {
  const [courses, setCourses] = useState<Course[] | null>(null);
  const [rows, setRows] = useState<ClassData['rows']>({});
  const [errs, setErrs] = useState<ClassData['errs']>({});
  const [loading, setLoading] = useState(true);
  const [at, setAt] = useState<string | null>(null);
  const [tick, setTick] = useState(0);
  useEffect(() => {
    if (!enabled) return;
    let alive = true;
    setLoading(true);
    void Promise.all(COURSES.map((c) => loadCourse(c.id))).then((cs) => alive && setCourses(cs));
    const sb = supabase()!;
    void Promise.all(
      COURSES.map(async (c) => {
        const { data, error } = await sb.rpc('course_class_overview', { p_course: c.id });
        return [c.id, Array.isArray(data) ? (data as ClassRow[]) : [], error?.message ?? null] as const;
      }),
    ).then((res) => {
      if (!alive) return;
      const r: ClassData['rows'] = {};
      const e: ClassData['errs'] = {};
      for (const [id, data, msg] of res) {
        if (msg) e[id] = /알 수 없는 과목/.test(msg) ? '서버에 이 과정이 아직 등록되지 않았어요(설정 SQL 실행 필요).' : `불러오지 못했어요: ${msg}`;
        else r[id] = data;
      }
      setRows(r);
      setErrs(e);
      setAt(new Date().toISOString());
      setLoading(false);
    });
    return () => {
      alive = false;
    };
  }, [enabled, tick]);
  return { courses, rows, errs, loading, at, reload: () => setTick((t) => t + 1) };
}

export function TeacherPage() {
  const roles = useRoles();
  const isTeacher = roles === null ? null : roles.teacher;
  const [params, setParams] = useSearchParams();
  const asked = params.get('c');
  const tab: Tab = TABS.some((t) => t.id === asked) ? (asked as Tab) : 'all';
  const q = params.get('q') ?? '';
  const go = (c: Tab, nq = q) => setParams(nq ? { c, q: nq } : { c }, { replace: true });
  const [sorts, setSorts] = useState<Record<string, SortSpec>>({});
  const sort = sorts[tab] ?? DEFAULT_SORT;
  const setSort = (s: SortSpec) => setSorts((x) => ({ ...x, [tab]: s }));
  const [onlyPick, setOnly] = useState<boolean | null>(null);
  const data = useClassData(isTeacher === true);

  if (isTeacher === null) return <div className="page" role="status">확인 중…</div>;
  if (!isTeacher)
    return (
      <div className="page narrow">
        <h1>선생님 화면</h1>
        <p className="muted">지정된 선생님 계정으로 로그인하면 반 학생들의 과정별 진도를 볼 수 있어요.</p>
        <Link className="btn" to="/">
          홈으로
        </Link>
      </div>
    );

  // '학생 계정만': 학번 형식 계정이 하나라도 있으면 처음에 켬(선생님 테스트 계정이 통계에 섞이지 않게)
  const anyRows = Object.values(data.rows).flat() as ClassRow[];
  const hasStu = anyRows.some((r) => onlyStudents([r], true).length > 0);
  const only = onlyPick ?? hasStu;

  return (
    <div className="page">
      <h1>반 학습 현황</h1>
      <div className="row t-tabs" role="tablist" aria-label="과정" style={{ margin: '0.6rem 0 0.8rem' }}>
        {TABS.map((t) => (
          <button key={t.id} role="tab" aria-selected={tab === t.id} className={`btn small${tab === t.id ? ' primary' : ''}`} onClick={() => go(t.id)}>
            {t.name}
            {t.id !== 'all' && data.rows[t.id as CourseId] && <span className="t-tab-n"> {data.rows[t.id as CourseId]!.length}</span>}
          </button>
        ))}
      </div>
      <div className="row t-tools">
        <input type="search" placeholder="이름·이메일·학번 검색(예: 10203, 1학년 2반)" value={q} onChange={(e) => go(tab, e.target.value)} aria-label="학생 검색" />
        <label className="small t-only">
          <input type="checkbox" checked={only} onChange={(e) => setOnly(e.target.checked)} /> 학생 계정만
        </label>
        <button className="btn small ghost" onClick={data.reload} disabled={data.loading}>
          {data.loading ? '불러오는 중…' : '새로고침'}
        </button>
        {data.at && <span className="faint small">{fmtTime(data.at)} 기준</span>}
      </div>
      {!only && <p className="faint small" style={{ margin: '0 0 0.5rem' }}>모든 계정(선생님 테스트 계정 포함)을 넣었어요.</p>}
      {anyRows.length > 0 && !hasStu && <p className="notice warn small">학생 계정 형식(연도+학번 9자리)으로 확인된 계정이 없어요. 교사 관리에서 계정을 확인해 주세요.</p>}

      {!data.courses || (data.loading && !data.at) ? (
        <p role="status">불러오는 중…</p>
      ) : tab === 'all' ? (
        <AllView courses={data.courses} data={data} q={q} only={only} sort={sort} setSort={setSort} openCourse={(c, email) => go(c, email)} />
      ) : (
        <CourseView course={data.courses.find((c) => c.id === tab)!} rows={data.rows[tab]} err={data.errs[tab]} q={q} only={only} sort={sort} setSort={setSort} />
      )}
      <p className="faint" style={{ marginTop: '0.75rem' }}>
        점수와 잠김·초기화 횟수는 학생 브라우저가 기록한 자기 학습 기록이라 평가 근거가 아니에요. 학생 코드는 서버에 저장하지 않아요. 로그인하지 않고 푼 기록(그 브라우저에만 남음)은 여기에 보이지 않아요.
      </p>
    </div>
  );
}

/** 정렬되는 머리글 */
function Th({ k, sort, setSort, title, children, className }: { k: string; sort: SortSpec; setSort: (s: SortSpec) => void; title?: string; children: ReactNode; className?: string }) {
  const on = sort.k === k;
  return (
    <th scope="col" aria-sort={on ? (sort.desc ? 'descending' : 'ascending') : 'none'} title={title} className={className}>
      <button className="thsort" onClick={() => setSort({ k, desc: on ? !sort.desc : firstDesc(k) })}>
        {children}
        <span aria-hidden>{on ? (sort.desc ? ' ▼' : ' ▲') : ''}</span>
      </button>
    </th>
  );
}

function SortSelect({ sort, setSort, options }: { sort: SortSpec; setSort: (s: SortSpec) => void; options: [string, string][] }) {
  const cur = options.some(([k]) => k === sort.k) ? sort.k : '';
  return (
    <label className="small">
      정렬{' '}
      <select value={cur} onChange={(e) => e.target.value && setSort({ k: e.target.value, desc: firstDesc(e.target.value) })}>
        {!cur && <option value="">(머리글로 정렬 중)</option>}
        {options.map(([k, label]) => (
          <option key={k} value={k}>
            {label}
          </option>
        ))}
      </select>
    </label>
  );
}

function SidTd({ sid }: { sid: StudentId | null }) {
  if (!sid) return <td className="faint">-</td>;
  const p = parsedText(sid);
  return (
    <td className="t-sid">
      {sid.no}
      <div className="faint small">
        {sid.year}
        {p ? ` · ${p}` : ''}
      </div>
    </td>
  );
}

function NameTd({ s }: { s: { name: string; email: string } }) {
  return (
    <td className="name">
      {s.name}
      <div className="faint small">{s.email}</div>
    </td>
  );
}

function Kpis({ items }: { items: [ReactNode, string][] }) {
  return (
    <div className="t-kpis">
      {items.map(([v, label]) => (
        <div key={label} className="t-kpi">
          <b>{v}</b>
          <span>{label}</span>
        </div>
      ))}
    </div>
  );
}

const WEEK = 7 * 24 * 3600 * 1000;
const pct = (a: number, b: number) => (b ? `${Math.round((a / b) * 100)}%` : '-');
const cellCls = (s: number, t: number, part = false) => (t > 0 && s >= t ? 'full' : s > 0 || part ? 'part' : '');

/** 전체 과정: 학생 한 줄에 과정마다 해결 수. 칸을 누르면 그 과정 탭에서 그 학생만 */
function AllView({ courses, data, q, only, sort, setSort, openCourse }: { courses: Course[]; data: ClassData; q: string; only: boolean; sort: SortSpec; setSort: (s: SortSpec) => void; openCourse: (c: CourseId, email: string) => void }) {
  const all = useMemo(() => mergeAll(courses, data.rows), [courses, data.rows]);
  const base = useMemo(() => onlyStudents(all, only), [all, only]);
  const list = useMemo(() => {
    const val = (x: AllLine, k: string): number | string => {
      if (k.startsWith('c:')) {
        const s = x.per[k.slice(2) as CourseId];
        return s ? s.solved / Math.max(1, s.total) + s.adv / 1000 : -1;
      }
      if (k === 'total') return x.solved;
      if (k === 'courses') return Object.keys(x.per).length;
      if (k === 'resets') return x.resets;
      return x.last;
    };
    return sortLines(
      base.filter((s) => matchStudent(s, q)),
      sort,
      val,
    );
  }, [base, q, sort]);
  const n = base.length;
  const now = Date.now();
  const totalAll = all[0]?.total ?? courses.reduce((m, c) => m + c.types.reduce((k, t) => k + t.problems.length, 0), 0);
  const csv = () =>
    downloadText(
      `반현황_전체과정_${today()}.csv`,
      toCsv(
        ['이름', '이메일', ...SID_CSV_HEAD, ...courses.flatMap((c) => [`${c.name} 해결`, `${c.name} 문제 수`]), '전체 해결', '전체 문제 수', '초기화 합계', '마지막 기록'],
        list.map((s) => [s.name, s.email, ...sidCsv(s.sid), ...courses.flatMap((c): (string | number)[] => (s.per[c.id] ? [s.per[c.id]!.solved, s.per[c.id]!.total] : ['', ''])), s.solved, s.total, s.resets, fmtTime(s.last)]),
      ),
    );
  return (
    <div className="stack">
      <Kpis
        items={[
          [n, '학생'],
          [base.filter((s) => Date.parse(s.last) >= now - WEEK).length, '최근 7일 기록'],
          [pct(base.reduce((a, s) => a + s.solved, 0), n * totalAll), '평균 전체 진도'],
          ...courses.map((c): [ReactNode, string] => [base.filter((s) => s.per[c.id]).length, `${short(c.name)} 시작`]),
        ]}
      />
      {courses.some((c) => data.errs[c.id]) && (
        <p className="notice warn small">
          {courses
            .filter((c) => data.errs[c.id])
            .map((c) => `${c.name}: ${data.errs[c.id]}`)
            .join(' / ')}
        </p>
      )}
      <div className="row t-tools">
        <SortSelect
          sort={sort}
          setSort={setSort}
          options={[
            ['sid', '학번순'],
            ['name', '이름순'],
            ['total', '전체 해결 많은 순'],
            ['last', '최근 기록순'],
            ['resets', '초기화 많은 순'],
            ...courses.map((c): [string, string] => [`c:${c.id}`, `${short(c.name)} 진도순`]),
          ]}
        />
        <span className="faint small">
          {list.length}명{q.trim() ? ` (검색: ${q.trim()})` : ''}
        </span>
        <button className="btn small ghost" onClick={csv} disabled={!list.length}>
          CSV 내려받기
        </button>
      </div>
      {n === 0 ? (
        <p className="muted">아직 로그인해 저장한 학생 기록이 없어요.</p>
      ) : (
        <div className="scroll-x card t-wrap" style={{ padding: 0 }}>
          <table className="t-table">
            <thead>
              <tr>
                <Th k="sid" sort={sort} setSort={setSort}>
                  학번
                </Th>
                <Th k="name" sort={sort} setSort={setSort}>
                  학생
                </Th>
                {courses.map((c) => (
                  <Th key={c.id} k={`c:${c.id}`} sort={sort} setSort={setSort} title={`${c.name}: 기본(연습) 해결 수 / 문제 수. 칸을 누르면 그 과정 표에서 이 학생만 봐요`}>
                    {short(c.name)}
                  </Th>
                ))}
                <Th k="total" sort={sort} setSort={setSort} title={`네 과정 기본(연습) 해결 수 합계 / ${totalAll}`}>
                  전체 해결
                </Th>
                <Th k="resets" sort={sort} setSort={setSort} title="유형 집중 풀이에서 3번 잠겨 유형 기록이 처음으로 돌아간 횟수(모든 과정 합계)">
                  초기화
                </Th>
                <Th k="last" sort={sort} setSort={setSort}>
                  마지막 기록
                </Th>
              </tr>
            </thead>
            <tbody>
              {list.map((s) => (
                <tr key={s.user_id}>
                  <SidTd sid={s.sid} />
                  <NameTd s={s} />
                  {courses.map((c) => {
                    const x = s.per[c.id];
                    if (!x) return <td key={c.id} className="faint" title="기록 없음">-</td>;
                    return (
                      <td key={c.id} className={`t-link ${cellCls(x.solved, x.total)}`}>
                        <button className="thsort" onClick={() => openCourse(c.id, s.email)} title={detailTitle(c, x)}>
                          <strong>{x.solved}</strong>/{x.total}
                          {x.adv > 0 && <span className="adv-count"> +{x.adv}</span>}
                          {x.resets > 0 && <span className="t-reset"> ↺{x.resets}</span>}
                        </button>
                      </td>
                    );
                  })}
                  <td>
                    <strong>{s.solved}</strong>/{s.total}
                    <div className="faint small">{pct(s.solved, s.total)}</div>
                  </td>
                  <td>{s.resets || '-'}</td>
                  <td>{fmtTime(s.last)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="faint small">칸 = 기본(연습) 문제 해결 수 / 문제 수, 주황 +숫자 = 심화(선택) 해결 수, ↺숫자 = 유형 초기화 횟수. 과정 칸을 누르면 그 과정 표에서 이 학생의 유형별 기록을 봐요.</p>
    </div>
  );
}

function detailTitle(c: Course, x: CourseSum) {
  const mocks = c.mocks.map((m) => `모의 ${m.n}회 ${mockText(x.mocks[m.key], m.items.length)}`).join(', ');
  return [`${c.name} 기본 해결 ${x.solved}/${x.total}`, x.advTotal ? `심화 ${x.adv}/${x.advTotal}` : '', `초기화 ${x.resets}회`, `지금 잠김 합계 ${x.locks}`, `채점 ${x.tries}회`, mocks, `마지막 기록 ${fmtTime(x.last)}`].filter(Boolean).join(' · ');
}

const mockText = (v: number | undefined, total: number) => (v === undefined || v === MOCK_NONE ? '응시 전' : v === MOCK_RUNNING ? '진행 중' : `${v}/${total}`);

/** 과정 하나: 학생 × 유형·모의고사 */
function CourseView({ course, rows, err, q, only, sort, setSort }: { course: Course; rows: ClassRow[] | undefined; err: string | undefined; q: string; only: boolean; sort: SortSpec; setSort: (s: SortSpec) => void }) {
  const exam = courseMeta(course.id)?.style === 'exam';
  const all = useMemo(() => (rows ? courseLines(course, rows) : []), [course, rows]);
  const base = useMemo(() => onlyStudents(all, only), [all, only]);
  const list = useMemo(() => {
    const val = (x: CourseLine, k: string): number | string => {
      const s = x.sum;
      if (k.startsWith('t:')) {
        const t = s.types[Number(k.slice(2))];
        return t ? t.solved * 100 + t.adv * 10 + t.steps / 10 : 0;
      }
      if (k.startsWith('m:')) return s.mocks[k.slice(2)] ?? MOCK_NONE;
      if (k === 'solved') return s.solved;
      if (k === 'adv') return s.adv;
      if (k === 'resets') return s.resets * 1000 + s.locks;
      if (k === 'tries') return s.tries;
      if (k === 'saw') return s.saw;
      return s.last;
    };
    return sortLines(
      base.filter((s) => matchStudent(s, q)),
      sort,
      val,
    );
  }, [base, q, sort]);
  if (err) return <p className="notice bad">{err}</p>;
  if (!rows) return <p role="status">불러오는 중…</p>;
  const n = base.length;
  const total = course.types.reduce((m, t) => m + t.problems.length, 0);
  const now = Date.now();
  const word = exam ? '연습' : '기본';
  const csv = () =>
    downloadText(
      `반현황_${course.name}_${today()}.csv`,
      toCsv(
        ['이름', '이메일', ...SID_CSV_HEAD, `${word} 해결`, `${word} 문제 수`, ...(exam ? [] : ['심화 해결']), '초기화', ...course.types.map((t) => (exam ? `${t.type}번` : `유형 ${t.type}`)), ...course.mocks.map((m) => `모의 ${m.n}회`), '채점 횟수', '답 확인', '마지막 기록'],
        list.map((s) => [
          s.name,
          s.email,
          ...sidCsv(s.sid),
          s.sum.solved,
          s.sum.total,
          ...(exam ? [] : [s.sum.adv]),
          s.sum.resets,
          ...s.sum.types.map((t) => t.solved),
          ...course.mocks.map((m) => mockText(s.sum.mocks[m.key], m.items.length)),
          s.sum.tries,
          s.sum.saw,
          fmtTime(s.sum.last),
        ]),
      ),
    );
  return (
    <div className="stack">
      <Kpis
        items={[
          [n, '학생'],
          [base.filter((s) => Date.parse(s.sum.last) >= now - WEEK).length, '최근 7일 기록'],
          [pct(base.reduce((a, s) => a + s.sum.solved, 0), n * total), `평균 ${word} 진도`],
          [base.filter((s) => s.sum.solved >= total).length, `${word} 모두 해결`],
          [base.filter((s) => s.sum.resets > 0).length, '초기화된 학생'],
        ]}
      />
      <div className="row t-tools">
        <SortSelect
          sort={sort}
          setSort={setSort}
          options={[
            ['sid', '학번순'],
            ['name', '이름순'],
            ['solved', `${word} 해결 많은 순`],
            ...(exam ? [] : ([['adv', '심화 해결 많은 순']] as [string, string][])),
            ['last', '최근 기록순'],
            ['resets', '초기화 많은 순'],
            ['tries', '채점 많은 순'],
            ['saw', '답 확인 많은 순'],
          ]}
        />
        <span className="faint small">
          {list.length}명{q.trim() ? ` (검색: ${q.trim()})` : ''} · 유형·모의고사 머리글을 눌러도 정렬돼요
        </span>
        <button className="btn small ghost" onClick={csv} disabled={!list.length}>
          CSV 내려받기
        </button>
      </div>
      {n === 0 ? (
        <p className="muted">아직 이 과정 기록이 없어요.</p>
      ) : (
        <div className="scroll-x card t-wrap" style={{ padding: 0 }}>
          <table className="t-table">
            <thead>
              <tr>
                <Th k="sid" sort={sort} setSort={setSort}>
                  학번
                </Th>
                <Th k="name" sort={sort} setSort={setSort}>
                  학생
                </Th>
                <Th k="solved" sort={sort} setSort={setSort} title={`${word} 문제 해결 수`}>
                  {word}
                </Th>
                {!exam && (
                  <Th k="adv" sort={sort} setSort={setSort} title="심화 문제(선택) 해결 수">
                    심화
                  </Th>
                )}
                <Th k="resets" sort={sort} setSort={setSort} title="유형 집중 풀이에서 3번 잠겨 유형 기록이 처음으로 돌아간 횟수(모든 유형 합계)">
                  초기화
                </Th>
                {course.types.map((t, i) => (
                  <Th key={t.type} k={`t:${i}`} sort={sort} setSort={setSort} title={t.typeTitle}>
                    {exam ? `${t.type}번` : `유형 ${t.type}`}
                  </Th>
                ))}
                {course.mocks.map((m) => (
                  <Th key={m.key} k={`m:${m.key}`} sort={sort} setSort={setSort} title={`모의고사 ${m.n}회: 해결 문항 수(끝낸 경우)`}>
                    모의 {m.n}
                  </Th>
                ))}
                <Th k="tries" sort={sort} setSort={setSort}>
                  채점 횟수
                </Th>
                <Th k="saw" sort={sort} setSort={setSort} title="풀기 전에 정답 코드를 본 문제 수">
                  답 확인
                </Th>
                <Th k="last" sort={sort} setSort={setSort}>
                  마지막 기록
                </Th>
              </tr>
            </thead>
            <tbody>
              {list.map((s) => (
                <tr key={s.user_id}>
                  <SidTd sid={s.sid} />
                  <NameTd s={s} />
                  <td>
                    <strong>{s.sum.solved}</strong>/{s.sum.total}
                  </td>
                  {!exam && (
                    <td className="adv-cell">
                      <strong>{s.sum.adv}</strong>/{s.sum.advTotal}
                    </td>
                  )}
                  <td title={`지금 잠김 합계 ${s.sum.locks}`}>{s.sum.resets || '-'}</td>
                  {s.sum.types.map((t, i) => (
                    <td
                      key={i}
                      className={cellCls(t.solved, t.total, t.steps > 0)}
                      title={`${word} 해결 ${t.solved}, 중간 점검 마침 ${t.steps}${exam ? '' : `, 심화 해결 ${t.adv}`}, 지금 잠김 ${t.locks}/${LOCK_LIMIT}`}
                    >
                      {t.solved}/{t.total}
                      {t.adv > 0 && <span className="adv-count"> +{t.adv}</span>}
                      {t.locks > 0 && <span className="t-reset"> 🔒{t.locks}</span>}
                    </td>
                  ))}
                  {course.mocks.map((m) => {
                    const v = s.sum.mocks[m.key];
                    return (
                      <td key={m.key} className={v >= 0 ? cellCls(v, m.items.length, true) : ''}>
                        {v === MOCK_NONE ? '-' : mockText(v, m.items.length)}
                      </td>
                    );
                  })}
                  <td>{s.sum.tries}</td>
                  <td>{s.sum.saw}</td>
                  <td>{fmtTime(s.sum.last)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="faint small">
        유형 칸 = 유형별 {word} 문제 해결 수(5문제 중){exam ? '' : ', 주황 +숫자 = 그 유형의 심화 문제(선택) 해결 수'}, 🔒숫자 = 지금 잠김 횟수(3번이면 그 유형 초기화), 모의 칸 = 모의고사 해결 문항 수(시험을 끝낸 경우).
      </p>
    </div>
  );
}
