# WorkBuddy Android APK（國際版自動抓取）

自動抓取 WorkBuddy **國際版** Android APK 並發布到本倉庫的 release，`releases/latest` 始終指向最新版本。

- 來源直鏈：`https://download.codebuddy.cn/web/workbuddy/workbuddy-ai-latest.apk`（由國際版官網 `https://www.workbuddy.ai/app-download/` 的 JS 提供）
- 注意：這是國際版檔名（帶 `-ai`）；國內版是 `workbuddy-latest.apk`（不同檔案，別混用）。
- 觸發：每 6 小時自動檢查，也可手動 `workflow_dispatch`。
- 更新判定：比對伺服器 ETag，未變就不下載（省頻寬）。
- 版本提取：純 Python 解析 `AndroidManifest.xml`，不需 Android SDK。

Release 內含版本號、包名、ETag、MD5、SHA256 等資訊。
