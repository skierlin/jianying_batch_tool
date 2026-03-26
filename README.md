# JianyingBatchTool - 剪映批量替换工具

基于 [pyJianYingDraft](https://github.com/GuanYixuan/pyJianYingDraft) 的剪映草稿批量替换工具，一键替换背景视频素材，保留所有文字效果、音乐和字幕。

## 功能

- 加载剪映 5.9 草稿模板
- 批量替换背景视频素材，生成多个新草稿
- 保留模板中的文字、字幕、音效、转场等所有效果
- 可选自动导出视频（通过 UI 自动化控制剪映）
- 支持拖拽添加视频文件
- 自动记忆上次的配置

## 截图

![UI](https://img.shields.io/badge/GUI-PyQt5-green)

## 环境要求

- **剪映 5.9**（6.0+ 版本加密了草稿文件，不支持模板模式）
- Windows 系统（自动导出功能依赖 Windows UI 自动化）

## 快速开始

### 方式一：直接运行（需要 Python 3.8+）

```bash
pip install pyJianYingDraft PyQt5
python app.py
```

### 方式二：打包为 exe（双击即用，无需 Python）

```bash
# 双击 build.bat，自动安装依赖并打包
# 产物：dist/JianyingBatchTool.exe
```

## 使用步骤

1. **准备模板**：用剪映 5.9 创建一个草稿，设置好文字、音乐、字幕等效果
2. **打开工具**：运行 `JianyingBatchTool.exe` 或 `python app.py`
3. **选择草稿文件夹**：指向剪映的草稿存储位置（通常在 `JianyingPro Drafts`）
4. **选择模板草稿**：下拉列表会自动列出可用的未加密草稿
5. **添加替换视频**：点击"添加文件"或直接拖拽视频文件到列表
6. **开始处理**：点击"开始处理"，每个视频会生成一个新草稿

### 自动导出（可选）

勾选"自动导出视频"后，工具会通过 UI 自动化控制剪映逐个导出视频：

- 需要剪映 5.9 已打开并停在**目录页**
- 导出过程中会控制鼠标，建议闲时运行
- 确保有导出权限（不使用 VIP 功能或已开通 VIP）

## 草稿文件夹路径

剪映草稿通常存储在：

```
C:\Users\<用户名>\AppData\Local\JianyingPro\User Data\Projects\com.lveditor.draft
```

也可以在剪映中查看：**设置 → 草稿位置**

## 关于剪映版本

| 功能 | 剪映 5.9 | 剪映 6+ |
|------|----------|---------|
| 草稿生成 | ✅ | ✅ |
| 模板加载/替换 | ✅ | ❌（加密） |
| 自动导出 | ✅ | ✅（≤6.x） |

> 关于剪映 5.9 的自动升级问题，可参见 [pyJianYingDraft 相关 issue](https://github.com/GuanYixuan/pyJianYingDraft/issues/115)

## 致谢

- [pyJianYingDraft](https://github.com/GuanYixuan/pyJianYingDraft) - 剪映草稿生成及导出 Python 库

## License

MIT
