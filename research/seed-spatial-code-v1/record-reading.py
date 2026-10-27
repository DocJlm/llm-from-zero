"""Record observations after actually inspecting the stated source ranges."""
from pathlib import Path
import hashlib, json
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
P = 'src/depth_anything_3/'
observations = {
 'utils/ray_utils.py': '先把参考平面与预测方向各除z，再用sqrt(confidence)加权DLT；候选为置信度前30%，100次8点抽样，按加权内点选优，最终至多8000内点。QL取对角倒数和最后一行主点，返回R/T后调用者还取逆；不能直接把论文H=KR当成本实现公式。z无效会原地清零传入权重，平移也用修改后权重；零权重/不足8点的输入合同待有限诊断。',
 'utils/geometry.py': 'unproject与pixel_space_to_camera_space按Z深度乘K逆射线，不做单位化；另一个get_world_rays明确单位化，不能互换后仍把D当同一量。c2w点变换与刚性逆R转置/-R转置t有明确实现，所谓affine_inverse只适用于旋转。整数像素格与normalized模式0到2半格中心不同。',
 'utils/pose_align.py': '外参先取逆成相机中心轨迹，再调用evo Umeyama。RANSAC默认10轮、至少3点/半数帧，阈值为预对齐估计中心到最近真值中心距离的中位数，评分却按同索引配对；这不是深度伪标签拟合的RANSAC。全相同/共线轨迹可能退化，未运行evo。保留空的batch编码入口与numpy演示而不称已实现完整批接口。',
 'utils/alignment.py': '尺度是全体选中元素的dot(a,b)/dot(b,b)，无平移项；焦距取fx/fy平均再除300。对齐需非天空、置信度不低于中位数、两深度超过各自阈值；sky替换设conf=1不等于校准概率。',
 'model/da3.py': '默认use_ray_pose=False走相机头；ray分支返回刚性矩阵后取逆，而同一行注释w2c->c2w与API外参约定不宜单独采信。Nested先用预测K把metric分支转换，再以单一最小二乘尺度共同缩放depth和外参平移。天空阈值0.3、99分位深度上限与输出sky二值阈值0.5不同。',
 'model/dualdpt.py': '四级重组共享而main/aux融合独立；depth exp、confidence exp+1，ray六通道linear并无单位长度约束。主分支另插值到处理图分辨率，aux只返回末层融合；说明文字中的7通道/全分辨率不是最终返回张量。分块沿B*S按8处理不减少主干跨视图注意力成本。',
 'api.py': 'API以N张图添加batch维；默认504、upper_bound_resize、saddle_balanced、camera head。输入外参归一到第一相机并按中心距离中位数缩放；输出默认采用输入外参和K，并将预测深度除以从输入轨迹到预测轨迹的scale。只有坐标/尺度对齐不是新的深度预测或误差改善。',
 'utils/io/input_processor.py': '长/短边缩放后再按14倍数resize或中心crop，两阶段都更新K；不同长宽比批次还统一中心裁剪到最小H/W。真实返回NCHW而文档和底部演示写BNCHW；API随后才加B。resize缩放K前两整行，crop只减主点。没有执行cv2或并行读取。',
 'utils/io/output_processor.py': '仅移除B维，不把深度resize回原始图片；extrinsics原样输出，不在此改变w2c。depth squeeze末维的极窄宽度边界与docstring不保证一致；sky输出>=0.5，而内部缩放用非天空<0.3。',
 'bench/evaluator.py': '固定seed42抽至100帧并保存对应GT元数据；默认评估reference=first而普通API默认不同。pose异常被跳过，mean仅已成功场景；多GPU按任务下标取模，非分布式训练。view_syn是TODO，worker wait未检查返回码；本书复现合同须保留完整场景分母和失败数。',
 'bench/utils.py': 'AUC取旋转/平移角较大值，经整数degree直方图累计再平均，不等同连续梯形积分；平移角对符号不敏感。点集评估以最近邻距离、严格小于阈值算P/R；空点集返回inf/0。网格采样异常生成固定seed随机点，不可作为本项目有效重建回退；需要失败状态。',
 'model/utils/transform.py': '9维编码为T+XYZW四元数+垂直/水平FOV；解码固定主点在W/2,H/2，原偏心主点未编码。主函数的刚性矩阵方向取决于调用方，不能单看extrinsics变量名。末尾cam_quat命名/排列与本文件quat_to_mat约定需另查，未采用GS四元数路径。',
 'bench/dataset.py': '默认姿态评分从保存npz与GT外参构成4x4后调用compute_pose；数据合同注明w2c。文件就绪只检查大小稳定，不是内容校验；本项目保留hash/成员校验，不照搬此条件声称可恢复。',
 'utils/constants.py': '评估参考视图first；普通默认模型指向Nested-1.1。ETH3D阈值0.25m、7Scenes/ScanNet++/HiRoom为0.05m；TSDF截断、网格采样与下采样设置不同。DTU22、DTU64 13、ETH3D11、7Scenes7、ScanNet++20明确列出；HiRoom清单外置，不能凭文件名宣称实际读取其24/29/30场景。',
 'specs.py': 'Prediction把深度/置信度/相机/处理图与Gaussian分开，is_metric及scale_factor为额外元数据；dataclass注释写4x4不自动检查实际3x4输出，调用方须补齐齐次行。',
 'configs/da3-giant.yaml': 'vitg取19/27/33/39层，alt/qknorm/rope从13开始，head输入3072；带gs分支38维/SH2及XY和depth偏移。配置本身不是实际检查点参数计数或训练监督披露。',
 'configs/da3-large.yaml': 'vitl取11/15/19/23层，alt_start8、head2048、cam token1024，不含giant的GS模块；不能把所有型号的选项视作相同。',
 'configs/da3-base.yaml': 'vitb取5/7/9/11层，alt_start4、head1536、features128与四级96/192/384/768；通道由本地/全局特征拼接解释，不等于主干宽度翻倍。',
 'configs/da3-small.yaml': 'vits12层配置，head768、features64、四级48/96/192/384；alt_start4仍有跨视图能力，小型号不是单图专用。',
 'configs/da3metric-large.yaml': 'vitl取4/11/17/23，alt/qknorm/rope=-1且cat_token=False，DPT单输出维；与mono配置相同不证明权重或监督相同，metric米制转换仍需焦距。',
 'configs/da3mono-large.yaml': '与metric YAML同结构/同字节，区别不能从这份配置推断；无camera encoder/decoder，DPT默认天空头需看类构造默认值。',
 'configs/da3nested-giant-large.yaml': 'Nested组合继承giant和metric-large，并非凭同一主干免费获得尺度；需要两分支前向及尺度融合，不能重复除300。',
 'bench/configs/eval_bench.yaml': '默认旧DA3-GIANT名字、6数据集3模式、100帧、first；与README推荐1.1分开记录。presets字典存在不等于CLI真的实现--preset，未采用未核对命令。',
 'model/dpt.py': '单头/sky共享融合，sky默认为ReLU而非概率sigmoid；末次refinenet1默认空间放大2倍，支持核算DualDPT的aux输出为patch网格8倍。main另插值到H/W。B>1的分块循环只到S，不能将普通API B=1的范围扩大到任意批。',
 'model/dinov2/dinov2.py': '四种工厂明确patch14和预训练网格518；Giant用SwiGLU，其余MLP。这里只包装get_intermediate_layers，不应把文件名pretrained解释为本次加载了预训练权重。',
 'model/dinov2/vision_transformer.py': '实际i>=alt_start且奇数层为跨视图，前1/3局部、后2/3交替；与报告p7前2/3局部、后1/3交替的表述不一致，需分版本保留。>=3视图且无camera条件才选择参考并恢复主输出顺序；out_features拼接最近局部和当前全局，维度翻倍。',
 'bench/datasets/dtu64.py': '只支持pose，读取排序PNG后把index33移到首位；缺相机文件会跳过并打印。13场景与重建DTU22场景分开，不能把两个任务的样本集或数量混合。',
 'model/utils/head_utils.py': 'custom_interpolate默认放大时显式计算尺寸并按大元素数沿batch分块；小CPU诊断不会触及INT_MAX路径。UV返回由xy meshgrid得到H,W,2，docstring写width,height不能替代实际shape；exp+1置信度不在0到1范围。',
}
observations['docs/BENCHMARK.md'] = '完整文档484行读过。当前预期分数不同于2025报告，HiRoom写24场景而论文29/30；DTU Overall毫米与其他数据集米分开，汇总说明排除DTU。原始数据各自许可，发布代码Apache不替代数据许可；未下载数据/检查点或运行文档命令。'
partial = {
 'bench/datasets/eth3d.py': ([[270,594]], '读评分、融合、两类对齐和mask段；未读1-269的数据解析。共同Sim3后缩放depth、原分辨率nearest与K缩放；GT mask在scale前使用。mask分支用乘法不能把NaN/Inf变成0，拟以有限数组检查；未执行TSDF。'),
 'bench/datasets/hiroom.py': ([[179,440]], '读评分至文件末尾；未读场景清单/图像载入。HiRoom16bit深度/65535*100m和alias mask参与评估域；抽帧依图像身份映射回GT，输入不是任意重新排序的数组。mask乘法同样有非有限数边界。'),
 'bench/datasets/sevenscenes.py': ([[176,449]], '读评分/融合/对齐/mask；未读数据载入。65535为无效深度，原图深度毫米转米；pred和GT都经采样/下采样，P/R分母不是原相机全部像素。失效mask乘法与无mask赋零行为不同。'),
 'bench/datasets/scannetpp.py': ([[251,591]], '读评分/融合/两模式预处理/mask；未读数据解析与load_image。预测先裁进GT点集包围盒加0.1m，再下采样评分；深度先nearest到原尺寸再linear到目标，posed内参还补COLMAP半像素。任务协议不等于裸点云CD。'),
 'bench/datasets/dtu.py': ([[145,238],[380,477],[553,681]], '读评分入口、融合调度、CPU评分主体及两模式准备/一致性调度；未读投影重采样细节、GPU KNN和载入。DTU不走通用TSDF：unposed直接反投影，posed跨视图一致性过滤；ObsMask/地面/20mm裁剪参与距离均值。unposed mask只在尺寸不同时应用，需保留此采用边界；acc/comp返回标签与内部方向对调而overall不变。'),
}
rows = []
for item in [json.loads(s) for s in (D/'acquired.jsonl').read_text('utf8').splitlines()]:
    path = item['repository_path']
    key = path[len(P):] if path.startswith(P) else path
    if key in observations:
        ranges, note, state = [[1,item['lines']]], observations[key], 'full_file_read'
    else:
        ranges, note = partial[key]
        state = 'selected_ranges_read'
    rows.append({'id': f'C-{len(rows)+1:02}', 'source': path, 'commit': item['commit'], 'sha256': item['sha256'],
                 'total_file_lines': item['lines'], 'ranges': ranges, 'state': state, 'observation': note,
                 'model_or_training_execution_credit': False})
assert len(rows) == 34
with (R/'research/reading/seed-spatial-code-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
    for row in rows:
        f.write(json.dumps(row,ensure_ascii=False)+'\n')
print(json.dumps({'records':len(rows),'full_files':sum(x['state']=='full_file_read' for x in rows),
                  'selected_range_files':sum(x['state']=='selected_ranges_read' for x in rows),
                  'read_lines':sum(b-a+1 for x in rows for a,b in x['ranges'])}))
