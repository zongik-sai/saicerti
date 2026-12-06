import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import type { Problem } from '../content/types';
import { KIND_LABEL, KIND_TASK } from '../content/types';
import { inline } from '../components/Rich';
import { BASE_URL } from '../lib/config';
import { py, type XlsxOutput } from '../grader/client';
import type { ProbState } from '../features/progress/model';

const MAX_BYTES = 8 * 1024 * 1024;

interface Props {
  problem: Problem;
  ps: ProbState | undefined;
  update: (fn: (p: ProbState) => ProbState) => void;
  nextPath: string | null;
  onNext: () => void;
  homePath: string;
}

/**
 * 컴활 실기 엑셀 작업(선생님 요청 2026-12-06: 파일 올려 채점).
 * 연습 파일을 내려받아 엑셀에서 작업 → 저장한 파일을 올리면 이 브라우저 안(Pyodide·openpyxl)에서만 확인한다.
 * 파일은 서버로 보내거나 저장하지 않는다.
 */
export function XlsxPanel({ problem, ps, update, nextPath, onNext, homePath }: Props) {
  const x = problem.xlsx!;
  const solvedNow = !!ps?.solved;
  const [busy, setBusy] = useState(false);
  const [out, setOut] = useState<XlsxOutput | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [fileName, setFileName] = useState<string | null>(null);
  const [showAnswer, setShowAnswer] = useState(false);
  const [confirmAnswer, setConfirmAnswer] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const total = x.checks.reduce((a, c) => a + c.points, 0);

  const onFile = async (f: File | undefined) => {
    if (!f) return;
    setErr(null);
    setOut(null);
    setFileName(f.name);
    if (!/\.(xlsx|xlsm)$/i.test(f.name)) {
      setErr('엑셀 파일(.xlsx 또는 .xlsm)만 올릴 수 있어요. 엑셀에서 ‘다른 이름으로 저장’ → Excel 통합 문서(*.xlsx)로 저장해 주세요.');
      return;
    }
    if (f.size > MAX_BYTES) {
      setErr('파일이 너무 커요(8MB 이하).');
      return;
    }
    setBusy(true);
    try {
      const r = await py().checkXlsx(await f.arrayBuffer(), x.checks);
      if (r.kind === 'fail') {
        setErr(r.message);
        return;
      }
      setOut(r.out);
      const ok = r.out.score === r.out.total;
      update((p) => ({ ...p, tries: p.tries + 1, solved: p.solved || ok, solvedAt: p.solvedAt ?? (ok ? new Date().toISOString() : undefined) }));
    } finally {
      setBusy(false);
      if (input.current) input.current.value = '';
    }
  };

  return (
    <div className="card">
      <div className="code-head">
        <span className="badge xlsx">{KIND_LABEL.xlsx}</span>
        <span className="task">{KIND_TASK.xlsx}</span>
      </div>
      <ol className="xlsx-steps">
        <li>
          <a className="btn small" href={`${BASE_URL}data/kp/${x.file}`} download={x.file}>
            ⬇ 연습 파일 받기 ({x.file})
          </a>
        </li>
        <li>
          엑셀에서 아래 지시사항대로 작업하고 저장해요{x.macro ? <b> (매크로가 있으니 ‘Excel 매크로 사용 통합 문서(*.xlsm)’로 저장)</b> : ''}.
          <div className="faint small">내려받은 파일이 ‘제한된 보기’로 열리면 위쪽 노란 줄의 [편집 사용]을 눌러야 고칠 수 있어요.</div>
        </li>
        <li>
          저장한 파일을 올려요. 파일은 <b>이 브라우저 안에서만</b> 확인하고 어디에도 보내지 않아요.
          <div className="row" style={{ marginTop: '0.35rem' }}>
            <label className={`btn primary${busy ? ' disabled' : ''}`}>
              {busy ? '확인하는 중…' : '📤 작업한 파일 올려 채점'}
              <input ref={input} type="file" accept=".xlsx,.xlsm" hidden disabled={busy} onChange={(e) => void onFile(e.target.files?.[0])} />
            </label>
            {fileName && <span className="faint small">{fileName}</span>}
          </div>
          {busy && <p className="faint small">처음 한 번은 엑셀 파일을 읽는 도구를 불러오느라 10~30초쯤 걸려요.</p>}
        </li>
      </ol>

      <div className="sec">
        <h3>지시사항 ({total}점)</h3>
        <ol className="xlsx-tasks">
          {x.tasks.map((t, i) => (
            <li key={i}>{inline(t)}</li>
          ))}
        </ol>
      </div>

      {err && (
        <p className="notice warn" role="alert">
          {err}
        </p>
      )}
      {out && (
        <div className={`notice ${out.score === out.total ? 'good' : 'bad'}`} role="status">
          <strong>
            {out.score === out.total ? '🎉 모두 맞았어요!' : '아직 다른 곳이 있어요.'} {out.score}/{out.total}점
          </strong>
          <ul className="xlsx-results">
            {out.results.map((r, i) => (
              <li key={i} className={r.ok ? 'ok' : 'no'}>
                <span aria-hidden>{r.ok ? '✓' : '✗'}</span> {r.label} <span className="faint">({r.points}점)</span>
                {!r.ok && r.msg && <div className="faint small">{r.msg}</div>}
              </li>
            ))}
          </ul>
        </div>
      )}

      {solvedNow && (
        <div className="solved-box">
          <h3>🎉 해결했어요!</h3>
          <p>{inline(problem.explain)}</p>
          {problem.solution && <AnswerText text={problem.solution} />}
          <div className="row">
            {nextPath ? (
              <button className="btn small primary" onClick={onNext}>
                다음 문제 →
              </button>
            ) : (
              <Link to={homePath} className="btn small primary">
                과정 화면으로
              </Link>
            )}
          </div>
        </div>
      )}
      {!solvedNow && (ps?.tries ?? 0) >= 2 && (
        <div style={{ marginTop: '0.8rem' }}>
          {!showAnswer && !confirmAnswer && (
            <button className="btn small ghost" onClick={() => setConfirmAnswer(true)}>
              막혔어요 · 풀이 보기
            </button>
          )}
          {confirmAnswer && !showAnswer && (
            <span className="row">
              <span className="faint">풀이를 보면 ‘답을 보고 풂’으로 기록돼요. 볼까요?</span>
              <button
                className="btn small"
                onClick={() => {
                  setShowAnswer(true);
                  update((p) => ({ ...p, sawAnswerAt: p.sawAnswerAt ?? new Date().toISOString() }));
                }}
              >
                볼게요
              </button>
              <button className="btn small ghost" onClick={() => setConfirmAnswer(false)}>
                조금 더 해 볼게요
              </button>
            </span>
          )}
          {showAnswer && (
            <div className="explain revealed">
              <p style={{ marginTop: 0 }}>{inline(problem.explain)}</p>
              {problem.solution && <AnswerText text={problem.solution} />}
              <p className="faint" style={{ margin: '0.4rem 0 0' }}>
                풀이대로 다시 작업해 저장한 파일을 올려 보세요.
              </p>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/** 풀이(작업 순서·수식). 줄마다 한 단계 */
export function AnswerText({ text }: { text: string }) {
  return (
    <ol className="xlsx-answer">
      {text
        .split('\n')
        .filter((l) => l.trim())
        .map((l, i) => (
          <li key={i}>{inline(l)}</li>
        ))}
    </ol>
  );
}

/** 모의고사의 엑셀 작업: 올리면 점수만 기록하고(100점 환산) 어떤 항목이 틀렸는지는 시험을 끝낸 뒤 해설에서 확인 */
export function MockXlsxPanel({ problem, submittedTimes, onSubmit, onNext }: { problem: Problem; submittedTimes: number; onSubmit: (r: { score: number; solved: boolean }) => void; onNext: (() => void) | null }) {
  const x = problem.xlsx!;
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const onFile = async (f: File | undefined) => {
    if (!f) return;
    setErr(null);
    setNote(null);
    if (!/\.(xlsx|xlsm)$/i.test(f.name)) {
      setErr('엑셀 파일(.xlsx 또는 .xlsm)만 올릴 수 있어요.');
      return;
    }
    if (f.size > MAX_BYTES) {
      setErr('파일이 너무 커요(8MB 이하).');
      return;
    }
    setBusy(true);
    try {
      const r = await py().checkXlsx(await f.arrayBuffer(), x.checks);
      if (r.kind === 'fail') {
        setErr(r.message);
        return;
      }
      const score = r.out.total ? Math.round((r.out.score / r.out.total) * 100) : 0;
      onSubmit({ score, solved: r.out.score === r.out.total });
      setNote(`제출했어요(${submittedTimes + 1}번째, ${f.name}). 점수는 시험을 끝내면 보여요. 다시 올리면 마지막 파일로 채점해요.`);
    } finally {
      setBusy(false);
      if (input.current) input.current.value = '';
    }
  };
  return (
    <div className="card">
      <div className="code-head">
        <span className="badge xlsx">{KIND_LABEL.xlsx}</span>
        <span className="task">{KIND_TASK.xlsx}</span>
      </div>
      <ol className="xlsx-steps">
        <li>
          <a className="btn small" href={`${BASE_URL}data/kp/${x.file}`} download={x.file}>
            ⬇ 모의고사 파일 받기 ({x.file})
          </a>
        </li>
        <li>
          시트마다 지시사항대로 작업하고 저장해요(‘제한된 보기’면 [편집 사용]).
          {x.macro && <b> 매크로가 있으니 ‘Excel 매크로 사용 통합 문서(*.xlsm)’로 저장해요.</b>}
        </li>
        <li>
          <label className={`btn primary${busy ? ' disabled' : ''}`}>
            {busy ? '확인하는 중…' : '📤 작업한 파일 올려 제출'}
            <input ref={input} type="file" accept=".xlsx,.xlsm" hidden disabled={busy} onChange={(e) => void onFile(e.target.files?.[0])} />
          </label>
        </li>
      </ol>
      <div className="sec">
        <h3>지시사항(100점)</h3>
        <ol className="xlsx-tasks">
          {x.tasks.map((t, i) => (
            <li key={i}>{inline(t)}</li>
          ))}
        </ol>
      </div>
      {err && (
        <p className="notice warn" role="alert">
          {err}
        </p>
      )}
      {note && (
        <div className="notice ok" role="status">
          {note}
          {onNext && (
            <div style={{ marginTop: '0.4rem' }}>
              <button className="btn small primary" onClick={onNext}>
                다음 문항 →
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
