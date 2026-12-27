# lux-nx-tools

NX 电极火花位缩放插件（Siemens NX 10.0 / NXOpen Python）。

- `dialog_parts/lux_spark_gap_dialog.py.part01` ~ `part08`：火花位缩放对话框（方形缩放/方形分割平移/圆形摇摆/球形摇摆），当前测试版 v219，因文件较大分片存放，按顺序拼接即完整文件 `lux_spark_gap_dialog.py`。对话框选择的是整个电极实体，不是面；另有可选的 `centerSelect`（中心基准面，定 Z 向）和 `showInfoToggle`（结果显示）。
- `lux_gap_check.py`：火花位检查 v2（测试阶段）。

## v219 / 检查 v2 更新（2026-12-27，待实机测试）

按 GitHub 用户审查修复：

- 检查程序 `AskFaceProps` 法向改读下标 5（下标 1 是一阶导数，旧版读错，面匹配/期望距离/模式判断可能不准）。
- 检查程序 `AskStringInput` 改 Python 两参数签名并检查取消响应；输入无效或取消不再默认按 0.07/圆形继续，取消选择恢复原图显示。
- 主程序临时 WCS 在 `finally` 中保证恢复，异常退出也不留到下一次运行。
- 主程序去重区分 Apply/OK：失败后同参数点 Apply 可重试，Apply 后点 OK 不重复运行，成功后同参数 Apply 防重复。
