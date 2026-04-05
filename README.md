# Game Audio Auto Clicker (单文件 EXE)

> 用于演示“根据系统音频特征触发自动点击”的实现方式。请仅在你有权限的场景使用，遵守游戏和平台规则。

## 功能
- 实时读取 **Windows 系统输出音频（loopback）**。
- 根据两个条件触发鼠标点击：
  - 音量阈值（dB）
  - 主频范围（Hz）
- 支持冷却时间，避免过快连点。
- 可通过 `config.json` 调整参数。

## 目录
- `main.py`：主程序
- `requirements.txt`：依赖
- `build.bat`：一键打包脚本

## 如何生成单文件 EXE
在 Windows 命令行中：

```bat
build.bat
```

打包完成后输出：

```text
dist\GameAudioAutoClicker.exe
```

## 运行
双击 `GameAudioAutoClicker.exe` 即可运行（首次会自动生成 `config.json`）。

## 配置说明（config.json）
```json
{
  "sample_rate": 48000,
  "block_seconds": 0.05,
  "threshold_db": -28.0,
  "freq_min_hz": 800.0,
  "freq_max_hz": 2800.0,
  "cooldown_ms": 250,
  "click_button": "left",
  "show_debug": true
}
```

- `threshold_db`：越大越不敏感（例如 `-20` 比 `-35` 更难触发）。
- `freq_min_hz` / `freq_max_hz`：目标音效频段。
- `cooldown_ms`：每次触发后最短等待时间。

## 调参建议
1. 先开启 `show_debug=true` 观察目标音效出现时的 dB 和频率。
2. 调整 `threshold_db` 直到普通背景音不触发、目标音效能触发。
3. 收窄频段范围减少误触。

## 常见问题
- 若无触发：检查系统默认输出设备是否正确，或放宽阈值与频段。
- 若误触多：提高 `threshold_db`，并缩小 `freq_min_hz/freq_max_hz`。
- 若你希望支持“只在某个窗口激活时点击”，可再加前台窗口判断逻辑。
