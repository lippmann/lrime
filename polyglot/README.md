# LRime 混输 · 1.0.0-beta.1

同一套键码、同一个候选栏。自然码双拼、大千注音、粤拼可同时解码；保留原 LRime 的日文词库、英文词库及自然码 2000 辅码。无需为这些输入方式切换方案。这里的「混输」指同一段键码由各路独立解读、共同显示候选，不是把一段自然码和一段注音拼成一个跨编码词。

## 元书安装（与旧方案并存）

1. 在元书备份现用方案。用「输入方案 → ⋯ → 导入方案」导入 `LRime-1.0.0-beta.1-rime.zip`，将**新目录**设为当前方案并部署。不要覆盖旧的 RimeUserData。
2. 通过 iOS「文件」用元书打开 [lrime-hamster.cskin](skin/lrime-hamster.cskin)，选择「LRIME | 雙拼・注音・粵拼」皮肤。皮肤用元书 Schema v2，若旧版本无法识别，请更新到支持 v2 的版本。
3. 在「键盘设置 → 候选文字」打开「候选 Comment」，不要打开其他方案的字形码提示。Rime 只有注音、粤拼候选自带带调读音；原有英文、日文和自然码仍维持原样。旧自然码 2000 辅码完成提示仍可能自行出现。
4. 在备忘录试 `vsgo`、`ji`、`ji3`，再按 `nei`、「粵5」、`hou`、「粵2」。简体模式再试 `gakushuu`。

键帽同时标注 QWERTY 字母和大千注音，例如 `Q / ㄆ`、`J / ㄨ`。注音二、三、四声及轻声仍用大千的 6/3/4/7；专用「ˉ」键输入注音一声，普通空格可正常选字。粤拼 1–6 用单独的六颗键，不占用数字层；皮肤内部发送 `! @ # $ % ^`。同一套注音声调键也能给自然码双拼筛音，例如 `ji3` 同时给出注音「我」和双拼三声「挤、几」；不打调照旧。两套声调键都不切换方案。

- 未带调时，完整自然码候选优先，注音、粤拼的完整候选紧随；大千声调让注音和带调自然码并行查词；「粵1–6」只查粤拼。
- 中文简繁切换不改写日文候选；注音、粤拼的声调注释不会被简体转换清掉。
- 元书的普通横向候选栏可显示 Comment；公开皮肤参数里没有把每条 Comment 移到候选字正上方的设置。本皮肤不改注释位置。实际位置、触控行为及大型词库在 iPhone 键盘扩展里的资源使用，仍需真机检查。

## 构建与回滚

在仓库根目录运行（Python 3.9+）：

```sh
python3 polyglot/scripts/build_bundle.py --stage /tmp/lrime-stage --zip dist/LRime-1.0.0-beta.1-rime.zip
```

构建器使用固定的上游 Git 提交、沿用原词库，ZIP 内附来源和许可。元书的 `RimeSharedSupport` 提供 OpenCC 与基础配置；不要用此包覆盖共享目录。皮肤源文件和生成脚本在 [skin](skin/)。

退回旧版只需在元书切回原来的**方案目录**和旧皮肤，不需要删词库或重置设置。这个实验版所有新增内容都在 `polyglot/`；旧根目录方案没有被替换。发布前基线是 [`1a0f9ee`](https://github.com/lippmann/lrime/commit/1a0f9eefcbc3aad560066cc1deaf99c40d8b3ec1)。代码级回滚建议 `git revert` 本次发布提交，不要强行重写默认分支历史。

[Rime 粤语词库](https://github.com/rime/rime-cantonese) · [大千注音规则](https://github.com/rime/rime-bopomofo) · [元书方案导入文档](https://ihsiao.com/apps/hamster/v3/docs/guides/schema/)

## 回归测试

Linux 需要 librime 开发包和 Lua 插件。将同一份安装 ZIP 解到一份空目录，再对该目录编译/部署：

```sh
cc polyglot/tests/smoke.c -lrime -ldl -o /tmp/lrime-smoke
export LRIME_USER=/path/to/unpacked/zip
export LRIME_SHARED=/usr/share/rime-data
# 系统使用动态 Lua 插件时，填入 librime-lua.so 的实际位置。
export LRIME_LUA_SO=/path/to/librime-lua.so
/tmp/lrime-smoke deploy
/tmp/lrime-smoke simplified vsgo 'vsgo{space}' ji go ji3 ji= 'ji#' a87 vs=go ma= ma6 ma3 ma4 ma7 'nei%hou@' zunggwok gakushuu denwa benkyou hello > /tmp/lrime-simplified.log
/tmp/lrime-smoke traditional vsgo zunggwok > /tmp/lrime-traditional.log
python3 polyglot/tests/assert_smoke.py /tmp/lrime-simplified.log /tmp/lrime-traditional.log
```
