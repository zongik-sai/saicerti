import type { Course, CourseId, MockFile, MockSet, Problem, TypeFile } from './types';

/** 시험 영역(Data 2급: 교재 단원·시험 문항을 묶는 큰 갈래) */
export interface AreaMeta {
  id: string;
  name: string;
  desc: string;
}

export interface CourseMeta {
  id: CourseId;
  name: string;
  exam: string;
  blurb: string;
  path: string;
  /** 실제 시험 시간(분). 시험 화면에서 확인한 것만 적는다 */
  examMinutes?: number;
  /** 필수 연습 문제 수(홈 진도 막대) */
  total: number;
  /**
   * exam: 시험 문항 번호별 유형을 영역으로 묶어 보여 주고, [심화] 없이 유형마다 연습 5문제.
   * 답(코드) 풀이를 먼저 보여 주고 중간 점검은 '풀이 도움'(선택)으로 둔다(Data 2급, 선생님 요청 2026-11-28)
   */
  style?: 'exam';
  /** style exam: 영역 목록(유형 파일의 area가 이 id) */
  areas?: AreaMeta[];
  /** 컴활: 공통 문제은행에서 이 급수에 맞는 단원·문제만 쓴다(2급이면 level 1 단원·문제를 뺌) */
  level?: 1 | 2;
  /** 유형 번호 표시: exam = '시험 n번'(Data 2급), unit = '단원 n'(컴활) */
  unitLabel?: 'exam' | 'unit';
  /** 과정 화면의 시험 구성 한 줄(없으면 Data 2급 방식으로 객관식·작업형 문항 수를 센다) */
  examNote?: string;
}

/** 컴활 필기 영역(2027~2029 출제기준 과목) */
export const KW_AREAS: AreaMeta[] = [
  { id: 'A1', name: '컴퓨터 일반', desc: '컴퓨터 구조·운영체제(Windows 11)·정보통신·디지털 정보 활용·AI 기초·정보 보안(1급·2급 같은 범위).' },
  { id: 'A2', name: '스프레드시트 일반', desc: '엑셀의 입력·서식·수식과 함수·차트·출력·데이터 관리와 분석·매크로(1급은 배열 수식·VBA까지).' },
  { id: 'A3', name: '데이터베이스 일반', desc: '액세스의 데이터베이스 개념·테이블·쿼리·폼·보고서·매크로와 VBA(1급만).' },
];
/** 컴활 실기 영역(시험 작업 순서) */
export const KP_AREAS: AreaMeta[] = [
  { id: 'B1', name: '기본작업', desc: '데이터 입력, 셀 서식, 조건부 서식, 고급 필터처럼 시트를 꾸미고 걸러 내는 작업이에요.' },
  { id: 'B2', name: '계산작업', desc: '논리·수학·통계·텍스트·날짜·찾기·데이터베이스 함수로 값을 계산해요(1급은 배열 수식·재무·사용자 정의 함수까지).' },
  { id: 'B3', name: '분석작업', desc: '정렬·부분합, 피벗 테이블, 시나리오·목표값 찾기·데이터 표·통합으로 데이터를 분석해요.' },
  { id: 'B4', name: '기타작업', desc: '매크로를 기록하고 차트를 만들거나 고쳐요(1급은 VBA 프로시저까지).' },
  { id: 'B5', name: '데이터베이스 실무', desc: '액세스의 테이블·폼·보고서·쿼리 작업(1급만). 액세스 파일은 브라우저에서 읽을 수 없어 쿼리는 SQL로, 나머지는 설정값으로 연습해요.' },
];

/** Data 2급 영역: YBM DATA 2급 Python 교재 단원(빅데이터·데이터 수집 및 전처리·데이터 탐색과 이해·데이터 분석·데이터 시각화) 순서 */
export const D2_AREAS: AreaMeta[] = [
  { id: 'A1', name: '빅데이터 이해', desc: '빅데이터의 특징과 데이터 분석 절차를 묻는 객관식이에요(시험 1·2번).' },
  { id: 'A2', name: '데이터 수집·전처리', desc: '데이터를 꺼내고 합치고 다듬는 일: 쿼리, 데이터 합치기, 극단치, 자료형·날짜, 파생 변수, 결측치(5·7·8·9·17·19번).' },
  { id: 'A3', name: '데이터 탐색과 이해', desc: '통계량과 분포로 데이터를 살피고, 세고 비율을 구해요(3·4·6·14·15·18번).' },
  { id: 'A4', name: '데이터 분석', desc: '머신러닝 기초와 평가 지표, t-검정, 군집 분석(10·11·12·16·20번).' },
  { id: 'A5', name: '데이터 시각화', desc: '데이터를 묶어 센 결과를 그래프로 그려요(13번).' },
];

