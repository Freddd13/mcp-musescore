# 用钢琴净书技能看自己的谱

附上 PDF 或 MSCZ，在 Codex 里写一句你想解决的问题。已关联本项目的电脑直接使用 `$piano-engraving`。先看谱和读谱建议，无需启动 MuseScore。

> 用 $piano-engraving 看第 49 到 52 小节。左手八分音符忽紧忽松，哪一处值得调？把两手放在一起解释，原件别动。

> 用 $piano-engraving 看这一页。挑最容易弹错的一处和最值得保留的一处，告诉我为什么。

需要看图时可以接着说“在副本上试一次，给我同一行的前后图。改了分组或记法的地方另外列出来”。想用正在编辑的选区，见 [MuseScore 里的雕版操作](engraving/IMPLEMENTATION.md)。

## 先看一个现成例子

[三张琶音图](engraving/V1_TRIAL.md)的旋律和字体相同。选第二张的理由很简单，降号看清了，原来已经按住的低音也不会被误认成要再弹一次。

还可以[按曲名查 146 份谱](engraving/corpus/INDEX.md)，或从[两手对齐、连梁、力度、分行等问题](engraving/README.md)进入。正文是目前的判断，末尾保留当时的详细研究记录。

## 一边看谱一边查

在这台电脑上打开项目里的 `tmp/engraving/corpus/index.html`，输入曲名、编号或“换手”“跨小节”这样的关键词。选中曲目，右边就显示对应的原谱页。点谱面看大图，点“打开原 PDF”从当前页继续。也可以直接打开离线包里的 `reading.html` 查文字。

试试搜 A080，展开“对照着读”，点《Kuchizuke Diamond》。两处都把梁连过了小节线，看看各自到了新小节要不要立即弹一个新音。串烧可以在同一份谱里比较第 27 页和第 64 页的尾声。

改过笔记后，可在项目根目录用 Python 3.10 或更高版本重建目录。第一条命令复用原有的本机谱图，同时更新曲名索引。第二条只生成文字版，文件中不含本机路径和谱图。

```text
python tools/engraving/build_catalog.py
python tools/engraving/build_catalog.py --portable output/engraving/v1.1.0/reading.html
```

## 按具体问题定位来源

在项目根目录用 Python 3.10 或更新版本运行。检索只用本机文件。

```text
python skills/piano-engraving/scripts/engraving_library.py --topic spacing --query "左手 八分音符" --limit 3
python skills/piano-engraving/scripts/engraving_library.py --topic cases --query "Kura Kura"
python skills/piano-engraving/scripts/engraving_library.py --topic piano --query "第97小节 渐强"
python skills/piano-engraving/scripts/engraving_library.py --topic spacing --query "共同Segment" --notes
```

`--list-topics` 列出 20 个专题。省略 `--query` 可看这个专题的全部文件。通常先看返回的标题、摘录和行号。要查早期测量、失败版本或旧术语时，加 `--notes` 一起搜索原始笔记。

## 本地发现与维护方式

本机完整研究版用目录联接，指向项目下的 `skills/piano-engraving`。项目更新后打开新会话即可。第一次关联时，在项目根目录运行以下命令。

```powershell
pwsh -NoProfile -File tools/engraving/install_skill.ps1
```

如果已有同名个人目录，脚本会保留它。也可直接告诉 Codex“读取本项目的 `skills/piano-engraving/SKILL.md`，按它审谱”。单独复制技能时，把 `--repo` 指向含 `docs/engraving` 的完整项目或解压目录，也可设置 `MCP_MUSESCORE_DIR`。

MuseScore 随包的离线简版和这里的完整知识库分开更新。库里保留文字、原始测量和自制例子。官谱、教材原图、用户工程、字体和运行程序留在原处。

[1.1.0 版本记录](ENGRAVING_RELEASES.md) · [早期安装说明](ENGRAVING_SKILL_HISTORY_0_34.md)
