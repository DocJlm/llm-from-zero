# 700 次回答，换一批题有多大影响

这是本书构造的计数练习。保留 70 道题，每题做 10 次，共答对 555 次。没有使用模型输出、用户资料或付费服务。Python 3.10 或更新版本的标准库即可。无需联网。

## 先用两道题试试

解压后打开能看见 labs 和 LICENSE.md 的目录，在这里打开终端。前两行输入各题的答对次数。接下来的三行改用七十道题的预设，最后两行检查全部预设与测试用例。

```sh
python -B -X utf8 labs/203-repeat-trials/repeat_trials.py --counts 5,5
python -B -X utf8 labs/203-repeat-trials/repeat_trials.py --counts 0,10
python -B -X utf8 labs/203-repeat-trials/repeat_trials.py
python -B -X utf8 labs/203-repeat-trials/repeat_trials.py --moves 55
python -B -X utf8 labs/203-repeat-trials/repeat_trials.py --moves 110
python -B -X utf8 labs/203-repeat-trials/repeat_trials.py --check
python -B -X utf8 -m unittest discover -s labs/203-repeat-trials
```

第一组两题都对一半，第二组一道全错、一道全对。如果换掉第二组中的一道题，整份成绩可能变动很大。两组的正确率都是 50%，按题估计的标准误分别是 0 和 50 个百分点。第一组的零只说明两道题观察到的得分一样。两道题太少，不能据此断定新题的表现没有波动。

## 怎样读七十道题的输出

初始有 5 道题各对 7 次，65 道各对 8 次。从左边第一道还答对过的题移出一个正确结果，交给右边最后一道还没全对的题。命令中的移动次数始终从初始分配算起。命令可以独立运行。

- 移动 0、55、110 次时，按题估计的标准误依次是 0.3100、3.4432、4.8254 个百分点。三种分配的正确率保留一位小数都是 79.3%。
- 若当作 700 次同分布且独立的二值试验，按总比例代入的标准误都是 1.5317 个百分点。这个独立假设可能与实际观测方式不符。
- 按题估计时，先求每题正确率的样本标准差，再除以题数的平方根。它假设题目之间可以作为独立抽样单位，包含有限次作答带来的波动。若题目共享文章，要从共同来源重新考虑分组。

`repeat_trials.py` 负责移动和计算。`reference.json` 每行前 3 个值是移动次数、按题和按次的标准误，后 11 个数分别表示答对 0 次到答对 10 次的题目数。`test_repeat_trials.py` 用标准库的样本标准差再核一次，并枚举四题的 14641 种可能分配。

想用别的题数，传给 `--counts` 的值用英文逗号隔开。每题仍须有 10 个可判定结果。缺失不能填成答错，重复次数不一也不能直接沿用这个输入格式。

## 来源与许可

题目分配和脚本为本书原创。规模的阅读背景见 [Claude Opus 5.6 与 Sonnet 5.6 系统卡](https://assets.claude.com/7996e9381a207d0a7254bfc3aa6d8a39cb4f5fa9.pdf#page=225)的第 8.5、8.6 节。报告没有提供这里的七十个题分。实验没有复原真实作答。全书许可和改编说明见包内的 LICENSE.md 与 THIRD_PARTY_NOTICES.md。
