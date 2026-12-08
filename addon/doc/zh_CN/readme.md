# 系统托盘列表

## 谨此缅怀 Rui Fontes

本插件的维护和改进是为了纪念于 2026 年 7 月 11 日去世的 Rui Fontes。

Rui 将一生中的大量时光奉献给了让盲人和低视力人士能够使用技术的事业，他的慷慨、才华与奉献精神感动了 NVDA 社区中无数用户和开发者同仁。本项目为纪念他而继续推进，并对他所付出的一切致以由衷的感谢。愿他的工作继续为有需要的人打开一扇扇大门。

---

* 作者：Rui Fontes、Rui Batista、Joseph Lee 及 NVDA 社区贡献者
* Minimum NVDA version: 2026.1
* 最后测试的 NVDA 版本：2026.2

此插件允许您通过列表框读取并激活系统托盘或任务栏中的图标，以便轻松访问和操作这些项目。安装插件后，按一次 NVDA+F11 弹出系统托盘元素对话框，按两次则显示任务栏元素（即当前运行的应用程序）。

请注意，任何屏幕阅读器均可通过 Windows+B 访问系统托盘，通过 Windows+T 访问任务栏。此插件主要用于简化从 JAWS for Windows 的过渡，并避免使用系统键盘方式遍历系统托盘时可能弹出的工具提示。

## 更新日志

### 2026.12.06

* Fixed the system tray and taskbar lists on Windows 11 26H2, where they could fail to open. The lists now work the same way on all Windows 11 releases, including 24H2 and 25H2.
* Fixed the error sound when clicking an item in the list.
* The system tray list no longer includes the Clock and Show desktop buttons.
* The lists now say so when there is nothing to show.
* The minimum supported NVDA version is now 2026.1, so the add-on requires Windows 10 or later.

### 2026.08.24

* 更新了波兰语翻译和文档，由 Kazimierz Parzych 贡献。

### 2026.07.29

* 设置与 NVDA 2026.2 的兼容性。
* 将最低支持的 NVDA 版本更正为 2021.1。
