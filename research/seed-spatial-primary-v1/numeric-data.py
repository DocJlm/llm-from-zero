"""Manually transcribed selected printed numeric cells; not model measurements."""
from pathlib import Path
import json
D=Path(__file__).resolve().parent
tables={}
def add(key,source,page,locator,columns,rows,scope='All printed numeric cells of this selected table section.'):
    out=[]
    for line in rows.strip().splitlines():
        label,values=line.split('|');values=values.split();assert len(values)==len(columns),(key,label,len(values),len(columns));out.append({'label':label.strip(),'values':values})
    tables[key]={'source':source,'page':page,'locator':locator,'columns':columns,'rows':out,'scope':scope,'transcription':'Manual row mapping checked against rendered original page; Decimal strings retain printed precision.'}
add('s1_geometry','seed3d1-v1',14,'Table 1',['ULIP-T mean','ULIP-T spread','ULIP-I mean','ULIP-I spread','Uni3D-T mean','Uni3D-T spread','Uni3D-I mean','Uni3D-I spread'],'''
TRELLIS | .0951 .0608 .1686 .0826 .2786 .0671 .3754 .0713
TripoSG | .1312 .0574 .2460 .0554 .2657 .0652 .3870 .0671
Step1X-3D | .1316 .0573 .2441 .0527 .2709 .0625 .3837 .0687
Direct3D-S2 | .1203 .0555 .2191 .0572 .2571 .0582 .3497 .0697
Hunyuan3D-2.1 | .1283 .0580 .2376 .0593 .2575 .0672 .3709 .0769
Seed3D1.0 | .1319 .0572 .2536 .0432 .2800 .0634 .3999 .0610
''')
add('s1_mv','seed3d1-v1',16,'Table 2',['CLIP-FID','CMMD','CLIP-I','LPIPS'],'''
MVPainter | 31.7290 .3254 .8903 .1420
Hunyuan3D-Paint | 18.8625 .0825 .9206 .1162
UniTEX | 18.3285 .0873 .9230 .1078
MV-Adapter | 11.6920 .0312 .9399 .1012
Seed3D1.0 | 9.9752 .0231 .9484 .0891
''')
add('s1_pbr','seed3d1-v1',16,'Table 3',['CLIP-FID','CMMD','CLIP-I','LPIPS'],'''
Pandora3d | 37.7028 .3650 .8868 .1229
MVPainter | 40.6763 .4145 .8724 .1274
Hunyuan3D-2.1 | 36.3484 .3026 .8828 .1318
Seed3D1.0 | 31.5984 .2795 .9000 .1153
Seed3D1.0_GT_MV | 23.3919 .2191 .9310 .0843
''')
add('s2_preferences','seed3d2-v1',1,'Figure 1',['shape_win_percent','textured_win_percent'],'''
Hunyuan3D-2.5 | 65.1 81.2
Hunyuan3D-3.1 | 55.2 69.0
Tripo3.0 | 92.8 81.1
RodinGen2v1.9 | 89.6 89.9
HiTemv2.0 | 79.2 84.7
Seed3D1.0 | 98.3 87.3
''','Only printed better percentages. Inferior/same shares and raw vote counts are not inferred.')
posecols=['HiRoom AUC3','HiRoom AUC30','ETH3D AUC3','ETH3D AUC30','DTU AUC3','DTU AUC30','7Scenes AUC3','7Scenes AUC30','ScanNet++ AUC3','ScanNet++ AUC30']
add('d3_pose','depth-anything3-v1',14,'Table 2',['parameters_B']+posecols,'''
DUSt3R | .57 17.6 54.3 4.30 27.3 4.00 74.3 6.90 61.6 8.10 33.9
Fast3R | .65 25.9 77.0 8.10 44.4 9.50 79.1 19.0 78.6 17.9 72.5
MapAnything | .56 17.9 82.8 19.2 77.4 6.50 72.7 12.6 79.7 20.2 84.1
Pi3 | .96 67.0 94.8 35.2 87.3 62.5 94.9 25.5 86.3 50.7 92.1
VGGT | 1.19 49.1 88.0 26.3 80.8 79.2 99.8 23.9 85.0 62.6 95.1
DA3-Giant | 1.10 80.3 95.9 48.4 91.2 94.1 99.4 28.5 86.8 85.0 98.1
DA3-Large | .36 58.7 94.2 32.2 86.9 70.2 96.7 29.2 86.6 60.2 94.7
DA3-Base | .11 19.0 83.2 15.1 74.6 60.1 95.9 20.1 82.9 25.1 83.4
DA3-Small | .03 9.49 75.2 8.59 62.1 30.6 91.2 14.0 78.7 10.9 71.9
''')
geocols=['HiRoom no_pose F1','HiRoom pose F1','ETH3D no_pose F1','ETH3D pose F1','DTU no_pose CD_mm','DTU pose CD_mm','7Scenes no_pose F1','7Scenes pose F1','ScanNet++ no_pose F1','ScanNet++ pose F1']
add('d3_geometry','depth-anything3-v1',15,'Table 3',geocols,'''
DUSt3R | 30.1 39.5 19.7 18.8 7.60 7.97 26.6 39.8 18.9 27.3
Fast3R | 40.7 48.2 38.5 50.3 6.88 8.20 41.0 49.8 37.1 53.7
MapAnything | 32.4 69.2 54.8 71.9 7.91 3.97 44.8 55.2 39.4 71.3
Pi3 | 75.8 85.0 72.7 80.6 3.28 1.72 44.2 57.5 63.1 73.3
VGGT | 56.7 70.2 57.2 66.7 2.05 1.44 47.9 51.4 66.4 70.7
DA3-Giant | 85.1 95.6 79.0 87.1 1.85 1.85 53.5 56.5 77.0 79.3
DA3-Large | 69.5 87.1 65.8 75.2 2.08 1.23 56.3 49.2 67.9 75.7
DA3-Base | 25.9 71.4 49.5 66.7 2.87 2.36 49.9 50.6 47.2 67.8
DA3-Small | 18.3 52.2 41.6 63.4 5.83 2.49 41.0 46.8 32.3 53.8
''','Metric values only; parameter column repeats Table 2 and is not counted again.')
add('d3_monocular','depth-anything3-v1',15,'Table 4',['KITTI','NYU','SINTEL','ETH3D','DIODE','printed_rank'],'''
DA2 | 94.6 97.9 77.2 86.5 95.2 2.60
VGGT | 91.7 97.9 67.9 97.5 95.3 3.75
DA3 | 95.3 97.4 75.5 98.6 95.4 2.20
Teacher | 97.2 97.9 81.4 99.8 96.6 1.00
''')
abcols=['HiRoom AUC3','HiRoom F1','ETH3D AUC3','ETH3D F1','DTU AUC3','DTU CD_mm','7Scenes AUC3','7Scenes F1','ScanNet++ AUC3','ScanNet++ F1']
add('d3_targets','depth-anything3-v1',17,'Table 6',abcols,'''
depth_pcd_cam | 9.1 12.8 19.0 60.4 42.3 4.918 20.8 43.4 22.0 43.0
depth_cam | 10.8 16.5 9.9 48.0 23.3 5.316 13.0 38.5 13.3 41.0
depth_ray | 48.7 60.3 25.5 65.4 46.5 3.919 24.0 46.5 35.5 53.4
depth_ray_cam | 37.2 45.4 22.3 59.4 56.3 3.066 25.7 45.6 34.1 56.5
''')
add('d3_ablation','depth-anything3-v1',18,'Table 7 a-e',abcols,'''
Proposed | 39.2 47.0 21.0 55.4 45.8 3.82 26.2 47.6 30.3 51.1
VGGT_Style | 3.72 14.5 2.31 27.4 1.38 6.93 .97 21.4 2.03 12.2
Full_Alt | 24.7 29.3 13.1 51.9 44.6 4.23 21.1 48.6 27.7 47.5
without_DualDPT | 5.59 11.5 13.6 33.4 21.7 5.14 14.2 49.4 26.5 46.6
without_Teacher | 11.2 16.0 16.2 57.6 52.5 3.29 23.3 40.3 26.2 47.7
''')
add('d3_pose_condition','depth-anything3-v1',18,'Table 7 f-g',['HiRoom F1','ETH3D F1','DTU CD_mm','7Scenes F1','ScanNet++ F1'],'''
without_pose | 65.8 63.2 3.65 58.4 62.8
with_pose | 73.8 70.9 2.14 46.0 65.7
''','Only reported reconstruction metrics; unreported AUC cells are absent, not zero.')
add('d3_speed','depth-anything3-v1',18,'Table 8',['min_maximages','max_maximages','backbone_B','dualDPT_B','camera_B','FPS'],'''
VGGT | 400 500 .91 .064 .22 34.1
DA3-Giant | 900 1000 1.130 .050 .018 37.6
DA3-Large | 1500 1600 .300 .047 .008 78.37
DA3-Base | 2100 2200 .086 .015 .004 126.5
DA3-Small | 4000 4100 .022 .003 .001 160.5
''')
add('d3_student','depth-anything3-v1',20,'Table 10',['KITTI','NYU','SINTEL','ETH3D','DIODE'],'''
DA2 | 94.6 97.9 77.2 86.5 95.2
MonoStudent | 97.1 98.0 82.3 98.8 96.5
''')
add('d3_metric_selected','depth-anything3-v1',21,'Table 11 selected four rows',['NYU delta1','NYU AbsRel','KITTI delta1','KITTI AbsRel','ETH3D delta1','ETH3D AbsRel','SUN delta1','SUN AbsRel','DIODE delta1','DIODE AbsRel'],'''
Metric3Dv2 | .971 .067 .976 .051 .830 .138 .954 .132 .018 .154
DA3Metric | .963 .070 .953 .086 .917 .104 .973 .105 .838 .128
with_teacher | .966 .073 .947 .086 .906 .105 .973 .104 .824 .132
without_teacher | .969 .066 .965 .067 .907 .105 .975 .099 .816 .134
''','Selected rows only; printed .018 retained without inferred repair. Teacher ablations use a different training resolution from main model.')
add('d3_scenes','depth-anything3-v1',9,'Table 1 benchmark section',['scene_count'],'''
HiRoom | 29
ETH3D | 11
DTU | 22
7Scenes | 7
ScanNet++ | 20
''','Benchmark counts only; p13 separately says HiRoom30.')
out={'scope':'Selected numerical records from original PDF pages already visually inspected. Not all numeric results in the three reports are transcribed.','tables':tables,'numeric_cells':sum(len(r['values']) for t in tables.values() for r in t['rows']),'upstream_model_execution':False}
with (D/'numeric-records.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'tables_or_sections':len(tables),'numeric_cells':out['numeric_cells']}))
