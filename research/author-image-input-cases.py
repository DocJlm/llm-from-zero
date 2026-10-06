"""Expand authored tables BEFORE the Lab97 processor exists. No Pillow/NumPy/output reads."""
import copy
from fractions import Fraction
import hashlib
import json
from pathlib import Path

LAB = Path('labs/97-image-inputs')
assert not LAB.exists(), 'Do not regenerate or overwrite frozen inputs'
LAB.mkdir()

def write(name, value):
    (LAB/name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')

colors = {i:[10*i,5*i,255-10*i] for i in range(1,13)}
colors[0] = [17,17,17]  # Explicit pad color, not an original numbered pixel.
grid = [[1,2,3,4],[5,6,7,8],[9,10,11,12]]
rgb = lambda rows: [[colors[i] for i in row] for row in rows]
specs = [
    dict(id='grid', file='grid.png', encoding='PNG', mode='RGB', size=[4,3], pixels=rgb(grid)),
    dict(id='grid-meta', file='grid-meta.png', encoding='PNG', copy_pixels_from='grid', text={'note':'同一像素，另一个文件说明'}),
    dict(id='grid-extension', file='grid.data', exact_file_copy_of='grid'),
]
for orientation in range(2,10):
    specs.append(dict(id=f'orientation-{orientation}', file=f'orientation-{orientation}.png', encoding='PNG',
                      copy_pixels_from='grid', exif_orientation=orientation))
specs += [
    dict(id='alpha', file='alpha.png', encoding='PNG', mode='RGBA', size=[4,1],
         pixels=[[[255,0,0,0],[0,0,255,0],[255,0,0,128],[0,255,0,255]]]),
    dict(id='gray', file='gray.png', encoding='PNG', mode='L', size=[2,2], pixels=[[0,64],[128,255]]),
    dict(id='palette-rb', file='palette-rb.png', encoding='PNG', mode='P', size=[2,2],
         pixels=[[0,1],[1,0]], palette_prefix=[[255,0,0],[0,0,255]], remaining_palette_rgb=[0,0,0], transparency=1),
    dict(id='palette-gy', file='palette-gy.png', encoding='PNG', mode='P', size=[2,2],
         pixels=[[0,1],[1,0]], palette_prefix=[[0,255,0],[255,255,0]], remaining_palette_rgb=[0,0,0], transparency=1),
    dict(id='kernel', file='kernel.png', encoding='PNG', mode='RGB', size=[2,2],
         pixels=[[[0,0,0],[0,0,0]],[[0,0,0],[255,255,255]]]),
    dict(id='invalid', file='not-an-image.bin', raw_utf8='这是一段作者文字，不是编码图像。\n'),
    dict(id='truncated', file='truncated.png', truncate_first_IDAT_payload_of='grid', payload_fraction=[1,2]),
    dict(id='animated', file='animated.png', encoding='APNG', first_frame_from='grid',
         frame_size=[4,3], second_frame_uniform_rgb=[255,255,255], duration_ms=[100,100], loop=0),
    dict(id='gray16', file='gray16.png', encoding='PNG', mode='I;16', size=[2,1], pixels=[[0,65535]]),
    dict(id='over-bytes', file='over-bytes.bin', raw_repeated_byte=0, byte_count=32769),
    dict(id='over-dimension', file='over-dimension.png', encoding='PNG', mode='RGB', size=[129,1], uniform_rgb=[10,20,30]),
    dict(id='over-pixels', file='over-pixels.png', encoding='PNG', mode='RGB', size=[65,65], uniform_rgb=[10,20,30]),
    dict(id='icc', file='icc.png', encoding='PNG', copy_pixels_from='grid', icc_profile_utf8='authored-invalid-ICC-do-not-interpret-as-calibrated-color'),
]
assert len(specs) == 24
write('source-specs.json', {'origin':'original authored numeric fixtures; no image semantics or model observations', 'images':specs})
config = dict(contract_version='image-input-v1', supported_format='PNG', supported_modes=['L','P','RGB','RGBA'],
              file_byte_limit=32768, max_dimension=128, max_pixels=4096, output_max_dimension=128,
              output_max_pixels=4096, tensor_dtype='<f4', tensor_comparison_atol=1e-6,
              allowed_mean=[-10,10], allowed_std=[0.0001,10], default_background=[255,255,255],
              rgb_identity_prefix='lab97-rgb-v1\n', actual_models=0)
write('config.json', config)
identity = [['1','0','0'],['0','1','0'],['0','0','1']]
cases, expected = [], []

def add(case_id, source, description, pixels=None, inverse=identity, valid=None, error=None, **overrides):
    route = dict(orientation='apply', alpha='composite', background=[255,255,255], crop=None,
                 geometry=dict(kind='none', size=None, method='nearest', centering=[0.5,0.5], pad_color=[17,17,17]),
                 tensor=dict(channel_order='RGB', mean=[0,0,0], std=[1,1,1]))
    for key,value in overrides.items(): route[key] = copy.deepcopy(value)
    row = dict(case_id=case_id, source_id=source, description=description, **route); cases.append(row)
    result = dict(case_id=case_id, status='rejected' if error else 'completed', error_code=error)
    if pixels is not None:
        h,w=len(pixels),len(pixels[0]); assert all(len(r)==w for r in pixels)
        data=bytes(c for r in pixels for pixel in r for c in pixel)
        assert len(data)==w*h*3
        order=[0,1,2] if route['tensor']['channel_order']=='RGB' else [2,1,0]
        means,stds=route['tensor']['mean'],route['tensor']['std']
        tensor = [[[str((Fraction(pixels[y][x][c],255)-Fraction(str(means[k])))/Fraction(str(stds[k])))
                    for x in range(w)] for y in range(h)] for k,c in enumerate(order)]
        result.update(rgb_size=[w,h],rgb_pixels=pixels,raw_rgb_bytes_sha256=hashlib.sha256(data).hexdigest(),
                      rgb_identity_sha256=hashlib.sha256((config['rgb_identity_prefix']+f'{w},{h}\n').encode()+data).hexdigest(),
                      output_edge_to_input_edge=inverse,valid_output_box=valid or [0,0,w,h],
                      tensor_shape=[3,h,w],tensor_dtype='<f4',tensor_nbytes=3*h*w*4,tensor_values_rational=tensor,
                      tensor_channel_order=route['tensor']['channel_order'])
    expected.append(result)

def geom(kind,size,method='nearest',centering=(0.5,0.5)):
    return dict(kind=kind,size=list(size),method=method,centering=list(centering),pad_color=[17,17,17])
def matrix(a,b,c,d,e,f): return [[str(a),str(b),str(c)],[str(d),str(e),str(f)],['0','0','1']]

add('I01','grid','原图：每个编号和RGB可逐格查',rgb(grid))
add('I02','grid-meta','只改变文件说明，像素相同',rgb(grid))
add('I03','grid-extension','同PNG字节，不同扩展名',rgb(grid))
orientation_rows = {
 2:[[4,3,2,1],[8,7,6,5],[12,11,10,9]],
 3:[[12,11,10,9],[8,7,6,5],[4,3,2,1]],
 4:[[9,10,11,12],[5,6,7,8],[1,2,3,4]],
 5:[[1,5,9],[2,6,10],[3,7,11],[4,8,12]],
 6:[[9,5,1],[10,6,2],[11,7,3],[12,8,4]],
 7:[[12,8,4],[11,7,3],[10,6,2],[9,5,1]],
 8:[[4,8,12],[3,7,11],[2,6,10],[1,5,9]],
}
orientation_inverse={2:matrix(-1,0,4,0,1,0),3:matrix(-1,0,4,0,-1,3),4:matrix(1,0,0,0,-1,3),
 5:matrix(0,1,0,1,0,0),6:matrix(0,1,0,-1,0,3),7:matrix(0,-1,4,-1,0,3),8:matrix(0,-1,4,1,0,0)}
for n in range(2,9): add(f'O{n:02}',f'orientation-{n}',f'应用EXIF方向{n}',rgb(orientation_rows[n]),orientation_inverse[n])
add('O09','orientation-6','明确忽略方向标签的对照',rgb(grid),orientation='ignore')
gray=[[[v,v,v] for v in r] for r in [[0,64],[128,255]]]
add('C01','gray','灰度扩为三通道',gray)
red,green,white=[255,0,0],[0,255,0],[255,255,255]
add('C02','palette-rb','索引1透明，白底合成',[[red,white],[white,red]])
add('C03','palette-gy','相同索引，改变调色板，白底合成',[[green,white],[white,green]])
add('A01','alpha','白底合成：透明红蓝都变白',[[white,white,[255,127,127],green]])
add('A02','alpha','黑底合成：半透明红为128',[[[0,0,0],[0,0,0],[128,0,0],green]],background=[0,0,0])
add('A03','alpha','显式丢alpha对照，隐藏RGB重新可见',[[red,[0,0,255],red,green]],alpha='discard')
add('G01','grid','整数半开裁剪',rgb([[6,7,8],[10,11,12]]),matrix(1,0,1,0,1,1),crop=[1,1,4,3])
add('G02','orientation-6','方向处理后再裁剪',rgb([[6,2],[7,3]]),matrix(0,1,1,-1,0,2),crop=[1,1,3,3])
doubled=[[1,1,2,2,3,3,4,4],[1,1,2,2,3,3,4,4],[5,5,6,6,7,7,8,8],
         [5,5,6,6,7,7,8,8],[9,9,10,10,11,11,12,12],[9,9,10,10,11,11,12,12]]
add('G03','grid','指定8×6，最近邻每格放大2倍',rgb(doubled),matrix('1/2',0,0,0,'1/2',0),geometry=geom('stretch',[8,6]))
add('G04','grid','contain到8×8边界，实际8×6',rgb(doubled),matrix('1/2',0,0,0,'1/2',0),geometry=geom('contain',[8,8]))
cover_rows = [[1,1,1,2,2,3,3,3,4,4,4]]*3+[[5,5,5,6,6,7,7,7,8,8,8]]*2+[[9,9,9,10,10,11,11,11,12,12,12]]*3
add('G05','grid','cover到8×8边界，实际11×8，没有自动裁掉多出的列',rgb(cover_rows),matrix('4/11',0,0,0,'3/8',0),geometry=geom('cover',[8,8]))
add('G06','grid','fit中心2×2，浮点裁剪盒[0.5,0,3.5,3]',rgb([[2,3],[10,11]]),matrix('3/2',0,'1/2',0,'3/2',0),geometry=geom('fit',[2,2]))
add('G07','grid','fit centering(1,0)靠右上，不照译错误标签',rgb([[2,4],[10,12]]),matrix('3/2',0,1,0,'3/2',0),geometry=geom('fit',[2,2],centering=(1,0)))
add('G08','grid','pad 8×8，上下各一行背景',rgb([[0]*8]+doubled+[[0]*8]),matrix('1/2',0,0,0,'1/2','-1/2'),valid=[0,1,8,7],geometry=geom('pad',[8,8]))
rounded_rows=[[1,1,2,3,3,4,4]]*2+[[5,5,6,7,7,8,8]]+[[9,9,10,11,11,12,12]]*2
add('G09','grid','pad 7×7，内容7×5；按实际取整后的尺寸回查',rgb([[0]*7]+rounded_rows+[[0]*7]),matrix('4/7',0,0,0,'3/5','-3/5'),valid=[0,1,7,6],geometry=geom('pad',[7,7]))
add('G10','kernel','2×2→1×1最近邻选中右下白格',[[white]],matrix(2,0,0,0,2,0),geometry=geom('stretch',[1,1]))
add('G11','kernel','2×2→1×1双线性，63.75量化到64',[[[64,64,64]]],matrix(2,0,0,0,2,0),geometry=geom('stretch',[1,1],method='bilinear'))
add('G12','orientation-2','先翻转再采样，不能直接floor连续原图回查点',rgb([[3,1],[7,5],[11,9]]),matrix(-2,0,4,0,1,0),geometry=geom('stretch',[2,3]))
add('T01','gray','固定mean/std后值域改变',gray,tensor=dict(channel_order='RGB',mean=[0.5]*3,std=[0.5]*3))
add('T02','grid','显式BGR张量对照；最终RGB图不改变',rgb(grid),tensor=dict(channel_order='BGR',mean=[0,0,0],std=[1,1,1]))
for number,source,error,description in [
 (1,'invalid','invalid_image','文字不是编码图像'),(2,'truncated','invalid_image','IDAT只保留半段'),
 (3,'animated','multiple_frames','拒绝多帧APNG'),(4,'gray16','unsupported_mode','不将16位静默截成8位'),
 (5,'orientation-9','invalid_orientation','方向9不在合同内'),(6,'over-bytes','file_byte_limit','32769 B超32768 B'),
 (7,'over-dimension','dimension_limit','129列超过128边长'),(8,'over-pixels','pixel_limit','65×65超过4096像素'),
 (13,'icc','unsupported_color_profile','嵌入ICC不冒充已经颜色校准')]:
    add(f'N{number:02}',source,description,error=error)
add('N09','grid','裁剪越界',error='invalid_crop',crop=[-1,0,4,3])
add('N10','grid','输出尺寸为零',error='invalid_geometry',geometry=geom('stretch',[0,8]))
add('N11','grid','centering越界不得借库回退',error='invalid_geometry',geometry=geom('fit',[2,2],centering=(1.1,0.5)))
add('N12','grid','std为零不能归一化',error='invalid_tensor',tensor=dict(channel_order='RGB',mean=[0,0,0],std=[1,0,1]))
cases.sort(key=lambda x:x['case_id']);expected.sort(key=lambda x:x['case_id'])
assert len(cases)==44 and len({r['case_id'] for r in cases})==44
assert len([r for r in expected if r['status']=='completed'])==31
assert {r['source_id'] for r in cases}=={s['id'] for s in specs}
write('cases.json',cases)
write('expectations.json',{'origin':'authored literal pixel tables and rational geometry; created before processor implementation',
                          'comparison':'exact RGB/shape/matrix; float32 vs rational atol1e-6', 'cases':expected})
write('input-origin.json',{'stage':'declarations_before_encoded_fixture_materials_and_processor',
                         'input_images':24,'case_count':44,'successful_routes':31,'rejection_routes':13,
                         'expected_rows':'literal authored orientation/sampling tables; no library used to produce expected outputs',
                         'generator':Path(__file__).as_posix(),'models':0})
print(json.dumps({'declared_images':len(specs),'cases':len(cases),'expected_success':31,'expected_rejected':13,'processor_exists':False}))
