/** 문제 데이터 형식(docs/CONTENT_SCHEMA.md). 검수: python3 tools/validate.py */
export type CourseId = 'pyb' | 'pya' | 'cb' | 'd2' | 'kw2' | 'kw1' | 'kp2' | 'kp1';
export type Lang = 'python' | 'c';
/** choice: 객관식(Data 과정의 이론 문제) */
export type ProblemKind = 'blank' | 'fix' | 'write' | 'choice' | 'xlsx';
export type CompareMode = 'exact' | 'float';
export type Json = null | boolean | number | string | Json[] | { [k: string]: Json };

export interface Case {
  args: Json[];
  expected: Json;
  /** Data 과정: 데이터 변형 번호(0 = 예시 데이터, 1·2… = 숨은 데이터) */
  data?: number;
}
export interface Example extends Case {
  explain?: string;
}

export interface InputCell {
  a: string;
  alts?: string[];
}
export type TableCell = string | InputCell;

/** code: 'start'면 그 단계 질문 위에 처음 코드(한 줄 수정이면 틀린 코드)를 줄 번호와 함께 펼쳐 보인다(선생님 요청 2026-11-27) */
interface StepBase {
  id: string;
  explain: string;
  code?: 'start';
}
export type Step =
  | (StepBase & { kind: 'mcq'; q: string; options: string[]; answer: number })
  | (StepBase & { kind: 'table'; title?: string; prompt: string; columns: string[]; rows: TableCell[][]; check?: string })
  | (StepBase & { kind: 'short'; q: string; a: string; alts?: string[]; check?: string });

/** 문제 속 그림(시험지의 이미지를 화면에서 다시 그림). 설명 글에서 한 줄짜리 `{{fig:ID}}`로 넣는다 */
export type Figure =
  | { id: string; kind: 'cells'; caption?: string; alt: string; index?: (string | number)[] | 'auto' | 'auto1'; values: (string | number)[]; highlight?: number[]; dim?: number[]; marks?: { at: number; label: string }[]; arrows?: { from: number; to: number; label?: string; both?: boolean }[]; groups?: { from: number; to: number; label: string }[] }
  | { id: string; kind: 'grid'; caption?: string; alt: string; rows: (string | number)[][]; rowLabels?: string[]; colLabels?: string[]; highlight?: [number, number][]; dim?: [number, number][] }
  | { id: string; kind: 'table'; caption?: string; alt: string; head: string[]; rows: (string | number)[][]; highlight?: number[] }
  | { id: string; kind: 'svg'; caption?: string; alt: string; svg: string }
  /** 줄 번호를 붙인 코드(컴활 VBA 등, 들여쓰기 그대로) */
  | { id: string; kind: 'code'; caption?: string; alt: string; code: string };

/** C 문제 채점 정보: 숨긴 길이 매개변수(예: arr_len = len(arr)), 배열 반환 길이 */
export interface CSpec {
  derived?: Record<string, string>;
  ret?: { len?: string };
}

export interface Problem {
  id: string;
  version: number;
  title: string;
  statement: string;
  params: string[];
  returns: string[];
  funcName: string;
  argNames: string[];
  examples: Example[];
  code: string;
  blanks?: { answer: string; alts?: string[] }[];
  bugLine?: number;
  solution: string;
  tests: Case[];
  compare?: CompareMode;
  inputCheck?: string;
  steps: Step[];
  explain: string;
  figures?: Figure[];
  cspec?: CSpec;
  /** Data 과정: 유형과 다른 형식일 때만(예: 검정·군집 유형 안의 함수 작성 문제) */
  kind?: ProblemKind;
  /** 객관식: 보기 4개, 정답 번호(0부터), 보기마다 왜 맞고 틀린지 */
  choice?: { options: string[]; answer: number; why: string[] };
  /** Data 과정 코드 문제: 읽는 CSV 파일(public/data/d2/), plot이면 solution()이 그린 그래프로 채점 */
  data?: { files: string[]; plot?: boolean };
  /** Data 과정: 정답 예시(형식만, 예: "0.12") */
  answerFormat?: string;
  /** 컴활 공통 문제은행: 1이면 1급 과정에만 나오는 문제(같은 단원을 1급에서 더 깊게) */
  level?: 1;
  /** 컴활 실기: 연습 파일(public/data/kp/)을 엑셀에서 작업해 올리면 브라우저 안에서 확인할 항목 */
  xlsx?: XlsxTask;
}

