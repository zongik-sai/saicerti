# saicerti · 자격증 코딩 연습

COS Pro Python·C 시험 유형을 **중간 점검(표 채우기·객관식) → 코드 풀이(자동 채점)** 순서로 연습하는 사이트.

- 주소: https://zongik-sai.github.io/saicerti/
- 과정: 프로그래밍 Python 기본(2급 유형 10개 × 5문제), 프로그래밍 Python 심화(1급 유형 10개 × 5문제), 프로그래밍 C 기본(COS Pro 2급 C 유형 10개 × 5문제), Data 분석 2급(YBM DAT 2급 Python: 시험 1~20번 문항 유형 × 연습 5문제를 영역 5개로 묶음 — 객관식 이론 12유형 + pandas 작업형 8유형, 안내: `docs/D2_BRIEF.md`)
- 컴활 2급·1급 필기·실기 테스트(kw2·kw1·kp2·kp1, 2026-12-06): 필기(`src/content/kw/`)·실기(`src/content/kp/`) 공통 문제은행을 2급·1급이 함께 쓰고(2급은 `level: 1` 단원·문제를 뺌) 1급은 같은 단원을 더 깊게. 실기는 연습 파일(`public/data/kp/`)을 받아 엑셀에서 작업한 뒤 파일을 올리면 브라우저 안 Pyodide + openpyxl(`src/grader/xlsxcheck.py`)로 확인(파일은 서버로 보내지 않음). 필기 모의고사 1회(2급 40·1급 60문항), 실기 모의고사 2급·1급 각 1회(한 파일 100점). 만들기·검수: `tools/gen_kw.py`, `tools/gen_kw_mock.py`, `tools/gen_kp.py`, `tools/gen_kp_mock.py`, `tools/gen_kp_mock1.py`(LibreOffice·node 필요), 안내: `docs/KP_BRIEF.md`
- Data 분석 2급: 객관식은 보기 4개 + 보기별 풀이, 코드 문제는 지어낸 연습용 CSV(`public/data/d2/`, 만들기: `python3 tools/gen_d2_data.py`)를 브라우저 안 Pyodide의 pandas·matplotlib·scipy·scikit-learn으로 실행해 `solution()`의 반환값(그래프 문제는 막대·선의 값)을 예시 데이터 + 숨은 데이터 2개에서 채점. 패키지 wheel은 빌드 때 Pyodide 공식 배포처에서 받아 SHA-256을 확인한 뒤 사이트에 함께 올린다(`.pyodide-pkgs/`, 저장소에는 넣지 않음)
- COS Pro 과정은 유형마다 [기본] 1~5(필수)와 [심화] 1~5(선택, 주황색): 심화는 1→5로 점점 어렵고 중간 점검 6~9단계, 그 유형의 기본 5문제를 모두 푼 뒤 '심화 열기'로 들어감 — `src/content/<과정>/adv/tNN.json`(안내: `docs/ADV_BRIEF.md`)
- 유형 집중 풀이: 문제는 전체화면으로 풀고, 다른 창으로 가거나 전체화면을 나가면 잠김. 한 유형에서 3번 잠기면 그 유형 기록·코드 초안만 처음으로(모의고사·다른 유형은 그대로) — `src/features/focus/`
- 모의고사: 기본 문제(Data 2급은 연습 100문제)를 모두 풀면 열림(과정 화면 맨 아래), 과정마다 1~3회(원본 기출 10문항과 같은 유형·코드, 예시·숨은 테스트만 다름; Data 2급은 원본 20문항 1회 — `src/content/d2/mock/m1.json`), 중간 점검 없이 풀고 시험을 끝내면 결과·해설 공개 — `src/content/<과정>/mock/tNN.json`(안내: `docs/MOCK_BRIEF.md`)
- 채점: 브라우저 안의 파이썬(Pyodide 0.29.5, 사이트에 직접 올림). 예시 + 숨은 테스트(문제마다 10개 이상). 코드는 서버로 가지 않음
- C 채점: 같은 워커에서 C 인터프리터(`src/grader/cinterp.py`, pycparser 3.12)로 실행 — 범위 밖 접근·초기화 안 한 값·무한 반복을 한국어로 알려 줌. 검수 도구가 gcc(-fsanitize)와 결과를 대조
- 그림: 시험지의 이미지(배열 칸·격자·표·도형)는 사진 대신 `figures` 데이터로 다시 그림(확대·다크 모드·화면 읽기 대응) — `src/components/Figure.tsx`
- 기록: Google 로그인 후 Supabase `course_progress`(pyb·pya·cb·d2·kw2·kw1·kp2·kp1)에 문제별 진도만 저장. 코드 초안은 그 기기에만
- 로그인 없이도 문제·모의고사를 풀 수 있음: 기록·초안은 그 브라우저에만(`saicerti:v1:guest:`), 서버·선생님 화면에는 가지 않고 로그인해도 계정 기록과 합치지 않음
- 선생님 메뉴(선생님 계정에만 보임): `#/teacher` 반 현황(전체 과정 한눈에 보기 + 과정별 유형·모의고사 표, 모든 탭에서 이름·이메일·학번 검색, 학번·이름·해결 수·유형·모의고사·초기화·최근 기록 정렬, '학생 계정만', CSV), `#/admin` 교사 관리(계정 목록, 관리자만 교사·관리자 지정·해제 — 배움 숲과 같은 권한 목록이라 두 사이트에 함께 적용)

## 개발

```bash
npm ci
npm run dev            # http://localhost:5174 (개발용 데모 버튼 있음)
npm test               # 단위 테스트
python3 tools/validate.py   # 문제 240개 검수(C는 gcc 대조)
python3 tools/test_cinterp.py  # C 인터프리터 회귀 테스트(gcc 필요)
npm run build          # public/pyodide/ 복사 후 빌드
BASE_PATH=/saicerti/ node scripts/verify-dist.mjs dist
```

문제 형식: `docs/CONTENT_SCHEMA.md` · 문제 만들기 안내: `docs/AGENT_BRIEF.md`(C: `docs/AGENT_BRIEF_C.md`) · C 인터프리터 명세: `docs/CINTERP_SPEC.md`

## 배포 (GitHub Pages)

1. 저장소 Settings → Pages → Source: **GitHub Actions**
2. Settings → Secrets and variables → Actions → **Variables**: `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY` (배움 숲과 같은 공개 값. service_role/secret 키는 넣지 않음)
3. Supabase → Authentication → URL Configuration → Redirect URLs에 `https://zongik-sai.github.io/saicerti/` 추가
4. Supabase SQL Editor에서 saiedu 저장소의 `supabase/migrations/20261026000000_courses.sql` 실행(과목 목록에 pyb·pya·cb·ca·d2·d1·kw2·kw1·kp2·kp1 추가, 여러 번 실행해도 안전)
5. main에 push하면 자동 배포(타입·린트·단위 테스트·문제 검수·빌드 검증 통과 시)
