# Handoff

## Background

原本偵測錯誤可能回傳全零，持續命中時也可能無限改寫。

## Status

偵測錯誤會停止流程。改寫總額度預設三次，最後一次仍會複查。CLI 失敗時以狀態碼 1 結束。離線回歸測試涵蓋三個後端，不含真實模型或外部服務驗收。

## Open Issues

None

## Next Steps

None
