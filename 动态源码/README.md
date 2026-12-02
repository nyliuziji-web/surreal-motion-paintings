# 渲染说明

下列命令在仓库根目录运行。

## 八幅网页

直接用 Chromium 系浏览器打开各作品的 `index.html`。自动化渲染时，打开 `index.html?render=1&w=1500`，在 `window.READY` 就绪后调用 `window.render(seconds)`。`window.DUR` 是循环周期，单位为秒。六件 Canvas 作品可通过 `w` 指定渲染宽度。《系鲸人》内部以 1800 × 1125 绘制，《撤火》使用 1500 × 960 的 SVG 坐标系。

批量导出需要 Node.js 22+ 和 Google Chrome。

```sh
npm install
node tools/frames.mjs check
node tools/frames.mjs final --jobs 4 --parts 2
```

在命令末尾加作品名可只运行指定作品，例如 `node tools/frames.mjs final 撤火`。

## 月渡

使用 Python 3.13。单帧与序列使用同一渲染函数，时间从 0 到 10 秒循环。

```sh
python -m pip install -r 动态源码/月渡/requirements.txt
python 动态源码/月渡/moon.py --time 2.5 --width 1000 --output moon.png
python 动态源码/月渡/moon.py --width 1000 --fps 24 --frames 交付/月渡/PNG
```

## 合成单幅循环视频

将 FFmpeg 和 FFprobe 放入 PATH。在 PNG 序列生成后运行以下命令。视频和无损 PNG 序列位于 `交付/`。

```sh
node tools/encode.mjs final
```

正式视频采用 24 fps，覆盖每个周期内的 `0` 到 `DUR × 24 - 1` 帧。《系鲸人》的视频编码会将原始奇数高度调整为偶数。播放器启用循环即可连续观看。
