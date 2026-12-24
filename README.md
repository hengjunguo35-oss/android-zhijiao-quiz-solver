# 智慧职教+ 刷题 Skill（Android ADB）

一个给 AI Agent 用的可复用 Skill：通过 USB ADB 操作安卓手机上的
**“智慧职教 / 智慧职教+”** App（`com.zhjy.study`），按课程目录把没做完的
**在线作业、测验、期末考试和课件任务点**做完。

> 仅用于**用户本人已授权**的账号与课程。不绕过登录、短信验证码、图形验证、监考或付费流程。
> 本仓库**不包含任何题库、答案、课程成绩或用户截图**；每道题由 Agent 按当前屏幕现场判断。

## 能做什么

- 进入课程，读取顶部 **实时成绩** 与 **学习进度 x/y n%**
- 在 **课件目录** 中逐层展开“章 → 节 → 任务点”，用右侧蓝色完成勾找出没完成的内容
- **在线作业 / 测验**：截图读题 → 推理 → 点选 → 确认高亮 → 下一题 → 答题卡核对 → 交卷 → 查分
- **期末考试**：实测的“须作答满 15 分钟才能提交”门槛（倒计时 ≤ `01:45:00` 再提交）
- **文档课件**：水平翻页到最后一页即可完成，学习进度 +1，直到 100%
- 附带可直接运行的 **ADB、OCR、完成勾检测、勾选状态对照、倒计时等待** 脚本

## 仓库内容

| 路径 | 说明 |
|---|---|
| [`android-zhijiao-quiz-solver/`](./android-zhijiao-quiz-solver/) | Skill 源码（可直接复制到 Agent 的 skills 目录） |
| [`android-zhijiao-quiz-solver-skill.zip`](./android-zhijiao-quiz-solver-skill.zip) | 打包好的技能包（解压得到同名文件夹） |
| [`PRIVACY-CHECK.md`](./PRIVACY-CHECK.md) | 脱敏与隐私检查记录 |

## 环境要求

- 安卓手机，已开启“开发者选项 / USB 调试”，并在电脑上授权该手机
- 电脑装有 ADB，`adb devices` 显示 `device`
- Python 3.9+
- Pillow + numpy（仅完成勾检测需要）：

  ```powershell
  python -m pip install -r android-zhijiao-quiz-solver/scripts/requirements.txt
  ```

- Agent 能查看截图（或 Windows 10/11 的 OCR）。OCR 只是辅助，**公式必须裁图放大看**
- Windows 可用 `scripts/ocr.ps1`（系统 OCR 中文语言包）；其它系统可仅用 ADB 脚本 + 视觉

## 安装到 DeepSeek Harness

把技能文件夹复制到工作区 `.dsh/skills/` 下，重新加载技能：

```powershell
Copy-Item -Recurse .\android-zhijiao-quiz-solver "<你的工作区>\.dsh\skills\"
```

然后在会话中加载 `android-zhijiao-quiz-solver`。或直接解压 zip 得到同名文件夹。

## 快速开始

```powershell
$env:ANDROID_SERIAL = '<设备序列号>'   # 多设备时必须；单设备可省略
$env:PYTHONIOENCODING = 'utf-8'
cd android-zhijiao-quiz-solver

python scripts/zj_ui.py devices
python scripts/zj_ui.py start
python scripts/zj_ui.py shot work/current.png
python scripts/zj_ocr.py work/current.png
python scripts/zj_checks.py work/current.png
python scripts/zj_map.py work/current.png
python scripts/zj_wait.py --until 01:45:00
```

`zj_ui.py` 可 `device/shot/tap/swipe/key/ui/focus`；`ADB_PATH` 可指定 adb 路径。
先创建一个独立的 `work/` 保存截图。**截图可能含姓名、学校、成绩、设备号，
不要放进技能目录或提交到 Git。**

> 多设备时，不加 `-s` 的 adb 命令会报 `more than one device/emulator` 且输出为空，
> 看起来就像“界面没变”。此时先设置 `ANDROID_SERIAL` / `ZHIJIAO_SERIAL`。

## 核心流程（详见 SKILL.md）

1. **我的 → 我加入的课程 →（SPOC / 资源库 / MOOC 三个页签）→ 课程**；
   记下学习进度与实时成绩。
2. **作业 / 测验 / 考试** 三个页签逐页滚：找 `未完成` / `开始答题`；
   `状态` 筛选不一定生效，按标题找不要按位置。
3. 点 `开始答题` → 答题 → 右上 `答题卡` 确认全蓝 → `提交试卷` → `确认` →
   列表变 `已完成`、有 `得分`、实时成绩上升。
4. **课件** 页签按 `章 → 节` 展开找没打勾的叶子。文档叶子：点开 → 水平左滑翻页
   → 翻到 `N/N` → 返回 → 学习进度 `+1`。右侧浮动的 AI 助手会挡勾，滚一下再确认。
5. **期末考试**：点 `开始答题` 立刻开考（倒计时 120 分钟）；
   答完 `提交试卷` 会提示“须作答满 15 分钟才能提交试卷”——等倒计时 ≤ `01:45:00` 再交。
   考试列表的“查看”会提示“查看后放弃剩余答题机会”，非必要别点。
6. **最后**：重进课程确认学习进度 `x/x 100%`；作业/测验/考试全为已完成。

## 隐私

- 源码里**没有**设备序列号、手机号、邮箱、姓名、学号、学校、教师、课程名、
  成绩、本地用户名、绝对路径或 Token。
- 设备由运行时 `ANDROID_SERIAL` / `ZHIJIAO_SERIAL` / `--serial` 指定，或由 adb 自动选择唯一设备。
- `.gitignore` 排除了 `work/`、截图、xml、日志等运行产物。
- 详情见 [`PRIVACY-CHECK.md`](./PRIVACY-CHECK.md)。

## 已知限制

- 界面是 X5 WebView，`uiautomator dump` 经常为空/不完整；以**截图 + 视觉**为准。
- 不同分辨率、字体、主题、App 版本的坐标不同；SKILL 里的坐标只是 1080×1920 的示例。
- 视频类课件未实测捷径（文档的“翻到最后一页即完成”已实测）。
- 填空题、上传题、多选/判断等未在本次经验内充分验证；按实际页面判断。
- 未开放 / 需要监考 / 有安全验证的考试不要自动做，交给用户。
- 题库/界面/规则会变；以 App 当前屏幕为准。

## 验证

```powershell
python -m py_compile android-zhijiao-quiz-solver/scripts/zj_ui.py
python -m py_compile android-zhijiao-quiz-solver/scripts/zj_ocr.py
python -m py_compile android-zhijiao-quiz-solver/scripts/zj_checks.py
python -m py_compile android-zhijiao-quiz-solver/scripts/zj_map.py
python -m py_compile android-zhijiao-quiz-solver/scripts/zj_wait.py
python android-zhijiao-quiz-solver/scripts/zj_ui.py --help
```

## License

MIT；见 [`LICENSE`](./LICENSE)。
