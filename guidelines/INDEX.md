# Guideline index / 准则索引

This file groups the 32 guidelines by family. It is **not** injected into agent configs
(the installer reads `01-*.md` … `32-*.md` only; `index.md` is skipped).

本文件按族给 32 条准则分组；它**不会**被注入到 agent 配置（安装器只读 `01-*.md` … `32-*.md`，跳过 `index.md`）。

## Families / 分组

| Family / 族 | Guidelines | Theme |
|---|---|---|
| Measurement and evidence / 测量与证据 | 01, 02, 08, 16, 29 | measure before changing; recompute numbers; mark unverified; beware proxy anchors; match criterion granularity to the fact |
| Assertions and criteria / 断言与判据 | 05, 06, 07, 25 | two-sided assertions; when is the criterion false; a second path for negatives; a truncated view is not the whole |
| Guards and self-proof / 守卫与自证 | 09, 10, 17, 18, 19, 20, 21 | wired vs seen; feed the known-bad sample; half a fix; one-sided guards; read the subject's own declaration; hidden defaults; visible thresholds |
| Change, history and authorization / 变更、历史与授权 | 03, 04, 11, 14, 15, 27 | restore from history; explicit paths; human authorization; edited vs loaded; a fix removes what depended on the bug; fresh vs reachable |
| Artifacts, text and intermediaries / 产物、文本与中间层 | 22, 23, 24, 28, 31 | delimiters in content; name where a rule applies; list the domain first; intermediaries rewrite text; output stays out of its own scan |
| Process and long-horizon maintenance / 流程与长期维护 | 12, 13, 26, 30, 32 | prediction expiry; admission is not cleanup; mechanism self-service rate; stop conditions for optimization; measured value equals written value |

## Overlaps and subsets / 重叠与包含关系

- 05, 06, 16, 18, 29 are one family (an assertion/guard must be falsifiable in both directions).
- 07 is a subset of 25 (a pipe is one kind of truncated view).
- 13, 26, 27, 30 come from the same class of incident (a system that keeps running while measurable effort drifts elsewhere).
- 32 (measured equals written) is the constructive counterpart of 16 (a proxy anchor can be wrong in both directions).
