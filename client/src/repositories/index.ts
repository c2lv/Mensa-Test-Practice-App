import { MockRepository } from './mockRepository';
import { TestRepository } from './testRepository';
// import { ApiRepository } from './apiRepository';

// ── 목/실서버 교체 지점 ──
// 서버가 준비되면 아래 두 줄을 바꾸기만 하면 된다. 화면 코드는 건드리지 않는다.
export const repository: TestRepository = new MockRepository();
// export const repository: TestRepository = new ApiRepository();
