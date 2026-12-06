import { readdirSync, readFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import type { TypeFile } from '../../src/content/types';
import { COURSES, forLevel } from '../../src/content';

const root = join(__dirname, '..', '..', 'src', 'content');
const load = (bank: string): TypeFile[] =>
  readdirSync(join(root, bank))
    .filter((f) => /^t\d{2}\.json$/.test(f))
    .sort()
    .map((f) => JSON.parse(readFileSync(join(root, bank, f), 'utf8')) as TypeFile);

describe('컴활 공통 문제은행(선생님 요청 2026-12-06)', () => {
  const kw = load('kw');
  const kp = load('kp');

  it('과정 이름 뒤에 ‘테스트’, 2급·1급이 같은 문제은행을 쓴다', () => {
    for (const id of ['kw2', 'kw1', 'kp2', 'kp1']) {
      const m = COURSES.find((c) => c.id === id)!;
      expect(m.name.endsWith('테스트')).toBe(true);
      expect(m.style).toBe('exam');
    }
  });

  it('2급 과정은 1급 전용 단원·문제를 빼고, 1급은 모두 쓴다(공통 문제 id는 같다)', () => {
    for (const [bank, ts] of [['kw', kw], ['kp', kp]] as const) {
      const two = forLevel(ts, 2);
      const one = forLevel(ts, 1);
      const ids2 = two.flatMap((t) => t.problems.map((p) => p.id));
      const ids1 = one.flatMap((t) => t.problems.map((p) => p.id));
      expect(ids2.every((i) => ids1.includes(i)), bank).toBe(true);
      expect(two.some((t) => t.level === 1)).toBe(false);
      expect(two.flatMap((t) => t.problems).some((p) => p.level === 1)).toBe(false);
      expect(ids1.length).toBeGreaterThan(ids2.length);
      expect(new Set(ids1).size).toBe(ids1.length);
      expect(COURSES.find((c) => c.id === `${bank}2`)!.total).toBe(ids2.length);
      expect(COURSES.find((c) => c.id === `${bank}1`)!.total).toBe(ids1.length);
    }
  });

  it('공통 단원마다 1급에서 더 깊은 문제가 있다', () => {
    for (const t of [...kw, ...kp].filter((x) => x.level !== 1 && x.type !== 13)) expect(t.problems.some((p) => p.level === 1), `${t.course} t${t.type}`).toBe(true);
  });

  it('객관식 정답이 한 자리에 몰리지 않는다', () => {
    const pos = [0, 0, 0, 0];
    for (const t of kw) for (const p of t.problems) pos[p.choice!.answer]++;
    const total = pos.reduce((a, b) => a + b, 0);
    for (const n of pos) expect(n / total).toBeLessThan(0.35);
  });

  it('엑셀 작업은 연습 파일이 있고, 값 확인의 기댓값이 채워져 있다', () => {
    for (const t of kp)
      for (const p of t.problems)
        if (p.xlsx) {
          expect(existsSync(join(__dirname, '..', '..', 'public', 'data', 'kp', p.xlsx.file)), p.id).toBe(true);
          for (const c of p.xlsx.checks) if (c.t === 'value') expect(c.expected === 'auto' || c.expected == null, `${p.id} ${c.label}`).toBe(false);
        }
  });

  it('필기 모의고사 1회: 2급 40문항(공통), 1급은 데이터베이스 20문항을 더해 60문항', () => {
    const m = JSON.parse(readFileSync(join(root, 'kw', 'mock', 'm1.json'), 'utf8')) as { items: { type: number; kind: string; problem: { id: string; level?: number; choice: { answer: number } } }[] };
    expect(m.items).toHaveLength(60);
    expect(m.items.filter((it) => it.problem.level !== 1)).toHaveLength(40);
    expect(m.items.slice(0, 20).every((it) => it.type <= 7)).toBe(true);
    expect(m.items.slice(20, 40).every((it) => it.type >= 8 && it.type <= 16)).toBe(true);
    const bankIds = new Set(kw.flatMap((t) => t.problems.map((p) => p.id)));
    expect(m.items.some((it) => bankIds.has(it.problem.id))).toBe(false);
    const pos = [0, 0, 0, 0];
    for (const it of m.items) pos[it.problem.choice.answer]++;
    for (const n of pos) expect(n / 60).toBeLessThan(0.4);
  });

  it('글 속 {{fig:ID}}는 그 문제의 그림을 가리킨다', () => {
    for (const t of kw)
      for (const p of t.problems) {
        const used = [...p.statement.matchAll(/\{\{fig:([\w-]+)\}\}/g)].map((x) => x[1]);
        expect(used.sort(), p.id).toEqual((p.figures ?? []).map((f) => f.id).sort());
        for (const f of p.figures ?? []) expect(f.alt.length).toBeGreaterThan(10);
      }
  });
});
