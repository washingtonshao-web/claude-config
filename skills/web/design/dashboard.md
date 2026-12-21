# Dashboards (看板, type `dashboard`; decided 2026-12-22)

A dashboard is opened again and again to see the same set of numbers, refreshed. A report is read once and argues for something, so it opens with its finding. A dashboard's reader already knows the page: a sentence on top is read once and is in the way every time after. Open on the numbers.

## Models (the owner's picks: open them before building one)
| Page | What to take from it |
|---|---|
| eye.falconshire.com → 电脑与服务器 | One row per machine, one column per measure, a small chart in every cell with its current value printed on it; one switch for the time range |
| eye.falconshire.com → OpenAI 后台 | Four big numbers with their change, then chart plus breakdown side by side, then a ranked table whose rows open a card |
| eye.falconshire.com → 额度与用量 | Every account's figure and reset time in one picture, numbers only; the subject's own art carries the look without taking space from the numbers |
| model-atlas.falconshire.com, first page | A comparison: controls on top, one chart with the names on its marks, the chosen item beside it against the reader's own, every measure in one table below |

## Rules
- **First screen:** numbers and charts, at once. Above them only the switches (tabs, time range, filters). No headline sentence, introduction, or line with the account, the number of items or how to use the page.
- **A sentence on top is allowed only as an answer to the reader's own inputs** and changes with them (Model Atlas: the best fit for the model and priorities chosen). Mark it `data-result`.
- **Headings are names** (系列对比, 每天的播放). They may carry the section's own number (过去 50 小时用了 20.1B tokens); never a question or a verdict.
- **Update time once**, on the tab or in a corner: 02:20. Not repeated per section, and no words about how late the source is.
- **No explanations or disclaimers in view:** not what a figure counts, time zones, snapshot dates, self-checks, what is missing, or what to click. A label that needs a sentence is the wrong label. A value that is our own estimate says 估算 in one word.
- **How it is computed** goes into one folded section at the bottom, or the opened detail.
- **The small line under a number** is a unit, a period or a comparison (比前 7 天少 2%), never a definition.
- **Warnings** appear only when something is wrong and the reader has to know or act: data has stopped, a sign-in is lost, a limit is close. When all is well nothing says so.
- **Order:** totals, then comparison, then every item. A row or mark opens its detail; ranges, filters and the open tab are kept in the URL.
- **Phone:** the same numbers, two tiles to a row; a table keeps the name, the grade or status and the two main measures, and the opened row holds the rest.

Charts, colour, contrast and phone rules stay those of `charts.md` and `page-rules.md`; a dashboard's charts take names as titles, not findings. Either palette works, light and dark.

`shoot.py` and `page_check.py` read the type. The dashboard check fails when the first screen has no numbers or chart, or opens with a sentence as its h1; it lists explanatory lines in view as `floor.explain`: remove each or move it into the folded section.
