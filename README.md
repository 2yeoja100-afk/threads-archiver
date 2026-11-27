# 스레드 아카이브

Threads 공식 API의 키워드 검색으로 인기글(TOP)을 주기적으로 모아서, 검색·태그·정렬이 되는 웹페이지로 보여주는 프로그램입니다.
서버 없이 **GitHub Actions(자동 수집) + GitHub Pages(웹페이지)** 로 무료로 돌아갑니다.

```
config.json            키워드·태그·필터 설정
collector.py           수집기 (표준 라이브러리만 사용)
data/posts.json        아카이브 데이터 (자동 누적)
archive.html           데이터가 들어간 보기용 파일 (자동 생성, 더블클릭으로 열기)
index.html             아카이브 웹페이지
refresh_token.py       액세스 토큰 갱신
.github/workflows/     6시간마다 자동 수집
```

## 1. Meta 개발자 앱 만들기

1. https://developers.facebook.com 에서 앱 생성 → 사용 사례로 **"Threads API 액세스"** 선택
2. 권한 추가: `threads_basic`, `threads_keyword_search`
3. 앱 역할 → Threads 테스터에 내 Threads 계정 추가 후, Threads 앱 설정에서 초대 수락
4. 액세스 토큰 발급 → **장기 토큰(60일)** 으로 교환

> ⚠️ `threads_keyword_search` 권한은 **앱 검수(App Review)를 통과해야** 다른 사람의 공개글까지 검색됩니다.
> 검수 전에는 내 계정 글만 검색 결과에 나올 수 있어요. 검수 신청 시 "개인 아카이빙/트렌드 리서치" 용도를 설명하면 됩니다.

## 2. GitHub에 올리고 자동 수집 켜기

1. 이 폴더를 새 GitHub 저장소로 올리기
2. 저장소 Settings → Secrets and variables → Actions → `THREADS_ACCESS_TOKEN` 에 토큰 저장
3. Actions 탭 → **Collect Threads** → Run workflow 로 첫 수집 테스트
4. (공개 저장소일 때만) Settings → Pages → Source를 `main` 브랜치 `/ (root)` 로 설정 → 나오는 주소가 아카이브 페이지

## 아카이브 보기 (비공개 저장소)

수집할 때마다 데이터가 들어간 `archive.html` 이 자동으로 갱신됩니다.
GitHub 저장소에서 `archive.html` 클릭 → 오른쪽 위 **다운로드(⬇) 버튼** → 받은 파일을 더블클릭하면 브라우저에서 열려요.

이후엔 6시간마다 자동으로 모입니다 (`collect.yml` 의 cron으로 주기 변경).

## 3. 키워드 설정 (`config.json`)

```json
{
  "search_type": "TOP",
  "per_keyword_limit": 25,
  "keywords": [
    { "q": "퇴사", "tags": ["직장"] },
    { "q": "자취 꿀팁", "tags": ["생활", "꿀팁"] }
  ],
  "exclude_words": ["광고", "협찬"],
  "min_text_length": 20
}
```

- `search_type`: `TOP` = 인기글, `RECENT` = 최신글
- `tags`: 그 키워드로 잡힌 글에 자동으로 붙는 태그 (웹페이지에서 태그 필터로 사용)
- `exclude_words`: 본문에 들어있으면 저장하지 않음
- 같은 글이 여러 번 잡혀도 중복 저장되지 않고 태그·노출 횟수만 합쳐집니다

## "반응 수"에 대해

Threads API는 **좋아요·답글·리포스트 수를 내 글에 대해서만** 제공하고, 남의 글 수치는 주지 않습니다.
그래서 대신 "얼마나 터졌는지"를 이렇게 기록해요:

- 🔥 **노출 횟수** (`seen_count`): 인기(TOP) 검색 결과에 잡힌 횟수 — 오래 상위권에 머문 글일수록 높음
- **최고 순위** (`best_rank`): 검색 결과에서 가장 높았던 순위

웹페이지에서 "인기순 / 최고 순위순 / 최신 작성순 / 최근 수집순" 정렬이 가능합니다.

## 토큰 갱신 (50일마다)

장기 토큰은 60일 뒤 만료됩니다. 만료 전에:

```bash
THREADS_ACCESS_TOKEN=기존토큰 python refresh_token.py
```

출력된 새 토큰으로 GitHub Secret을 교체하세요.

## 로컬에서 돌려보기

```bash
export THREADS_ACCESS_TOKEN=내토큰
python collector.py
python -m http.server 8000   # → http://localhost:8000
```

## 확인이 필요한 부분

Meta 개발자 문서에 접속할 수 없는 환경에서 만들었기 때문에, 아래는 실제 문서와 한 번 대조해 주세요.

- 엔드포인트 `GET graph.threads.net/v1.0/keyword_search` 와 요청 필드(`FIELDS`, collector.py 상단)
- 하루 검색 호출 한도 (키워드 수 × 하루 실행 횟수가 한도를 넘지 않게)
