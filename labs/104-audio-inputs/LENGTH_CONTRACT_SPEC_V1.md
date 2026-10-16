# 长度、mask与输入记录：执行前规格

2026-10-16。只读取已经冻结的B层结果并做新的作者算例，不重新执行重采样/Whisper前端或学习模型。NumPy和标准库；新输出目录必须不存在。全部固定输入由本规格、脚本和authored-cases.json共同保留，真实保存数据与作者设定的分片场景分别标记。

| ID | 预先规定的检查 |
|---|---|
| L01 | 读取原F13三份mask，先核原report文件哈希及各NPZ/数组哈希，再求和应100/97/102；仅复用保存的标签，不将其送入Whisper |
| L02 | 从这三种mask出发，按kernel3/stride1/pad1，再kernel3/stride2/pad1的局部几何传播。独立索引集合对内部第j位置应覆盖原帧[2j-2,2j+2]，边界层的padding另外标invalid。center-policy mask再要求全部支持位置有效应48位置，原whole-window-policy再要求all应47，center-policy按any应51。另有简单长度ceil(100/2)=50，四者含义不同；不声称已运行模型或Attention后仍局部 |
| L03 | 作者q=[1,0], key=[1,2,0,0], value=[10,20,0,0]；只前两key有效。计算无mask/有keymask的注意力，首query的有mask结果=(10e+20e²)/(e+e²)，第二个无效query仍得到15，说明keymask不自动屏蔽query。全key无效须显式拒绝 |
| L04 | 作者h=[[2],[4],[NaN],[NaN]]，mask=[1,1,0,0]；用where选择后masked mean为3，直接乘0仍有NaN。空有效集合、mask非bool/形状错须拒绝；不能靠分母clamp把空记录伪装正常 |
| L05 | 原bridge报告SHA固定863d34c3d98d501fa8e731a832ea3bbdd00d40a3fbfc51a16ce72e634bae5386，4份NPZ及wave/raw/padded数组hash必须核对。输出4条trace，保留有效16000/16001、float32/16k、raw80×100/padded80×3000、前端身份引用和padded_before_frontend政策；不把3000帧换算为30秒有效录音 |
| L06 | 作者“前端前规范波形”合同：一维float32、有限、显式16k单声道、layout=time、非空且至少201点、声明sample_frames等于数组长。对已保存4条真实波形接受；拒绝错采样率、二维、float64/int16、NaN/Inf、0/200点、长度声明错、声道错。201是本实验入口政策，不是所有音频任务的最短限制；元数据真假仍靠来源 |
| L07 | 作者分片场景：计划a/b/c/d有效时长1/2/4/8秒；记录a1ok、b1oom、b2ok、c1ok，d缺失。按同run/condition最新attempt选取，成功3/4且7/15秒覆盖。作者假定wall=5秒，只演算成功有效音频吞吐1.4倍；不是GPU实测日志。重复同item/attempt、未知item、混condition须拒绝；OOM记录不能删除 |
| L08 | 作者两条参考长度2/8、错误数1/1；逐条错误率平均31.25%，汇总错误/参考数20%。S=2,D=0,I=4,N=2得到300%，不截为100；空参考需单列而非除0。仅给定错误计数的算术，不执行ASR/分词/编辑距离库 |

浮点作者算例绝对容差1e-12，整数/shape/hash严格一致。记录原输入源、脚本/规格哈希、每组expected/observed、环境和文件身份。L01/L05属于对保存证据的复查，不把它计成重采样/前端的第二次运行；L07的时长与耗时是显式给定场景，不包装成机器性能。