/** 컴활 실기 엑셀 작업(파일 올려 채점, 선생님 요청 2026-12-06). 확인은 src/grader/xlsxcheck.py */
export interface XlsxTask {
  /** 내려받을 연습 파일 이름(public/data/kp/) */
  file: string;
  /** 지시사항(시험지처럼 번호 순서대로) */
  tasks: string[];
  /** 확인 항목(형식: docs/KP_BRIEF.md). 배점 합계 = 이 문제 점수 */
  checks: XlsxCheck[];
  /** 매크로 작업이면 .xlsm으로 저장해 올린다 */
  macro?: boolean;
}

export interface XlsxCheck {
  /** 확인 종류: value·formula·numfmt·font·fill·align·merge·border·cf·dv·sorted·chart·pivot·macro·sheet 등 */
  t: string;
  /** 학생에게 보이는 확인 내용(예: 'E3:E12에 판매 금액') */
  label: string;
  points: number;
  [k: string]: Json;
}

/** 문제의 형식(문제에 따로 적혀 있으면 그것, 아니면 유형의 형식) */
export const kindOf = (type: { kind: ProblemKind }, p: { kind?: ProblemKind }): ProblemKind => p.kind ?? type.kind;

/** 심화 문제 묶음(src/content/<과정>/adv/tNN.json, id <과정>-tNN-adv1~adv5). 필수가 아니고, 그 유형의 기본 5문제를 모두 풀면 열 수 있다 */
export interface AdvSet {
  intro: string;
  skills: string[];
  problems: Problem[];
}

export interface TypeFile {
  course: CourseId;
  type: number;
  typeTitle: string;
  kind: ProblemKind;
  /** 기본 python */
  lang?: Lang;
  skills: string[];
  intro: string;
  /** [기본] 1~5 */
  problems: Problem[];
  /** [심화] 1~5(불러올 때 adv 파일에서 붙임) */
  adv?: AdvSet;
  /** Data 2급·컴활: 시험 영역 id(CourseMeta.areas) */
  area?: string;
  /** 컴활 공통 문제은행: 1이면 1급 과정에만 나오는 단원(2급 과정에서는 뺌) */
  level?: 1;
  /** Data 2급: 유형의 핵심 개념(2~4문장 + 작은 표 예시)과 더 배울 배움 숲 Data 단원 */
  concept?: Concept;
}

export interface Concept {
  text: string;
  table?: { head: string[]; rows: (string | number)[][] };
  saiedu?: { unit: number; title: string };
}

/** 모의고사 한 회: 원본 유형 1~10이 한 문제씩(같은 유형의 1·2·3회는 예시·테스트만 다름) */
export interface MockItem {
  type: TypeFile;
  problem: Problem;
  /** 기록 키(없으면 유형 키 tNN). Data 과정은 문항 번호 q01~q20 */
  key?: string;
  /** 문항 형식(없으면 문제·유형의 형식) */
  kind?: ProblemKind;
}

/** Data 과정 모의고사 파일(src/content/d2/mock/mN.json): 시험지 순서대로 문항(유형 번호·형식·문제) */
export interface MockFile {
  course: CourseId;
  mock: number;
  items: { type: number; kind: ProblemKind; problem: Problem; /** 단원에 속하지 않는 문항(컴활 실기 종합)의 표시 이름 */ typeTitle?: string }[];
}
export interface MockSet {
  n: number;
  key: string;
  items: MockItem[];
}

export interface Course {
  id: CourseId;
  name: string;
  exam: string;
  blurb: string;
  types: TypeFile[];
  mocks: MockSet[];
}

export const KIND_LABEL: Record<ProblemKind, string> = {
  blank: '빈칸 채우기',
  fix: '한 줄 수정',
  write: '함수 작성',
  choice: '객관식',
  xlsx: '엑셀 작업',
};

export const KIND_TASK: Record<ProblemKind, string> = {
  blank: '빈칸을 채워 코드를 완성해요.',
  fix: '틀린 한 줄만 고쳐요(두 줄 이상 바꾸면 채점하지 않아요).',
  write: 'solution 함수를 직접 작성해요.',
  choice: '보기 중 알맞은 답을 하나 골라요.',
  xlsx: '연습 파일을 엑셀에서 작업해 저장한 뒤 올려요.',
};
