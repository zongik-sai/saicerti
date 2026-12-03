import { describe, expect, it } from 'vitest';
import type { Course, TypeFile } from '../../src/content/types';
import { courseLines, courseSum, matchStudent, mergeAll, MOCK_NONE, MOCK_RUNNING, sortLines, studentOf, toCsv, type ClassRow } from '../../src/features/teacher/classData';

// 작은 가짜 과정 두 개(유형 2개 × 기본 2문제, 심화 1문제)
const type = (cid: string, n: number, adv = true): TypeFile =>
  ({
    course: cid,
    type: n,
    typeTitle: `유형${n}`,
    kind: 'blank',
    skills: [],
    intro: '',
    problems: ['a', 'b'].map((l) => ({ id: `${cid}-t0${n}-${l}`, version: 1 })),
    ...(adv ? { adv: { problems: [{ id: `${cid}-t0${n}-adv1`, version: 1 }] } } : {}),
  }) as unknown as TypeFile;
const course = (id: string, adv = true): Course =>
  ({ id, name: id.toUpperCase(), exam: '', blurb: '', types: [type(id, 1, adv), type(id, 2, adv)], mocks: [{ n: 1, key: 'm1', items: [{}, {}, {}] }] }) as unknown as Course;
const P = (solved: boolean, extra: object = {}) => ({ ver: 1, steps: [], stepsDone: solved, solved, tries: 2, lastAt: '2026-12-01T00:00:00.000Z', ...extra });
const row = (uid: string, email: string, name: string | null, probs: object, more: object = {}, at = '2026-12-01T09:00:00.000Z'): ClassRow => ({ user_id: uid, email, name, state: { v: 1, probs, ...more }, updated_at: at });

describe('반 학습 현황 계산(선생님 요청 2026-12-03)', () => {
  const pyb = course('pyb');
  const d2 = course('d2', false);

  it('과정 요약: 기본·심화 해결, 초기화·잠김, 채점·답 확인, 모의고사(응시 전·진행 중·끝냄)', () => {
    const s = courseSum(
      pyb,
      {
        v: 1,
        probs: { 'pyb-t01-a': P(true, { sawAnswerAt: '2026-12-01T00:00:00.000Z' }), 'pyb-t01-b': P(true), 'pyb-t02-a': P(false), 'pyb-t01-adv1': P(true), 'pyb-t09-a': P(true) },
        resets: { t02: { at: '2026-12-01T00:00:00.000Z', n: 2 } },
        locks: { t01: ['2026-12-01T01:00:00.000Z'] },
        mocks: { m1: { round: 1, startedAt: '2026-12-01T00:00:00.000Z', endedAt: '2026-12-01T01:00:00.000Z', results: { t01: { score: 100, solved: true, tries: 1, at: '2026-12-01T00:00:00.000Z' } } } },
      },
      '2026-12-01T09:00:00.000Z',
    );
    expect(s).toMatchObject({ solved: 2, total: 4, adv: 1, advTotal: 2, resets: 2, locks: 1, tries: 8, saw: 1, mocks: { m1: 1 } });
    expect(s.types.map((t) => [t.solved, t.adv, t.locks])).toEqual([
      [2, 1, 1],
      [0, 0, 0],
    ]);
    expect(courseSum(pyb, { v: 1, probs: {} }, '').mocks.m1).toBe(MOCK_NONE);
    expect(courseSum(pyb, { v: 1, probs: {}, mocks: { m1: { round: 1, startedAt: '2026-12-01T00:00:00.000Z', results: {} } } }, '').mocks.m1).toBe(MOCK_RUNNING);
  });

  it('전체 과정: 학생(user_id)으로 합치고 기록 없는 과정도 분모에 넣는다', () => {
    const all = mergeAll([pyb, d2], {
      pyb: [row('u1', 'sai202610203@seoulai.sen.hs.kr', '김가', { 'pyb-t01-a': P(true) }, {}, '2026-12-01T09:00:00.000Z')],
      d2: [row('u1', 'sai202610203@seoulai.sen.hs.kr', null, { 'd2-t01-a': P(true, { ver: 2 }), 'd2-t02-b': P(true, { ver: 2 }) }, { resets: { t01: { at: '2026-12-01T00:00:00.000Z', n: 1 } } }, '2026-12-02T09:00:00.000Z'), row('u2', 'teacher@example.com', '선생님', {})],
    });
    const u1 = all.find((x) => x.user_id === 'u1')!;
    expect(u1).toMatchObject({ name: '김가', solved: 3, total: 8, resets: 1, last: '2026-12-02T09:00:00.000Z' });
    expect(Object.keys(u1.per).sort()).toEqual(['d2', 'pyb']);
    expect(u1.sid?.no).toBe('10203');
    const u2 = all.find((x) => x.user_id === 'u2')!;
    expect(u2.per.pyb).toBeUndefined();
    expect(u2.sid).toBeNull();
  });

  it('검색: 이름·이메일·학번 9자리·5자리·학년 반', () => {
    const s = studentOf({ user_id: 'u', name: '박나래', email: 'sai202610203@seoulai.sen.hs.kr' });
    for (const q of ['나래', 'SAI2026', '202610203', '10203', '1학년 2반', '1학년2반', '1학년 2반 3번', '']) expect(matchStudent(s, q), q).toBe(true);
    for (const q of ['2학년', '10204', '김']) expect(matchStudent(s, q), q).toBe(false);
  });

  it('정렬: 학번순(학생 계정 먼저), 이름순, 값순 + 같으면 학번순', () => {
    const lines = courseLines(pyb, [
      row('a', 'sai202620101@seoulai.sen.hs.kr', '다', { 'pyb-t01-a': P(true) }),
      row('b', 'teacher@example.com', '가', { 'pyb-t01-a': P(true), 'pyb-t01-b': P(true) }),
      row('c', 'sai202610105@seoulai.sen.hs.kr', '나', { 'pyb-t01-a': P(true) }),
    ]);
    const ids = (k: string, desc = false) => sortLines(lines, { k, desc }, (x, key) => (key === 'solved' ? x.sum.solved : x.sum.last)).map((x) => x.user_id);
    expect(ids('sid')).toEqual(['c', 'a', 'b']);
    expect(ids('sid', true)).toEqual(['b', 'a', 'c']);
    expect(ids('name')).toEqual(['b', 'c', 'a']);
    expect(ids('solved', true)).toEqual(['b', 'c', 'a']);
  });

  it('CSV: BOM, 따옴표, 수식으로 읽히는 글자 막기', () => {
    const t = toCsv(['이름', '메모'], [['김, 가', '=1+1'], ['"나"', 3]]);
    expect(t.startsWith('﻿')).toBe(true);
    expect(t).toContain('"김, 가",\'=1+1');
    expect(t).toContain('"""나""",3');
  });
});
