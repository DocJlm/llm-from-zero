from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;O=R/'output/playwright/minimax-followups-formal'
viewed={
'v1/time-320.png':'Mobile metric labels constrained to48% byglobalrule;identified unnecessarywrapping andcorrected inv2.',
'v1/selection-320.png':'Same halfwidthlabel issue;67.03/18.87/50 values legible;superseded byv2.',
'v1/time-1365.png':'Desktopbars andthree denominators readable;viewport positionedatheading clipped upperwidgetheader,finalcapture usescontainer.',
'v1/selection-1365.png':'Desktopdistribution andthree figures readable;topcaption partlyabove viewport;finalcontainercapture added.',
'v1/time-extreme-320.png':'Negative59900% timechange fits;mobilelabels wrapped beforev2fix.',
'v1/probability-table-320.png':'Two-column probabilitytable fits;rare values roundto0.00%,roundingexplanation addedinv2.',
'v1/selection-dark-320.png':'Darkcontrast andK100 values readable;labels halfwidth beforev2fix.',
'v1/lab-middle.png':'Full8partdesign start visible,not reduced todownloadlink.',
'v2/time-320.png':'Fullwidthlabels no orphanlastcharacter;sliders,bars,37.28/27.16 readable.',
'v2/selection-320.png':'Fullwidthlabels and67.03/18.87/50 values readable;chart contained.',
'v2/time-1365.png':'Completewidgetheader,controls,bars,three separate metrics visible withclear denominatorlabels.',
'v2/model-table-320-right.png':'Rightedge exposes all three benchmarknumbers includingconflicts;leftclipping isintentionalhorizontalposition.',
'v2/model-formula-320.png':'Wideprobabilityformula rightedge andkeyboardfocus visible;localoverflow notpageoverflow.',
'v2/model-table-320-left.png':'Leftedge showsfixedsource andfilename labels;rightcolumns reachable viaverifiedwheel.',
'v2/time-extreme-320.png':'Minus99.83%,minus59900%,minus59.9 fit;explanation distinguishes slowdown.',
'v2/selection-dark-320.png':'K100 mean77.32/tail87.65/heldout50 readable inactualdarkmode,labels usefullwidth.',
'v2/model-top.png':'H1 andproblemfirstexplanation readable;crosslinks present;prerequisiteabove chosenviewport edge.',
'v2/lab-top.png':'Archivecorrection exampleandprogramteacher/model distinction readable;no fake modelscore.',
'v2/lab-middle.png':'Complete nestedtrainingdesign appears inbody withoptionalexecution scope.',
'v2/model-font22-390.png':'22px ChineseandEnglishtextwrapinside390viewport;no pageoverflow.',
'v2/model-answers-390.png':'Twoexpandedanswers andrelatedlinks legible;toolID andMLEdenominator explanations retained.',
'v2/lab-answers-390.png':'Expandedgradientweighting andcheckpoint answers readable.',
'v2/search-lab.png':'Lab139 resultfirst;chapterlevelresults andkeyboardhint visible.',
'v2/reading-library.png':'Savedmodelarticle visible inbothcontinue-reading andfavorites;explicitanchorpriority explained.',
'v2/selection-1365.png':'Fullcaption,controls,three metrics andhistogram axis/legend fit desktop.',
'v2/distribution-390.png':'Histogram axis andtwo-column scoreprobabilitytable fit narrowviewport.',
'v2/lab-formula-320.png':'Tokenweightedloss rightedge accessible,gradientcomparison prose readable;leftoutside view isintentional local scroll.',
'v2/code-320.png':'Sixcommandlines present inlocallyscrolling codeblock;right edge outside narrowviewport handled byverified keyboardscroll/copy.'}
files=[]
for p in sorted(O.rglob('*.png')):
 rel=p.relative_to(O).as_posix();files.append({'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'actually_viewed':rel in viewed,'observation':viewed.get(rel,'Generated andretained;notvisuallyread,notcreditedasviewed.')})
assert len(files)==63 and sum(x['actually_viewed'] for x in files)==28
(D/'visual-review.json').write_text(json.dumps({'generated':63,'actually_viewed':28,'not_credited_as_viewed':35,'final_v2_viewed':20,'prior_v1_viewed':8,'files':files},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print({'generated':63,'actually_viewed':28,'final_v2_viewed':20})
