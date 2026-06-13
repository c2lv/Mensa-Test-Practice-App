# 멘사 연습 앱 (Expo + TypeScript)

목 데이터로 전체 흐름(홈 → 풀이 → 결과 → 기록)이 도는 클라이언트입니다.
서버가 준비되면 `src/repositories/index.ts` 한 줄만 바꿔 실연동으로 전환합니다.

## 실행 방법

이 컨테이너에서는 네트워크가 막혀 있어 직접 실행 검증을 하지 못했습니다.
아래 절차를 **본인 PC**에서 따라 하면 실기기(Expo Go)에서 바로 확인됩니다.

### 1. 빈 Expo 프로젝트 생성

```bash
npx create-expo-app@latest mensa-app
cd mensa-app
```

> 최신 `create-expo-app` 기본 템플릿은 이미 Expo Router 기반입니다.

### 2. 필요한 패키지 추가

```bash
npx expo install expo-image zustand @react-native-async-storage/async-storage
```

(`expo-router`, `@expo/vector-icons`, `react-native-safe-area-context` 등은 기본 템플릿에 포함되어 있습니다.)

### 3. 코드 교체

- 생성된 프로젝트의 `app/` 폴더 **안 내용을 모두 지우고**, 제공된 `app/` 폴더의 파일들을 넣습니다.
- 제공된 `src/` 폴더를 프로젝트 루트에 통째로 복사합니다.

최종 구조:

```
mensa-app/
 ├ app/
 │   ├ _layout.tsx      # 루트 Stack
 │   ├ index.tsx        # ① 홈
 │   ├ quiz.tsx         # ② 풀이 (핵심)
 │   ├ result.tsx       # ③ 결과
 │   ├ custom.tsx       # ④ 커스텀 테스트
 │   └ history.tsx      # ⑤ 기록
 └ src/
     ├ models/types.ts
     ├ repositories/    # 인터페이스 + 목 + 실서버 스텁 + 주입
     ├ store/quizStore.ts
     ├ storage/history.ts
     └ theme.ts
```

### 4. 실행

```bash
npx expo start
```

폰에 **Expo Go** 앱을 깔고 터미널의 QR 코드를 스캔하면 실기기에서 바로 뜹니다.

## 서버 연동 전환

`src/repositories/index.ts` 에서 주석을 바꿉니다.

```ts
// export const repository: TestRepository = new MockRepository();
export const repository: TestRepository = new ApiRepository();
```

그리고 `src/repositories/apiRepository.ts` 의 `BASE_URL` 을 실제 서버 주소로 바꾸면 됩니다.
화면 코드는 전혀 건드리지 않습니다.

## 알려진 한계 / 다음 작업

- **다시 풀기 버튼**: 현재 "홈으로"와 동일하게 동작합니다. 같은 모드로 즉시 재시작이 필요하면 별도 구현이 필요합니다(커스텀은 설정값 보관 필요).
- **상태 복구**: 앱 종료·네트워크 끊김 시 진행 복구는 아직 없습니다(일정상 후순위).
- **이미지 분리 방식**: 보기 이미지는 개별 URL 4개를 받는 전제입니다. 한 장 크롭 방식으로 바꾸려면 `quiz.tsx` 의 보기 렌더링만 교체하면 됩니다(모델·화면 흐름 불변).
