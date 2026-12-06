# 컴활 문제 만들기(kw 필기 · kp 실기) — 선생님 요청 2026-12-06

- 과정 4개: `kw2` 컴활 2급 필기 테스트(/comp2) · `kw1` 컴활 1급 필기 테스트(/comp1) · `kp2` 컴활 2급 실기 테스트(/comp2x) · `kp1` 컴활 1급 실기 테스트(/comp1x).
- **공통 문제은행**: 필기 `src/content/kw/tNN.json`, 실기 `src/content/kp/tNN.json`을 2급·1급이 함께 쓴다.
  - 2급 과정은 `level: 1`인 단원·문제를 뺀다(`forLevel`, `CourseMeta.level`). 1급은 모두 쓴다.
  - 같은 단원을 1급에서 더 깊게: 같은 단원 파일에 `level: 1` 문제를 더한다. 1급 전용 단원(데이터베이스)은 단원에 `level: 1`.
  - 문제 id(`kw-t01-a`, `kp-t04-b`)는 진도 키라 바꾸지 않는다. 고치면 version을 올린다. 과정별 진도는 따로(kw2·kw1 각각) 저장된다.
- 필기: `tools/gen_kw.py`에서 쓰고 실행하면 JSON이 만들어진다(정답 자리는 고르게 섞음, 표·코드는 그림으로).
- 실기(엑셀): `tools/gen_kp.py`가 연습 파일(`public/data/kp/<id>.xlsx`)·모범 풀이(`.kp-ref/`)를 만들고, LibreOffice로 다시 계산해 값 확인의 `expected: 'auto'`를 채운 뒤, 브라우저와 같은 Pyodide + `src/grader/xlsxcheck.py`(`tools/xlsx_runner.mjs`)로 **모범 풀이 = 만점, 손대지 않은 연습 파일 = 만점 아님**을 확인한다. `soffice`·`node` 필요.
  - 피벗 테이블은 openpyxl로 만들 수 없어 `tools/lo_pivot.py`(LibreOffice UNO DataPilot → xlsx)로 모범 풀이를 만들어 만점을 확인한다(`lo_pivot=[행, 열, 값:함수;…, 위치, 필터]`).
  - 매크로·시나리오·사용자 정의 함수는 모범 풀이를 만들 수 없어 `noref`(연습 파일이 만점이 아닌지만 확인), 데이터 표는 `refskip=['datatable']`(값만 모범 풀이로 확인) — 실제 엑셀 파일로 확인 필요(미검증).
  - 액세스(1급 데이터베이스 실무)는 브라우저에서 .accdb를 읽을 수 없어 객관식(설정값·SQL)으로 연습한다.
- 채점(파일 올려 채점): 학생이 엑셀에서 작업·저장한 .xlsx/.xlsm을 올리면 같은 워커의 Pyodide에서 openpyxl(MIT, wheel 직접 호스팅)로 읽어 확인한다. **파일은 서버로 보내거나 저장하지 않는다.** 확인 항목이 모두 맞아야 해결.
- 확인 종류(`xlsx.checks[].t`): value(엑셀이 저장한 계산 결과) · formula(수식인지, funcs 모두/anyFuncs 하나 이상) · array(배열 수식) · numfmt · font · fill(표준 색 RGB) · align · merge · border · cf(조건부 서식: 범위·수식·서식) · dv · empty · sheet · name · formulaAny · outline · chart(kind·barDir·grouping·title·series·refs·legend·dataLabels·secondary·combo) · pivot(at·rows·cols·pages·data) · macro(.xlsm·단추·연결 매크로) · scenario · protect · autofilter · colwidth · rowheight · comment · hyperlink.
- 2010 이후 함수는 파일 안에서 `_xlfn.` 접두사가 붙는다(모범 풀이에서 `_xlfn.RANK.EQ`처럼 쓴다).
- 서버: saiedu `supabase/migrations/20261026000000_courses.sql`의 과목 목록에 kw2·kw1·kp2·kp1을 넣었다(SQL Editor에서 다시 실행해야 로그인 기록이 서버에 저장됨).
- 집중 풀이: 엑셀 작업(kind xlsx) 문제는 엑셀로 옮겨 가 작업하고 파일 선택 창을 열어야 하므로 잠금 없이 푼다(App.tsx ProblemRoute). 필기·액세스 객관식은 다른 과정처럼 잠금(한 단원에서 3번 → 그 단원 초기화).
- 필기 모의고사: `src/content/kw/mock/m1.json`(`tools/gen_kw_mock.py`) — 앞 40문항은 2급·1급 공통, 뒤 20문항은 1급 데이터베이스(level 1, 2급 과정에서는 뺌). 문항 키 q01~q60. 2급 실기 모의고사 `src/content/kp/mock/m1.json` + `public/data/kp/kp-m1.xlsx`(`tools/gen_kp_mock.py`, 한 파일 100점, 모의고사 화면에서 올려 제출). 1급 실기(스프레드시트) 모의고사 `src/content/kp/mock1/m1.json` + `kp-m2.xlsx`(`tools/gen_kp_mock1.py`, 매크로 포함 .xlsm, 매크로·데이터 표 24점은 모범 풀이로 확인 못 함). `tools/gen_kp.py`는 kp-m*.xlsx를 지우지 않는다.
