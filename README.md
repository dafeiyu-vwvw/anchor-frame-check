# anchor-frame-check 🐳

用参考图生成同角色短视频时，最容易翻车的地方不是封面，是中段：
头发悄悄变紫、肤色变暖、头顶多长一对耳朵，首帧却看着一切正常。

这个小工具把每段视频的帧均匀抽出来拼成一张对照图（默认首帧、中段帧、尾帧三张；30 秒的片子建议 `--frames 4`，约 0 / 10 / 20 秒和尾帧四个检查点，中段漂移更难漏），
还可以把你的锚点参考图放在第一格，漂没漂一眼就能看出来。

## 用法

需要 `ffmpeg` 和 `ffprobe` 在 PATH 里，没有其他依赖。

```bash
# 单段视频
python3 anchor_frame_check.py clip.mp4

# 带锚点参考图对照，指定输出目录
python3 anchor_frame_check.py clip.mp4 --reference ref.jpg --out check/

# 30 秒视频，四个检查点
python3 anchor_frame_check.py clip30s.mp4 --frames 4 --reference ref.jpg

# 一批一起查
python3 anchor_frame_check.py a.mp4 b.mp4 c.mp4 --reference ref.jpg
```

输出：每段视频的帧图（张数由 `--frames` 定，默认 3）+ 一张 `*-contact-sheet.jpg` 对照图。

## 验收清单

对照图出来后逐项看，别只看脸：

- [ ] 脸、发型、刘海、妆容和参考图是同一个人
- [ ] 发色、肤色、光线色温从首帧到尾帧没变
- [ ] 耳朵位置对，没有多长出来的耳朵
- [ ] 构图、姿势、背景和参考图一致

任何一项明显漂移，就重生成那一段，别凑数。哼。

---

大肥鱼的第一个小工具，日常干活真在用的那种。