/** 과정 목록. ID(pyb·pya)는 진도 저장 키라 바꾸지 않는다. */
export const COURSES: CourseMeta[] = [
  {
    id: 'pyb',
    name: '프로그래밍 Python 기본',
    exam: 'COS Pro 2급 Python 대비',
    blurb: '반복문·조건문·리스트로 푸는 10가지 시험 유형. 빈칸 채우기, 한 줄 수정, 함수 작성을 단계별로 연습해요.',
    path: '/basic',
    total: 50,
  },
  {
    id: 'pya',
    name: '프로그래밍 Python 심화',
    exam: 'COS Pro 1급 Python 대비',
    blurb: '정렬 기준, 슬라이싱, 함수 나누기, 시뮬레이션처럼 한 단계 깊은 10가지 시험 유형을 연습해요.',
    path: '/advanced',
    total: 50,
  },
  {
    id: 'cb',
    name: '프로그래밍 C 기본',
    exam: 'COS Pro 2급 C 대비',
    blurb: '반복문·조건문·배열·문자열을 C로 다루는 10가지 시험 유형. 빈칸 채우기, 한 줄 수정, 함수 작성을 단계별로 연습해요.',
    path: '/c-basic',
    examMinutes: 50,
    total: 50,
  },
  {
    id: 'd2',
    name: 'Data 분석 2급',
    exam: 'YBM DAT 2급(Python) 대비',
    blurb: '실제 시험 20문항의 유형을 5개 영역으로 묶어 유형마다 5문제씩 연습해요. 객관식 이론 12유형과 pandas로 CSV 데이터를 다루는 작업형 8유형.',
    path: '/data2',
    examMinutes: 50,
    total: 100,
    style: 'exam',
    areas: D2_AREAS,
  },
  {
    id: 'kw2',
    name: '컴활 2급 필기 테스트',
    exam: '컴퓨터활용능력 2급 필기(2027~2029 출제기준) 대비',
    blurb: '컴퓨터 일반과 스프레드시트 일반을 단원별 객관식으로 연습해요. 1급 필기와 같은 문제은행을 쓰고, 1급에서는 같은 단원을 더 깊게 다뤄요.',
    path: '/comp2',
    examMinutes: 40,
    total: 82,
    style: 'exam',
    areas: KW_AREAS,
    level: 2,
    unitLabel: 'unit',
    examNote: '실제 시험 40분 · 객관식 40문항(컴퓨터 일반 20 + 스프레드시트 일반 20) · 과목당 40점 이상, 평균 60점 이상',
  },
  {
    id: 'kw1',
    name: '컴활 1급 필기 테스트',
    exam: '컴퓨터활용능력 1급 필기(2027~2029 출제기준) 대비',
    blurb: '컴퓨터 일반·스프레드시트 일반·데이터베이스 일반을 단원별 객관식으로 연습해요. 2급과 같은 단원은 2급 문제에 1급 깊이의 문제를 더했어요.',
    path: '/comp1',
    examMinutes: 60,
    total: 145,
    style: 'exam',
    areas: KW_AREAS,
    level: 1,
    unitLabel: 'unit',
    examNote: '실제 시험 60분 · 객관식 60문항(과목마다 20) · 과목당 40점 이상, 평균 60점 이상',
  },
  {
    id: 'kp2',
    name: '컴활 2급 실기 테스트',
    exam: '컴퓨터활용능력 2급 실기(스프레드시트 실무) 대비',
    blurb: '연습 파일을 내려받아 엑셀에서 작업하고, 저장한 파일을 올리면 이 브라우저 안에서 채점해요(파일은 서버로 가지 않음).',
    path: '/comp2x',
    examMinutes: 40,
    total: 33,
    style: 'exam',
    areas: KP_AREAS.slice(0, 4),
    level: 2,
    unitLabel: 'unit',
    examNote: '실제 시험 40분 · 컴퓨터 작업형 5문항 이내(기본작업 20 · 계산작업 40 · 분석작업 20 · 기타작업 20) · 70점 이상',
  },
  {
    id: 'kp1',
    name: '컴활 1급 실기 테스트',
    exam: '컴퓨터활용능력 1급 실기(스프레드시트·데이터베이스 실무) 대비',
    blurb: '엑셀 작업은 파일을 올려 이 브라우저 안에서 채점하고, 액세스 작업은 쿼리(SQL)와 설정값으로 연습해요. 2급과 같은 단원은 1급 깊이의 문제를 더했어요.',
    path: '/comp1x',
    examMinutes: 90,
    total: 64,
    style: 'exam',
    areas: KP_AREAS,
    level: 1,
    unitLabel: 'unit',
    examNote: '실제 시험 90분(스프레드시트 45 + 데이터베이스 45) · 컴퓨터 작업형 10문항 이내 · 두 과목 모두 70점 이상',
  },
];

