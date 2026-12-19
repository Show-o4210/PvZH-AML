# 提取、预览与导出一个动作

先按[静态拼图](sprites.md)准备 Python 环境和同一套输入。确认命令行可以运行 FFmpeg，另备足够空间。本页只读源资源，使用独立的新输出目录，避免旧帧、旧报告与现有视频混入。

## 从一个待机动作开始

在仓库根目录运行。把示例文件和角色根替换成自己的数据。片段过滤按名称子串匹配，可能命中多段。

```powershell
ffmpeg -version
python -B Library-docs/14.动画资源提取/examples/extract_animation_mov.py input/autotagged/sample_1 --uuid sample-root --bundles input/autotagged --cab-index input/cab_index.json --clip idle --keep-frames --include-mov --output out-motion
```

1. 打开 `out-motion/report.json`，检查根、依赖、命中的 clips 和色键。片段为空要查绑定和过滤词。根选择和控制器无法确认时，枚举出来的片段不能自动算作角色动作。
2. 按每个动作的 `clip.json` 检查 fps、duration、frames、empty_frames、unmatched_path_hashes。先排除未解依赖与路径错误。当前取样数按 round(duration × fps) + 1 计算，取样不超过结束时间，缺采样率时用 30。帧数除以 fps 可能与源时长不同。别反向改写键时间。
3. 检查保留的 PNG 序列。选首帧、显隐切换两侧、最大位移与末帧，按[换帧与曲线](../../knowledge/animation/clip.md)和[排序与固定画布](../../knowledge/animation/render.md)检查。首帧与静态拼图要在同一片段、同一世界参考系比较，两种输出可能使用不同边距和密度。
4. 默认 MP4 是带色键背景的 H.264 视频，不含真实透明通道。可选 MOV 用 PNG 编码保留 RGBA。用支持透明通道的解码器回读，比较分辨率、帧数和边缘像素；不要按播放器黑底判定透明度。

## 再试小批量

```powershell
python -B Library-docs/14.动画资源提取/examples/batch_extract_animations.py --index input/cards.json --bundles input/autotagged --cab-index input/cab_index.json --limit 1 --workers 1 --output out-motion-batch
```

查看 `批量处理报告.json` 与单卡结果。续跑依赖当前输入、脚本和相关 Python 库版本的签名，保留旧报告或旧 MP4 本身不足以证明本轮成功。更换资源、算法或编码环境时改用新目录。确认先前失败原因消除后才用 `--retry-errors`；空间不足先停止。签名和文件存在性不能证明视频内容正确。

**如果要改动画**，先列出原控制器映射、相对路径、曲线、事件和外部引用，用独立候选验证同相位姿态、切换时刻、命中事件和回读。写回和实机另行判断，参见[能力对照](../../knowledge/animation/support.md)。本页没有把导出视频作为可回写的 Unity 资源。
