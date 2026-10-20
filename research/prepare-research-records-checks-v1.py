from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def save(path,s):
    with (ROOT/path).open('x',encoding='utf-8') as f:f.write(s)
s=(ROOT/'research/check-failure-evidence-formal-v1.mjs').read_text(encoding='utf-8')
s=s.replace('failure-evidence','research-records').replace('learning-from-failed-experiments','linking-results-runs-and-resources').replace('FailureEvidenceLab','ResearchRecordsLab')
s=s.replace('(?:archive|intervals)','(?:resources|integrity)').replace("['archive','intervals']","['resources','integrity']")
s=s.replace('pages.length,263','pages.length,265').replace('formulas.length,27','formulas.length,35').replace('data.order,1705','data.order,1706').replace('data.order,133','data.order,134')
s=s.replace("['course-designing-controlled-comparisons','course-comparing-uncertain-scores']","['course-learning-from-failed-experiments','course-training-plan-and-recovery','course-inference-benchmark']")
s=s.replace('formal1705/Lab119 syntax, 27 strict formulas','formal1706/Lab120 syntax, 35 strict formulas').replace('site_content:256','site_content:258')
save('research/check-research-records-formal-v1.mjs',s)
s=(ROOT/'research/run-failure-evidence-build-v1.py').read_text(encoding='utf-8')
s=s.replace('failure-evidence','research-records').replace('learning-from-failed-experiments','linking-results-runs-and-resources').replace('FailureEvidenceLab','ResearchRecordsLab')
save('research/run-research-records-build-v1.py',s)
print('Created strict formal checker and bounded build runner.')