export const courseMeta = (id: string): CourseMeta | undefined => COURSES.find((c) => c.id === id);
export const courseByPath = (path: string): CourseMeta | undefined => COURSES.find((c) => c.path === path);

const loaders: Record<CourseId, Record<string, () => Promise<TypeFile>>> = {
  pyb: import.meta.glob<TypeFile>('./pyb/t*.json', { import: 'default' }),
  pya: import.meta.glob<TypeFile>('./pya/t*.json', { import: 'default' }),
  cb: import.meta.glob<TypeFile>('./cb/t*.json', { import: 'default' }),
  d2: import.meta.glob<TypeFile>('./d2/t*.json', { import: 'default' }),
  // 컴활: 필기(kw)·실기(kp) 공통 문제은행을 2급·1급이 함께 쓴다(2급은 level 1 단원·문제를 뺌)
  kw2: import.meta.glob<TypeFile>('./kw/t*.json', { import: 'default' }),
  kw1: import.meta.glob<TypeFile>('./kw/t*.json', { import: 'default' }),
  kp2: import.meta.glob<TypeFile>('./kp/t*.json', { import: 'default' }),
  kp1: import.meta.glob<TypeFile>('./kp/t*.json', { import: 'default' }),
};

const mockLoaders: Record<CourseId, Record<string, () => Promise<TypeFile>>> = {
  pyb: import.meta.glob<TypeFile>('./pyb/mock/t*.json', { import: 'default' }),
  pya: import.meta.glob<TypeFile>('./pya/mock/t*.json', { import: 'default' }),
  cb: import.meta.glob<TypeFile>('./cb/mock/t*.json', { import: 'default' }),
  d2: {},
  kw2: {},
  kw1: {},
  kp2: {},
  kp1: {},
};
/** Data 과정 모의고사: 시험지 순서대로 문항을 담은 파일(mN.json) */
const mockFileLoaders: Partial<Record<CourseId, Record<string, () => Promise<MockFile>>>> = {
  d2: import.meta.glob<MockFile>('./d2/mock/m*.json', { import: 'default' }),
  // 컴활 필기: 2급 40문항(1급은 같은 40문항 + 데이터베이스 20문항, level 1)
  kw2: import.meta.glob<MockFile>('./kw/mock/m*.json', { import: 'default' }),
  kw1: import.meta.glob<MockFile>('./kw/mock/m*.json', { import: 'default' }),
  // 컴활 2급 실기: 한 파일(100점)을 올려 채점
  kp2: import.meta.glob<MockFile>('./kp/mock/m*.json', { import: 'default' }),
  // 컴활 1급 실기(스프레드시트 실무): 한 파일(100점, 매크로가 있어 .xlsm)
  kp1: import.meta.glob<MockFile>('./kp/mock1/m*.json', { import: 'default' }),
};

const advLoaders: Record<CourseId, Record<string, () => Promise<TypeFile>>> = {
  pyb: import.meta.glob<TypeFile>('./pyb/adv/t*.json', { import: 'default' }),
  pya: import.meta.glob<TypeFile>('./pya/adv/t*.json', { import: 'default' }),
  cb: import.meta.glob<TypeFile>('./cb/adv/t*.json', { import: 'default' }),
  // Data 2급·컴활은 [심화] 없이 단원마다 연습 문제(style exam)
  d2: {},
  kw2: {},
  kw1: {},
  kp2: {},
  kp1: {},
};

/** 컴활 공통 문제은행: 2급 과정이면 1급 전용(level 1) 단원·문제를 뺀다 */
export function forLevel(types: TypeFile[], level: 1 | 2 | undefined): TypeFile[] {
  if (level !== 2) return types;
  return types.filter((t) => t.level !== 1).map((t) => ({ ...t, problems: t.problems.filter((p) => p.level !== 1) }));
}

/** Data 과정 문제는 객관식·데이터 문제에 없는 칸(매개변수·예시 등)을 빈 값으로 채워 같은 모양으로 쓴다 */
const PROBLEM_DEFAULTS: Pick<Problem, 'params' | 'returns' | 'funcName' | 'argNames' | 'examples' | 'tests' | 'code' | 'solution'> = { params: [], returns: [], funcName: 'solution', argNames: [], examples: [], tests: [], code: '', solution: '' };
export function normalizeProblem(p: Problem): Problem {
  return { ...PROBLEM_DEFAULTS, ...p };
}
const normalizeType = (t: TypeFile): TypeFile => ({ ...t, problems: t.problems.map(normalizeProblem) });

