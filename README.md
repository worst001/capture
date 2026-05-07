# Camera Capture Service

本项目用于通过 USB 摄像头按需抓取照片。当前版本提供 HTTP 接口，适合让另一个 ESP 研发项目在特定时机调用 `/capture`，把中间圆形设备的照片保存下来用于后续分析。

## 环境准备

建议使用 Python 3.10 或更新版本。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 配置

默认配置在 `config.yaml`：

```yaml
camera:
  index: 0
  width: 1280
  height: 720
  fps: 30
  backend: dshow
  warmup_frames: 5

capture:
  output_dir: captures
  image_format: jpg
  jpeg_quality: 95
```

常用调整：

- 如果打开的不是目标摄像头，把 `camera.index` 改成 `1`、`2` 等。
- 如果画面卡顿或花屏，把分辨率先降到 `640x480` 或 `1280x720`。
- Windows 下优先使用 `dshow`；如果设备不兼容，可试 `msmf` 或 `auto`。

## 预览摄像头

先用预览脚本确认画面、角度和焦距：

```powershell
python scripts\preview_camera.py
```

预览窗口快捷键：

- `q` 或 `Esc`：退出。
- `s`：保存一张测试图到 `captures/preview.jpg`。

也可以临时指定摄像头编号：

```powershell
python scripts\preview_camera.py --index 1
```

## 启动服务

产线本机通常会把 `ai-dialog-backend` 跑在 `8000`，因此摄像头服务默认建议使用 `8001`：

```powershell
uvicorn src.server:app --host 127.0.0.1 --port 8001
```

启动后打开：

- `http://127.0.0.1:8001/docs`：交互式接口文档。
- `http://127.0.0.1:8001/health`：摄像头健康检查。

## HTTP 调用

检查服务：

```powershell
Invoke-RestMethod http://127.0.0.1:8001/health
```

拍照：

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8001/capture `
  -ContentType "application/json" `
  -Body '{"label":"esp_device"}'
```

返回示例：

```json
{
  "ok": true,
  "path": "D:\\Claude Code\\production-lines\\esp32-p4-ai-guzu\\Repos\\gitee\\xiyouwangluo\\capture\\captures\\20260503_213500_123456_esp_device.jpg",
  "width": 1280,
  "height": 720,
  "timestamp": "2026-05-03T21:35:00+08:00",
  "metadata_path": "D:\\Claude Code\\production-lines\\esp32-p4-ai-guzu\\Repos\\gitee\\xiyouwangluo\\capture\\captures\\20260503_213500_123456_esp_device.json"
}
```

每次拍照会保存：

- 一张图片：`captures/*.jpg`
- 一份元数据：`captures/*.json`

## 给另一个项目使用

另一个 ESP 研发项目可以在需要抓图时发送 HTTP 请求到本服务：

```text
POST http://127.0.0.1:8001/capture
```

如果另一个项目不在同一台电脑上运行，把启动命令里的 host 改成：

```powershell
uvicorn src.server:app --host 0.0.0.0 --port 8001
```

然后用这台电脑的局域网 IP 访问，例如：

```text
POST http://192.168.1.10:8001/capture
```

## 产线调试证据

在 ESP32-P4 AI 谷子产线中，屏摄证据不只保留在本项目 `captures/` 临时目录。完成一次关键调试后，把对应的 `*.jpg` 和 `*.json` 复制到产线任务 run 目录，例如：

```text
ProductionLines/esp32-p4-ai-guzu/tasks/08-firmware-ai-integration/logs/<run_id>/
```

LCD 调试时每个关键判断点拍 1 张即可；如果线条或闪烁状态变化明显，最多拍 3 张。建议使用能对应测试阶段的 label，例如 `lcd_pattern_vertical`、`lcd_color_white`、`lcd_color_red`、`lcd_raw_diag`。

## 后续建议

等采集稳定后，可以在此项目继续增加：

- 自动裁剪画面中心圆形设备区域。
- 拍照前等待曝光稳定。
- 为每次拍照加入设备编号、固件版本、测试步骤等业务字段。