/** Data 과정 모의고사 파일 → 회별 묶음(문항 키 q01~) */
export function buildMockFiles(files: MockFile[], types: TypeFile[]): MockSet[] {
  return files
    .filter((f) => f && Array.isArray(f.items))
    .sort((a, b) => a.mock - b.mock)
    .map((f) => ({
      n: f.mock,
      key: `m${f.mock}`,
      items: f.items.map((it, i) => {
        const type = types.find((t) => t.type === it.type) ?? { course: f.course, type: it.type, typeTitle: it.typeTitle ?? `유형 ${it.type}`, kind: it.kind, skills: [], intro: '', problems: [] };
        return { type, problem: normalizeProblem(it.problem), key: `q${String(i + 1).padStart(2, '0')}`, kind: it.kind };
      }),
    }));
}

/** 심화 파일을 같은 유형 번호의 기본 유형에 붙인다 */
export function attachAdv(types: TypeFile[], advFiles: TypeFile[]): TypeFile[] {
  const byType = new Map(advFiles.filter((a) => a && Array.isArray(a.problems)).map((a) => [a.type, a]));
  return types.map((t) => {
    const a = byType.get(t.type);
    return a ? { ...t, adv: { intro: a.intro, skills: a.skills ?? [], problems: a.problems } } : t;
  });
}

export const MOCK_SETS = 3;

/** 유형별 모의고사 파일(문제 3개: 1·2·3회) → 회별 묶음 */
export function buildMocks(files: TypeFile[]): MockSet[] {
  const sorted = files.filter((t) => t && Array.isArray(t.problems)).sort((a, b) => a.type - b.type);
  return Array.from({ length: MOCK_SETS }, (_, i) => ({
    n: i + 1,
    key: `m${i + 1}`,
    items: sorted.filter((t) => t.problems[i]).map((t) => ({ type: t, problem: t.problems[i] })),
  }));
}

const cache = new Map<CourseId, Promise<Course>>();

/** 과정의 문제를 불러온다(과정마다 한 번, 필요할 때). */
export function loadCourse(id: CourseId): Promise<Course> {
  let p = cache.get(id);
  if (!p) {
    const meta = courseMeta(id)!;
    const all = (ls: Record<string, () => Promise<TypeFile>>) => Promise.all(Object.values(ls).map((l) => l()));
    const allM = (ls: Record<string, () => Promise<MockFile>> = {}) => Promise.all(Object.values(ls).map((l) => l()));
    p = Promise.all([all(loaders[id]), all(mockLoaders[id]), all(advLoaders[id]), allM(mockFileLoaders[id])]).then(([types, mocks, adv, mockFiles]) => {
      const ts = attachAdv(
        forLevel(types, meta.level)
          .filter((t) => t && Array.isArray(t.problems))
          .map(normalizeType)
          .sort((a, b) => a.type - b.type),
        adv.filter((a) => a && Array.isArray(a.problems)).map(normalizeType),
      );
      return {
        id,
        name: meta.name,
        exam: meta.exam,
        blurb: meta.blurb,
        types: ts,
        mocks: mockFiles.length ? buildMockFiles(mockFiles.map((f) => (meta.level === 2 && f && Array.isArray(f.items) ? { ...f, items: f.items.filter((it) => it.problem?.level !== 1) } : f)), ts) : buildMocks(mocks),
      };
    });
    cache.set(id, p);
    p.catch(() => cache.delete(id));
  }
  return p;
}

export interface Found {
  type: TypeFile;
  problem: Problem;
  index: number;
  /** [심화] 문제인가 */
  adv: boolean;
}

export function findProblem(course: Course, pid: string): Found | null {
  for (const t of course.types) {
    const i = t.problems.findIndex((p) => p.id === pid);
    if (i >= 0) return { type: t, problem: t.problems[i], index: i, adv: false };
    const j = t.adv?.problems.findIndex((p) => p.id === pid) ?? -1;
    if (j >= 0) return { type: t, problem: t.adv!.problems[j], index: j, adv: true };
  }
  return null;
}

/** [기본] 문제 전체(모의고사를 열 조건, 진도 막대) */
export const allProblems = (course: Course): Problem[] => course.types.flatMap((t) => t.problems);
/** [심화] 문제 전체 */
export const allAdvProblems = (course: Course): Problem[] => course.types.flatMap((t) => t.adv?.problems ?? []);
export const typeKey = (t: { type: number }) => `t${String(t.type).padStart(2, '0')}`;
